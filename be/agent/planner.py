"""Planner: splits a question with several asks into one sub-question per ask (closed action list); code keeps only
valid ones. Each ask then goes through the phase 2 tool selector (D7, D29); asks no tool handles are looked up.
The planner's own "tool" / "ask_user" / "retrieve_again" entries are logged and dropped: code triggers those.
"""

from __future__ import annotations

import re
from typing import Any

ACTIONS = ("retrieve", "tool", "retrieve_again", "ask_user", "answer")
MAX_RETRIEVE = 3  # with the tool step: at most 4 working steps per question
MAX_QUERY_CHARS = 300

SCHEMA = {
    "type": "object", "additionalProperties": False, "required": ["steps"],
    "properties": {"steps": {"type": "array", "items": {
        "type": "object", "additionalProperties": False, "required": ["action", "query"],
        "properties": {"action": {"type": "string", "enum": list(ACTIONS)}, "query": {"type": ["string", "null"]}}}}},
}

SYSTEM = """Bạn lập kế hoạch tra cứu pháp luật. KHÔNG trả lời câu hỏi, KHÔNG tính toán, KHÔNG tự đặt con số.
Trả về danh sách bước:
- "retrieve": tra MỘT điểm pháp lý; "query" là câu hỏi con ngắn, độc lập, bằng tiếng Việt, không chứa con số tự đặt.
- "answer": kết thúc (query = null).
Quy tắc:
- Câu hỏi chỉ có một ý: đúng một bước "retrieve" với chính câu hỏi, rồi "answer".
- Câu hỏi gồm nhiều ý (ví dụ hỏi "được những gì", "quyền lợi gì", "phải làm gì" khi nghỉ việc): tách thành tối đa
  3 bước "retrieve", mỗi bước một ý (điều kiện hưởng, thời hạn báo trước, thủ tục...).
- Ý cần tính (tiền làm thêm, lãi, trợ cấp, tiền cọc, số ngày nghỉ...) cũng là một bước "retrieve" riêng: ghi lại đúng
  ý người dùng hỏi, KHÔNG tự tính, KHÔNG thêm con số."""


# Code decides whether the planner (one LLM call, 10-70 s) is needed at all: a question with two asks joined by
# "và"/";"/"?" or an open "được những gì" question. Otherwise the plan is the single-step pipeline's (fix e).
OPEN_ASKS = ("những gì", "quyền lợi gì", "phải làm gì", "gồm những")
ASK = re.compile(r"bao nhiêu|bao lâu|\bkhông\s*\??\s*$|\bgì\b|\bnào\b|thế nào|ra sao|\bsao\b|có được|có phải|mấy")
JOIN = re.compile(r",?\s+(?:và|còn|đồng thời|ngoài ra)\s+|[;?]\s+")


def needs_plan(query: str) -> bool:
    q = query.lower().strip()
    if any(a in q for a in OPEN_ASKS):
        return True
    return any(ASK.search(q[:m.start()]) and ASK.search(q[m.end():]) for m in JOIN.finditer(q))


def build_prompt(query: str, tool_summary: str) -> str:
    return f"Câu hỏi: {query}\nKết quả công cụ tính toán: {tool_summary}"


def validate_plan(raw: Any, query: str, tool_answered: bool) -> tuple[list[dict], list[str]]:
    """Retrieve steps to run and notes on what was dropped. Falls back to one lookup of the question itself."""
    notes, steps, seen = [], [], set()
    items = raw.get("steps") if isinstance(raw, dict) and isinstance(raw.get("steps"), list) else None
    if items is None:
        notes.append("planner output invalid")
        items = []
    for item in items:
        action = item.get("action") if isinstance(item, dict) else None
        text = (item.get("query") or "").strip() if isinstance(item, dict) else ""
        if action not in ACTIONS:
            notes.append(f"dropped unknown action {action!r}")
        elif action == "answer":
            break
        elif action != "retrieve":
            notes.append(f"dropped {action}: handled by code")
        elif not text or len(text) > MAX_QUERY_CHARS:
            notes.append("dropped retrieve without a usable query")
        elif text.lower() not in seen and len(steps) < MAX_RETRIEVE:
            seen.add(text.lower())
            steps.append({"action": "retrieve", "query": text})
    if not steps and not tool_answered:
        steps = [{"action": "retrieve", "query": query}]  # same as the single-step pipeline
    return steps, notes
