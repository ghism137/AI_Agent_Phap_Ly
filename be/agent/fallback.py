"""D43 layers 1 and 2 (default on): what the agent does when its lookups ground nothing.

Layer 2, RELATED_LOOKUP: one LLM call turns the question into the closest searchable legal question (same topic, no
new facts), looked up once; what that finds is labelled as the answer to that closest question, never to the user's.
Layer 1, CLARIFY_LOOKUP: still nothing grounded -> code lists the nearest articles the search found (headings, not
answers) and one LLM call writes up to 3 clarifying questions. Every LLM sentence is checked like an answer: numbers,
Điều and document names must come from the user's words (or, for questions, those headings). An LLM failure never
breaks the answer; the step trace names it.
"""

from __future__ import annotations

import os
from typing import Any

from rag.doc_names import display_name
from legal_tools.parsing import normalize
from validator.checks import check

MAX_QUESTIONS = 3
FALLBACK_QUESTION = ("Bạn có thể nói rõ hơn hoàn cảnh cụ thể và điều bạn muốn biết (quyền lợi, nghĩa vụ, khoản tiền "
                     "hay thủ tục) không?")
RELATED_NOTE = "Không tìm thấy căn cứ cho đúng câu bạn hỏi. Nội dung gần nhất hệ thống tìm được là cho câu"

RELATED_SYSTEM = """Bạn viết lại câu hỏi pháp luật của người dùng thành MỘT câu tra cứu gần nhất có thể tìm thấy trong
văn bản pháp luật Việt Nam. Giữ đúng chủ đề và đối tượng của người dùng; được dùng thuật ngữ pháp lý hoặc hỏi khái quát
hơn. KHÔNG thêm con số, dữ kiện, tên văn bản hay số điều mà người dùng không nói. KHÔNG trả lời. Không viết được câu
tra cứu có nghĩa thì trả về chuỗi rỗng."""

CLARIFY_SYSTEM = """Câu hỏi pháp luật của người dùng chưa tìm được căn cứ trong dữ liệu. Viết tối đa 3 câu hỏi NGẮN để
người dùng nói rõ hơn điều còn thiếu (đối tượng, hoàn cảnh, khoản tiền hay thủ tục nào, lĩnh vực nào). Chỉ hỏi: KHÔNG
trả lời, KHÔNG nêu nội dung luật, KHÔNG đưa con số."""


def related_enabled() -> bool:
    return os.getenv("RELATED_LOOKUP", "1") == "1"


def clarify_enabled() -> bool:
    return os.getenv("CLARIFY_LOOKUP", "1") == "1"


def headings(parts: list[dict], limit: int = 3) -> list[str]:
    """'Điều 98. Tiền lương làm thêm giờ… — Bộ luật Lao động…' for the nearest distinct articles the lookups found."""
    out, seen = [], set()
    for part in parts:
        for chunk in part.get("top_5_after_rerank") or []:
            meta = chunk.get("metadata") or {}
            key = (meta.get("doc_name"), meta.get("article"))
            if not meta.get("article") or key in seen:
                continue
            seen.add(key)
            first = (chunk.get("content") or "").strip().splitlines()[0] if chunk.get("content") else ""
            title = first if first.startswith(meta["article"]) else meta["article"]
            out.append(f"{title} — {display_name(meta.get('doc_name') or '')}")
            if len(out) == limit:
                return out
    return out


def related_query(llm: Any, query: str, users: list[str], parts: list[dict]) -> tuple[str | None, str]:
    """(closest searchable question or None, why) — None when the LLM fails or its question adds unbacked facts."""
    near = "\n".join(f"- {h}" for h in headings(parts))
    prompt = (f"Câu hỏi của người dùng: {query}"
              + (f"\nCác điều luật hệ thống đã tìm thấy nhưng chưa đủ căn cứ (chỉ để định hướng):\n{near}" if near else ""))
    try:
        raw = llm.generate(prompt, system_instruction=RELATED_SYSTEM, reasoning_effort="none",
                           schema={"type": "object", "additionalProperties": False, "required": ["query"],
                                   "properties": {"query": {"type": "string"}}})
    except Exception as exc:  # the layer is optional: report, keep the answer
        return None, f"llm {type(exc).__name__}"
    q = (raw or {}).get("query", "").strip() if isinstance(raw, dict) else ""
    if not q or len(q) > 300 or normalize(q) == normalize(query):
        return None, "no new question"
    if not check(q, users)["ok"]:
        return None, "added facts"
    return q, "ok"


def clarification(llm: Any, query: str, users: list[str], parts: list[dict]) -> tuple[str, dict]:
    """(text appended to the answer, {"questions", "nearest"})."""
    near = headings(parts)
    questions: list[str] = []
    try:
        raw = llm.generate(f"Câu hỏi của người dùng: {query}", system_instruction=CLARIFY_SYSTEM, reasoning_effort="none",
                           schema={"type": "object", "additionalProperties": False, "required": ["questions"],
                                   "properties": {"questions": {"type": "array", "items": {"type": "string"}}}})
        candidates = raw.get("questions", []) if isinstance(raw, dict) else []
    except Exception:  # code question below
        candidates = []
    for q in candidates:
        q = q.strip() if isinstance(q, str) else ""
        if q and len(q) <= 200 and q.endswith("?") and check(q, [*users, *near])["ok"] and q not in questions:
            questions.append(q)
    questions = questions[:MAX_QUESTIONS] or [FALLBACK_QUESTION]
    text = "Để tìm đúng căn cứ, bạn có thể nói rõ hơn:\n" + "\n".join(f"- {q}" for q in questions)
    if near:
        text += ("\nCác điều luật gần nhất hệ thống tìm thấy (chưa đủ căn cứ để trả lời câu của bạn):\n"
                 + "\n".join(f"- {h}" for h in near))
    return text, {"questions": questions, "nearest": near}
