"""The `understand` step: one structured reading of the (rewritten) question, used by routing. Written by code; the
LLM is only asked in the Q3 grey zone. Retrieval-side techniques (Q1, Q2, Q5) live in query.retriever."""

from __future__ import annotations

from typing import Any

from agent.planner import needs_plan
from forms.detect import is_form_question
from query.intent import IntentClassifier
from query.refs import direct_refs
from query.scope import out_of_scope
from query.terms import legal_terms


def understand(query: str, pipeline: Any, forms_on: bool) -> dict[str, Any]:
    """{terms, refs, form: classify() result | None, out_of_scope: topic id | None, answer: code answer | None}."""
    form = None
    if forms_on:
        embedder = getattr(getattr(pipeline, "router", None), "embedder", None)
        if embedder is None:  # no embedder (stub pipelines): the keyword step only
            form = {"form": is_form_question(query), "by": "keywords", "margin": None, "normalized": None}
        else:
            clf = getattr(pipeline, "_intent_classifier", None)
            if clf is None:
                clf = pipeline._intent_classifier = IntentClassifier(embedder)
            clf.llm = getattr(pipeline, "llm", None)  # read per question: eval wraps the LLM to count calls
            try:
                form = clf.classify(query)
            except Exception as exc:  # embedder failure: keep the keyword decision, record why
                form = {"form": is_form_question(query), "by": "keywords", "margin": None, "normalized": None,
                        "error": type(exc).__name__}
    topic = None if (form and form["form"]) or needs_plan(query) else out_of_scope(query)
    return {"terms": legal_terms(query), "refs": [f"{d} Điều {n}" for d, n in direct_refs(query, getattr(pipeline, "articles", None))],
            "form": form, "out_of_scope": topic["id"] if topic else None, "answer": topic["answer"] if topic else None}


def describe(u: dict[str, Any]) -> str:
    """Step detail shown to the user."""
    parts = []
    if u["form"]:
        parts.append(f"hỏi mẫu ({u['form']['by']})" if u["form"]["form"] else f"không hỏi mẫu ({u['form']['by']})")
    if u["refs"]:
        parts.append("tra thẳng " + ", ".join(u["refs"]))
    if u["terms"]:
        parts.append("thuật ngữ: " + "; ".join(u["terms"]))
    if u["out_of_scope"]:
        parts.append("ngoài dữ liệu: " + u["out_of_scope"])
    return " · ".join(parts) or "không đổi"
