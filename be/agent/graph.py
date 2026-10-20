"""LangGraph wiring and the runner used by the API / eval (default; USE_GRAPH=0 turns it off, D28).

Flow: rewrite -> route -> (chitchat | split -> tool -> [ask_user (interrupt) -> tool] -> plan -> execute* -> check
-> synthesize -> final_check).
All branching is plain Python on the state; the LLM only fills steps that code then validates.
"""

from __future__ import annotations

import os
import time
import uuid
from typing import Any

from langgraph.checkpoint.memory import InMemorySaver
from langgraph.constants import END, START
from langgraph.errors import GraphRecursionError
from langgraph.graph import StateGraph
from langgraph.types import Command

from agent.nodes import Nodes
from agent.state import AgentState

RECURSION_LIMIT = 30  # ~2 graph steps per working step; the plan itself is capped at 4 working steps
TIMEOUT_S = float(os.getenv("AGENT_TIMEOUT_S", "900"))  # each lookup reranks on CPU (~100 s)


def _after_route(state: AgentState) -> str:
    return "chitchat" if state["route"]["intent"] == "chitchat" else "split"


def _after_tool(state: AgentState) -> str:
    result = state.get("tool_result")
    return "ask_user" if result is not None and result["status"] == "need_more_info" else "plan"


def _after_plan(state: AgentState) -> str:
    return "execute" if state.get("plan") else "synthesize"


def _after_execute(state: AgentState) -> str:
    return "execute" if state["cursor"] < len(state["plan"]) and not state.get("timed_out") else "check"


def _after_check(state: AgentState) -> str:
    return "execute" if state["cursor"] < len(state["plan"]) else "synthesize"


def build_graph(pipeline: Any, checkpointer: Any = None):
    nodes = Nodes(pipeline)
    g = StateGraph(AgentState)
    for name in ("rewrite", "route", "chitchat", "split", "tool", "ask_user", "plan", "execute", "check", "synthesize", "final_check"):
        g.add_node(name, getattr(nodes, name))
    g.add_edge(START, "rewrite")
    g.add_edge("rewrite", "route")
    g.add_conditional_edges("route", _after_route, ["chitchat", "split"])
    g.add_edge("split", "tool")
    g.add_edge("chitchat", END)
    g.add_conditional_edges("tool", _after_tool, ["ask_user", "plan"])
    g.add_edge("ask_user", "tool")
    g.add_conditional_edges("plan", _after_plan, ["execute", "synthesize"])
    g.add_conditional_edges("execute", _after_execute, ["execute", "check"])
    g.add_conditional_edges("check", _after_check, ["execute", "synthesize"])
    g.add_edge("synthesize", "final_check")
    g.add_edge("final_check", END)
    return g.compile(checkpointer=checkpointer or InMemorySaver())


class AgentRunner:
    """Same call shape as RagPipeline.answer, plus thread_id for ask-back resume and a `steps` trace."""

    def __init__(self, pipeline: Any, checkpointer: Any = None) -> None:
        self.pipeline = pipeline
        self.graph = build_graph(pipeline, checkpointer)
        # conversation thread_id -> checkpoint thread of its latest question. Each new question gets a fresh checkpoint
        # thread so appended fields (parts, steps, user_answers) never mix two questions; only a pending ask-back resumes.
        # shortcut: in-memory map and InMemorySaver grow with every conversation and vanish on restart; Part D storage.
        self._latest: dict[str, str] = {}

    @property
    def llm(self) -> Any:
        return self.pipeline.llm

    @llm.setter
    def llm(self, value: Any) -> None:  # eval swaps in its counting wrapper
        self.pipeline.llm = value

    def answer(self, question: str, history: list[dict[str, Any]] | None = None, thread_id: str | None = None,
               **filters: Any) -> dict[str, Any]:
        thread_id = thread_id or str(uuid.uuid4())
        checkpoint = self._latest.get(thread_id)
        config = {"configurable": {"thread_id": checkpoint or "", "deadline": time.monotonic() + TIMEOUT_S},
                  "recursion_limit": RECURSION_LIMIT}
        if checkpoint and self.graph.get_state(config).next == ("ask_user",):  # answering our ask-back
            payload: Any = Command(resume=question)
        else:
            checkpoint = self._latest[thread_id] = f"{thread_id}:{uuid.uuid4().hex[:8]}"
            config["configurable"]["thread_id"] = checkpoint
            payload = {"question": question, "history": history or [], "filters": filters, "user_answers": [],
                       "parts": [], "steps": [], "retried": False, "timed_out": False}
        try:
            state = self.graph.invoke(payload, config)
        except GraphRecursionError:
            state = self.graph.get_state(config).values
            state["final"] = {**(state.get("tool_result") or {}), "status": "step_limit",
                              "answer": "Đã dừng vì vượt số bước cho phép; chưa đủ căn cứ để trả lời đầy đủ.",
                              "citations": []}
        if "__interrupt__" in state:  # waiting for the user: same shape as the pipeline's need_more_info answer
            final = state["tool_result"]
        else:
            final = state["final"]
        return {**final, "steps": state.get("steps", []), "thread_id": thread_id,
                "waiting_for_user": "__interrupt__" in state}
