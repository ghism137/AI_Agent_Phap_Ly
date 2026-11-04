"""Graph state. List fields with `add` are appended by every node that returns them (LangGraph reducer)."""

from __future__ import annotations

from operator import add
from typing import Annotated, Any

from typing_extensions import TypedDict


class AgentState(TypedDict, total=False):
    question: str                               # the user's message, as typed
    history: list[dict[str, Any]]               # earlier turns (cleaned by rag.reflection.clean_history)
    filters: dict[str, Any]                     # optional retrieval filters (domain, doc_type, ...)
    query: str                                  # standalone question after the phase 1 rewrite
    rewrite: dict[str, Any]
    route: dict[str, Any]                       # semantic router result
    asks: list[str]                             # one sub-question per ask (the query itself when it has one ask)
    tool_ask: str | None                        # the ask a tool handled; resume re-routes only this one
    user_answers: Annotated[list[str], add]     # answers given to ask-backs (interrupt/resume)
    tool_result: dict[str, Any] | None          # phase 2 tool outcome, None when no tool applies
    plan: list[dict[str, Any]]                  # validated steps still to run: {"action", "query"}
    cursor: int                                 # index of the next plan step
    parts: Annotated[list[dict[str, Any]], add]  # one grounded RAG result per retrieve step
    retried: bool                               # retrieve_again already used
    related_tried: bool                         # D43 layer 2: the closest-question lookup already tried
    timed_out: bool
    final: dict[str, Any]                       # the answer returned to the caller
    understanding: dict[str, Any]               # Phase QU: query.understand result (QU_ENABLED only)
    form_note: str                             # Part I: form question with no form found, said before the law answer
    steps: Annotated[list[dict[str, Any]], add]  # trace shown to the user: node, detail, seconds
