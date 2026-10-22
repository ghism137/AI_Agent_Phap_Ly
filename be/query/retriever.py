"""Retriever wrapper for Phase QU, same search() shape as RerankingRetriever: (top_20, top_5).

Q1 named document + Điều -> those articles (rerank only when more than 5 chunks)
Q2 everyday words -> legal terms appended to the search/rerank query
Q5 (QU_MULTIQUERY) the LLM writes 2 legal rephrasings; each takes a cheap dense top 20, Reciprocal Rank Fusion merges
   them with the original list, and the reranker runs once on the fused top 20.
QU_ENABLED=0 -> the wrapped retriever, unchanged.
"""

from __future__ import annotations

import re
from typing import Any

from query import multiquery_enabled, qu_enabled
from query.refs import direct_refs, fetch_articles
from query.terms import expand
from validator.numbers import references

RRF_K = 60
SYSTEM = """Bạn viết lại câu hỏi pháp luật để TÌM KIẾM văn bản luật Việt Nam. KHÔNG trả lời câu hỏi.
Viết đúng 2 câu tìm kiếm ngắn, dùng thuật ngữ pháp lý trong văn bản luật (ví dụ "đơn phương chấm dứt hợp đồng lao động",
"nghỉ hằng năm", "làm thêm giờ"), giữ nguyên ý người hỏi. KHÔNG thêm con số, số Điều, tên văn bản hay dữ kiện mà câu hỏi
không có."""
SCHEMA = {"type": "object", "additionalProperties": False, "required": ["queries"],
          "properties": {"queries": {"type": "array", "items": {"type": "string"}}}}


class UnderstandingRetriever:
    def __init__(self, base: Any, store: Any, articles: dict[str, set[str]] | None, llm: Any = None,
                 owner: Any = None) -> None:
        self.base, self.store, self.articles, self._llm, self.owner = base, store, articles, llm, owner
        self.last_route = "dense"  # direct | dense | multi | multi_fallback: read by eval and the step trace

    @property
    def llm(self) -> Any:
        """The owner's LLM at call time (eval swaps in a counting wrapper), else the one given."""
        return getattr(self.owner, "llm", None) or self._llm

    @property
    def articles(self) -> dict[str, set[str]] | None:
        return getattr(self.owner, "articles", None) or self._articles

    @articles.setter
    def articles(self, value: dict[str, set[str]] | None) -> None:
        self._articles = value

    def search(self, query: str, **filters: Any) -> tuple[list[dict], list[dict]]:
        if not qu_enabled():
            self.last_route = "dense"
            return self.base.search(query, **filters)
        refs = direct_refs(query, self.articles)
        if refs:
            chunks = fetch_articles(self.store, refs)
            if chunks:
                self.last_route = "direct"
                return chunks, (chunks if len(chunks) <= 5 else self._rerank(expand(query), chunks))
        search_query = expand(query)
        variants = self._variants(query) if multiquery_enabled() and self.llm is not None else []
        if not variants:
            self.last_route = "multi_fallback" if multiquery_enabled() else "dense"
            return self.base.search(search_query, **filters)
        self.last_route = "multi"
        lists = [self.base.retriever.search(q, **filters) for q in [search_query, *variants]]
        fused = rrf(lists)[:20]
        top_20 = [{"chunk_id": r["chunk_id"], "vector_score": r["score"], "rerank_score": None, "content": r["content"],
                   "metadata": r["metadata"]} for r in fused]
        return top_20, self._rerank(search_query, top_20)

    def _rerank(self, query: str, items: list[dict]) -> list[dict]:
        scores = self.base.reranker.score(query, [i["content"] for i in items])
        return sorted(({**i, "rerank_score": s} for i, s in zip(items, scores)), key=lambda i: i["rerank_score"],
                      reverse=True)[:5]

    def _variants(self, query: str) -> list[str]:
        try:
            raw = self.llm.generate(query, system_instruction=SYSTEM, schema=SCHEMA, reasoning_effort="none")
            return checked_variants(query, raw.get("queries") or [])
        except (RuntimeError, ValueError, TypeError, AttributeError):  # LLM down or bad output: plain dense search
            return []


def checked_variants(query: str, variants: list) -> list[str]:
    """Drop rephrasings that add a number or a Điều/Khoản reference, repeat the question, or run long."""
    numbers, refs = set(re.findall(r"\d+", query)), references(query)
    out = []
    for v in variants[:2]:
        v = str(v).strip()
        if (v and len(v) <= 200 and v.lower() != query.lower() and set(re.findall(r"\d+", v)) <= numbers
                and references(v) <= refs and v not in out):
            out.append(v)
    return out


def rrf(lists: list[list[dict]]) -> list[dict]:
    """Reciprocal Rank Fusion: score = sum 1/(60 + rank) over the lists a chunk appears in; ties keep first-seen order."""
    scores: dict[str, float] = {}
    first: dict[str, dict] = {}
    for results in lists:
        for rank, item in enumerate(results, start=1):
            scores[item["chunk_id"]] = scores.get(item["chunk_id"], 0.0) + 1.0 / (RRF_K + rank)
            first.setdefault(item["chunk_id"], item)
    return [first[c] for c in sorted(scores, key=lambda c: -scores[c])]
