"""Find forms in the `legal_forms` collection: by number (code) or by need (vector search). No LLM.

A form is every point with one form_key; its first provision (parts in source order) is what the answer shows and
other provisions under the key are copies from other sources (byte-identical parts, checked at index time).
"""

from __future__ import annotations

from collections import defaultdict
from typing import Any

from forms.parse import parse

COLLECTION = "legal_forms"
# shortcut: rerank floor for "a form matches this need", set on golden_forms (in-sample) only: matches 0.9-0.99, needs
# with no form (lawsuit, divorce) <= 0.01; revisit with more questions
MIN_RERANK = 0.3


def _norm_no(form_no: str | None) -> str:
    return (form_no or "").replace(" ", "").lower()


class FormIndex:
    def __init__(self, client: Any, embedder: Any, reranker: Any, collection: str = COLLECTION) -> None:
        self.client, self.embedder, self.reranker, self.collection = client, embedder, reranker, collection
        by_key: dict[str, dict[str, list[dict]]] = defaultdict(lambda: defaultdict(list))
        offset = None
        while True:
            points, offset = client.scroll(collection, limit=500, offset=offset, with_payload=True, with_vectors=False)
            for point in points:
                by_key[point.payload["form_key"]][point.payload["provision_id"]].append(point.payload)
            if offset is None:
                break
        self.forms = {key: self._form(key, provisions) for key, provisions in by_key.items()}

    @staticmethod
    def _form(key: str, provisions: dict[str, list[dict]]) -> dict[str, Any]:
        groups = [sorted(parts, key=lambda p: p["part"]) for _, parts in sorted(provisions.items())]
        main = groups[0]
        text = "\n".join(p["content"] for p in main)
        fragment = any(p["is_fragment"] for g in groups for p in g)
        return {"key": key, "form_no": main[0]["form_no"], "title": main[0]["title"], "doc_number": main[0]["doc_number"],
                "doc_type": main[0].get("doc_type"), "source_kind": main[0].get("source_kind", "official"),
                "fragment": fragment, "content": text, "parsed": parse({"content": text, "is_fragment": fragment}),
                "hashes": tuple(p["content_hash"] for p in main),
                "sources": [g[0].get("source_refs") or [] for g in groups]}

    def by_number(self, form_no: str, doc_prefixes: list[str]) -> list[dict[str, Any]]:
        """Forms with that number, in the documents the question names (all documents when it names none)."""
        wanted = _norm_no(form_no)
        found = [f for f in self.forms.values() if _norm_no(f["form_no"]) == wanted
                 and (not doc_prefixes or any(f["doc_number"].startswith(p) for p in doc_prefixes))]
        return sorted(found, key=lambda f: f["key"])

    def search(self, query: str, limit: int = 3) -> list[tuple[dict[str, Any], float]]:
        """Best forms for a need: vector search (top 20 points -> 10 forms), then the cross-encoder on the same short text
        that was embedded (number, title, sections, opening); forms under MIN_RERANK are dropped."""
        from forms.index import retrieval_text
        vector = self.embedder.encode([query])[0]
        points = self.client.query_points(self.collection, query=vector, limit=20, with_payload=["form_key"]).points
        keys = list(dict.fromkeys(point.payload["form_key"] for point in points))[:10]
        if not keys:
            return []
        scores = self.reranker.score(query, [retrieval_text(self.forms[k], limit=800) for k in keys])
        ranked = sorted(zip(keys, scores), key=lambda kv: -kv[1])
        return [(self.forms[key], float(score)) for key, score in ranked if score >= MIN_RERANK][:limit]
