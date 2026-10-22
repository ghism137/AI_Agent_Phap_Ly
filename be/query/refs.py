"""Q1 — query structuring: a question naming one indexed document AND Điều numbers that exist in it is answered from
those articles directly (payload filter), not from a dense search + 100 s rerank."""

from __future__ import annotations

import re
from typing import Any

from rag.doc_names import mentioned_docs
from validator.numbers import references

MAX_ARTICLES = 3


def direct_refs(question: str, articles: dict[str, set[str]] | None) -> list[tuple[str, str]]:
    """[(doc_name, "35"), ...] when the question names exactly one indexed document and up to 3 of its Điều; else []."""
    if not articles:
        return []
    docs = mentioned_docs(question, articles) & set(articles)
    numbers = sorted({n for kind, n in references(question) if kind == "điều"}, key=lambda n: (len(n), n))
    if len(docs) != 1 or not numbers or len(numbers) > MAX_ARTICLES:
        return []
    doc = next(iter(docs))
    if not all(n in articles[doc] for n in numbers):  # a missing Điều is the reference check's job (D32)
        return []
    return [(doc, n) for n in numbers]


def _order(item: dict) -> tuple:
    """Clause, then point order inside an article (payload has no offsets)."""
    meta = item["metadata"]
    clause = re.search(r"\d+", str(meta.get("clause") or ""))
    return (int(clause.group()) if clause else 0, str(meta.get("point") or ""))


def fetch_articles(store: Any, refs: list[tuple[str, str]]) -> list[dict[str, Any]]:
    """Every chunk of the named articles, in the retrieval result shape, ordered by clause/point."""
    from qdrant_client.models import FieldCondition, Filter, MatchAny, MatchValue
    out: list[dict[str, Any]] = []
    for doc, numbers in {d: [n for dd, n in refs if dd == d] for d, _ in refs}.items():
        flt = Filter(must=[FieldCondition(key="doc_name", match=MatchValue(value=doc)),
                           FieldCondition(key="article", match=MatchAny(any=[f"Điều {n}" for n in numbers]))])
        points, _ = store.client.scroll(store.collection_name, scroll_filter=flt, limit=200, with_payload=True,
                                        with_vectors=False)
        for point in points:
            payload = dict(point.payload or {})
            out.append({"chunk_id": str(payload.pop("chunk_id", point.id)), "vector_score": None, "rerank_score": None,
                        "content": str(payload.pop("content", "")), "metadata": payload})
    order = {f"Điều {n}": i for i, (_, n) in enumerate(refs)}
    return sorted(out, key=lambda r: (order.get(r["metadata"].get("article"), 99), _order(r)))
