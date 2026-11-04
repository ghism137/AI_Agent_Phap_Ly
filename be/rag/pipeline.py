"""Reflection (+ follow-up rewrite) -> routing -> [tool router -> rule | Qdrant Top 20 -> rerank Top 5 -> grounded LLM answer]."""

from __future__ import annotations

import argparse
import json
import sys
from typing import Any

from legal_tools.render import render_menu, render_outcome
from legal_tools.specs import tool_specs
from legal_tools.runner import run_tool
from router.tool_consolidator import consolidate, consolidate_enabled
from validator.checks import validate_rag, validate_tool
from rag.prompt import INSUFFICIENT, RESPONSE_SCHEMA, SYSTEM_INSTRUCTION, build_prompt, render_answer
from rag.reflection import EVIDENCE_HEADER, clean_history, reflect_question, reflect_route, retrieve_with_reflection, rewrite_followup


class RagPipeline:
    def __init__(self, router: Any, retriever: Any, llm: Any, tool_router: Any = None) -> None:
        self.router, self.retriever, self.llm, self.tool_router = router, retriever, llm, tool_router

    def answer_with_tool(self, query: str, question: str, history: Any, base: dict,
                         extra_user_texts: list[str] | None = None, known: dict | None = None,
                         hints: list[str] | None = None) -> dict[str, Any] | None:
        """Decision D7: every legal question may need a rule; None means 'no tool', continue with RAG.
        extra_user_texts: the user's answers to an ask-back (agent resume), read as the user's own words.
        known/hints (TOOL_CONSOLIDATE only): the previous round's tool_route and the QU legal terms."""
        user_texts = [m["content"] for m in clean_history(history) if m["role"] == "user"] + [question]
        user_texts += extra_user_texts or []
        if consolidate_enabled():  # D42: two-step selector with memory and conflicts
            route = consolidate(query, user_texts, self.llm, known, hints)
        else:
            route = self.tool_router(query, user_texts, self.llm)
        base["tool_route"] = {k: route[k] for k in ("tool", "facts", "attempts", "problems", "error", "latency_s")}
        if route.get("clarify"):  # D43 layer 0: a computation request no tool matches
            result = {**base, "answer": render_menu(), "citations": [], "status": "clarify_tool", "tool_call": None,
                      "missing": [], "decline_reason": None}
            return validate_tool(result, user_texts, tool_specs())
        if not route["tool"]:
            return None
        outcome = run_tool(route["tool"], route["facts"], user_texts)
        answer = render_outcome(outcome)
        tool_call = outcome.get("tool_call") or {"name": outcome["tool"], "inputs": outcome.get("facts", {}),
                                                 "output": None, "display": outcome.get("display", {}),
                                                 "legal_bases": outcome.get("legal_bases", [])}
        result = {**base, "answer": answer, "citations": [], "status": outcome["status"], "tool_call": tool_call,
                  "missing": outcome.get("missing", []), "decline_reason": outcome.get("reason")}
        return validate_tool(result, user_texts, tool_specs())

    def answer(self, question: str, history: list[dict[str, Any]] | None = None, **filters: Any) -> dict[str, Any]:
        rewrite = rewrite_followup(reflect_question(question), history, self.llm)
        query = rewrite["question"]
        route = reflect_route(self.router.route(query))
        # Retrieval (~100 s of CPU reranking) only runs once no rule answers the question.
        base = {"query": query, "route": route, "original_question": question, "rewrite": rewrite}
        if route["intent"] == "chitchat":
            return {**base, "answer": "Xin chào! Bạn muốn tra cứu vấn đề pháp luật nào?",
                    "citations": [], "status": "chitchat"}
        if self.tool_router is not None:
            tool_answer = self.answer_with_tool(query, reflect_question(question), history, base)
            if tool_answer is not None:
                return tool_answer
        elif route["intent"] == "legal_tool":
            return {**base, "answer": INSUFFICIENT + " Yêu cầu này cần Rule Engine để tính hoặc xác định kết quả; module đó chưa được tích hợp.",
                    "citations": [], "status": "requires_rule_engine"}
        return self.answer_with_rag(query, question, history, base, route, **filters)

    def answer_with_rag(self, query: str, question: str, history: Any, base: dict, route: dict,
                        **filters: Any) -> dict[str, Any]:
        """Qdrant Top 20 -> rerank Top 5 -> grounded LLM answer -> validator, for one (sub-)question."""
        retrieved = retrieve_with_reflection(query, self.router, self.retriever, route=route, **filters)
        base = {**base, **retrieved}
        prompt, sources = build_prompt(query, retrieved["top_5_after_rerank"])
        base["context_chunk_ids"] = list(sources)
        base["excluded_context"] = [
            {"chunk_id": item.get("chunk_id"),
             "reason": "Thiếu chunk_id, nội dung, tên văn bản, Điều hoặc nguồn để trích dẫn."}
            for item in retrieved["top_5_after_rerank"][:5]
            if item.get("chunk_id") not in sources
        ]
        if not sources:
            return {**base, "answer": INSUFFICIENT, "citations": [], "status": "insufficient_context"}
        response = self.llm.generate(prompt, system_instruction=SYSTEM_INSTRUCTION, schema=RESPONSE_SCHEMA)
        user_texts = [m["content"] for m in clean_history(history) if m["role"] == "user"] + [reflect_question(question)]
        return validate_rag({**base, **render_answer(response, sources)}, sources, user_texts, EVIDENCE_HEADER)


def main(argv: list[str] | None = None) -> int:
    from embeddings.bge_m3 import BgeM3Embedder
    from embeddings.bge_reranker import CrossEncoderReranker
    from llm.openai_compat import OpenAICompatClient
    from retrieval.qdrant_store import QdrantStore
    from retrieval.retriever import RerankingRetriever, Retriever
    from router.semantic_router import DOMAINS, SemanticRouter
    from router.tool_router import route_tool

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("question", nargs="?")
    parser.add_argument("--collection", default="legal_chunks")
    parser.add_argument("--domain", choices=DOMAINS)
    parser.add_argument("--doc-type")
    parser.add_argument("--year", type=int)
    parser.add_argument("--status")
    parser.add_argument("--json", action="store_true", help="Include route, Top 20, Top 5 and citations")
    args = parser.parse_args(argv)
    question = args.question if args.question is not None else input("Câu hỏi: ")
    llm = store = None
    try:
        reflect_question(question)
        llm = OpenAICompatClient()  # Fail early on missing .env, before loading embedding models.
        embedder = BgeM3Embedder()
        store = QdrantStore(collection_name=args.collection)
        retriever = RerankingRetriever(Retriever(embedder, store), CrossEncoderReranker())
        result = RagPipeline(SemanticRouter(embedder), retriever, llm, tool_router=route_tool).answer(
            question, domain=args.domain, doc_type=args.doc_type, year=args.year, status=args.status,
        )
        print(json.dumps(result, ensure_ascii=False, indent=2) if args.json else result["answer"])
        return 0
    except (ValueError, RuntimeError) as exc:
        print(str(exc), file=sys.stderr)
        return 1
    finally:
        if llm is not None:
            llm.close()
        if store is not None:
            store.client.close()


if __name__ == "__main__":
    raise SystemExit(main())
