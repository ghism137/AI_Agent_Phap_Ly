"""TOOL_CONSOLIDATE=1 (read on every question, default 0): the tool selector as a fact-consolidation layer (D42).

Step 1 (LLM) picks the tool from short descriptions, with the QU legal-term hints and the tool of the previous round.
Step 2 (LLM) links the user's scattered messages to that tool's facts only (a small schema): each fact is the user's
own words, or a conflict listing the differing phrases. Code then keeps the facts confirmed in earlier rounds when the
new reading misses them. The LLM never computes, converts or fills a fact; code checks every quote (D7).
Off: router/tool_router.py alone, as before.
"""

from __future__ import annotations

import os
import time
from typing import Any

from legal_tools.parsing import ERRORS, parse_fact
from legal_tools.specs import tool_specs
from router.tool_router import NO_TOOL, RETRYABLE, check

SELECT_SYSTEM = """Bạn là bộ chọn công cụ tính toán pháp lý. Bạn KHÔNG tính toán, KHÔNG suy đoán.
Chọn đúng MỘT công cụ CHỈ KHI người dùng muốn hệ thống tính ra một con số (số tiền, số ngày) cho TRƯỜNG HỢP CỦA CHÍNH
HỌ, ví dụ "tính cho tôi...", "tôi được/phải trả bao nhiêu...", kèm hoàn cảnh. Chọn "none" khi người dùng hỏi quy định
chung, kể cả khi câu có con số: mức, tỷ lệ luật quy định ("ít nhất bằng bao nhiêu phần trăm"); cách tính hay cách xử lý
nói chung khi người dùng KHÔNG đưa số liệu của chính họ; có được hưởng hay không, điều kiện, khái niệm, thủ tục.
Thông tin có thể rải rác qua nhiều tin nhắn: xét tất cả. Thiếu dữ kiện vẫn chọn công cụ để hệ thống hỏi thêm. Nếu lượt
trước đang dùng một công cụ và tin nhắn mới là phần trả lời bổ sung cho nó, giữ công cụ đó."""
CLARIFY_RULE = ("\nChọn \"clarify\" khi người dùng muốn tính tiền hoặc số ngày cho chính họ nhưng không nói rõ khoản nào, "
                "hoặc không công cụ nào khớp (ví dụ chỉ nói \"tính lương cho tôi\"); hệ thống sẽ liệt kê các phép tính hỗ "
                "trợ.")
CLARIFY = "clarify"

EXTRACT_SYSTEM = """Bạn ghép dữ kiện cho MỘT công cụ đã chọn. Bạn KHÔNG tính toán, KHÔNG quy đổi đơn vị, KHÔNG suy đoán.
- Người dùng có thể kể rời rạc qua nhiều tin nhắn, theo thứ tự bất kỳ: đọc tất cả và gắn đúng cụm từ với đúng dữ kiện
  theo ngữ cảnh (ví dụ "đã làm 2 năm" là thời gian đã làm, không phải thời hạn hợp đồng).
- "text": chép NGUYÊN VĂN cụm từ NGẮN NHẤT trong tin nhắn của NGƯỜI DÙNG thể hiện dữ kiện, gồm con số và đơn vị đúng
  như người dùng viết; mỗi "text" chỉ chứa một con số. Không lấy từ câu đã viết lại, không tự viết. Không nói rõ: null.
- Một cụm từ có thể là căn cứ cho nhiều dữ kiện: chép nó vào từng dữ kiện mà nó thể hiện. Dữ kiện dạng số mà người
  dùng nói ở dạng phủ định ("không báo trước", "chưa từng nhận") thì chép cụm phủ định đó; code tự hiểu là 0.
- "choice": chỉ với dữ kiện dạng lựa chọn; chọn mã khớp với "text"; không rõ thì null.
- "conflict": khi người dùng đưa từ hai giá trị KHÁC NHAU cho cùng một dữ kiện mà không nói giá trị nào đúng, chép
  nguyên văn từng cụm vào "conflict" và để "text" null. Nếu người dùng đã tự sửa ("à nhầm, 10 triệu") thì lấy giá trị
  sau cùng vào "text", "conflict" để null. Không có mâu thuẫn: null.
- Dữ kiện đã xác nhận ở lượt trước: giữ nguyên, trừ khi người dùng nói giá trị khác.
Lưu ý: "average_salary" điền khi người dùng nói đó là lương BÌNH QUÂN của 6 tháng (gần nhất, cuối, liền kề) trước khi
nghỉ; con số "lương" chung chung, không nói bình quân 6 tháng, thì để null. "debt_type" phải chép
cụm nói về lãi của khoản vay, không chép "cho vay". Không tự đặt lý do chấm dứt hợp đồng, loại ngày, loại công việc hay
việc có thỏa thuận hay không."""


def consolidate_enabled() -> bool:
    return os.getenv("TOOL_CONSOLIDATE", "0") == "1"


def clarify_enabled() -> bool:
    """Layer 0 (D43, default on): a computation request no tool matches gets the list of supported computations."""
    return os.getenv("CLARIFY_TOOL", "1") == "1"


def _messages(user_texts: list[str]) -> str:
    return "\n".join(f"[{i}] {t}" for i, t in enumerate(user_texts, 1))


def select_prompt(question: str, user_texts: list[str], hints: list[str], previous: str | None) -> str:
    tools = "\n".join(f"- {name}: {spec['description']}" for name, spec in tool_specs().items())
    extra = (f"\nThuật ngữ pháp lý tương ứng với lời người dùng (do hệ thống nhận ra): {'; '.join(hints)}" if hints else "")
    extra += f"\nCông cụ đang dùng ở lượt trước: {previous}" if previous else ""
    return (f"Công cụ:\n{tools}\n\nTin nhắn của người dùng (cũ đến mới):\n{_messages(user_texts)}"
            f"\n\nCâu hỏi đã viết lại (chỉ để hiểu ý): {question}{extra}")


def extract_schema(tool: str) -> dict:
    facts = {}
    for name, param in tool_specs()[tool]["params"].items():
        if param["kind"] == "config":
            continue
        props: dict[str, Any] = {"text": {"type": ["string", "null"]},
                                 "conflict": {"type": ["array", "null"], "items": {"type": "string"}}}
        if param["kind"] in ("choice", "flag"):
            codes = list(param["choices"]) if param["kind"] == "choice" else ["yes", "no"]
            props["choice"] = {"type": ["string", "null"], "enum": [*codes, None]}
        facts[name] = {"type": "object", "properties": props, "required": list(props), "additionalProperties": False}
    return {"type": "object", "additionalProperties": False, "required": ["facts"],
            "properties": {"facts": {"type": "object", "properties": facts, "required": list(facts),
                                     "additionalProperties": False}}}


def extract_prompt(tool: str, question: str, user_texts: list[str], known: dict, feedback: str = "") -> str:
    spec, lines = tool_specs()[tool], []
    for name, param in spec["params"].items():
        if param["kind"] == "config":
            continue
        choices = ""
        if param["kind"] == "choice":
            choices = " lựa chọn: " + "; ".join(f"{k} = {v}" for k, v in param["choices"].items())
        elif param["kind"] == "flag":
            choices = " lựa chọn: yes; no"
        lines.append(f"- {name} ({param.get('unit', param['kind'])}): {param['ask']}{choices}")
    confirmed = "\n".join(f"- {n}: \"{v.get('text')}\"" + (f" ({v['choice']})" if v.get("choice") else "")
                          for n, v in known.items() if isinstance(v, dict) and v.get("text"))
    return (f"Công cụ: {tool}: {spec['description']}\nDữ kiện:\n" + "\n".join(lines)
            + (f"\n\nDữ kiện đã xác nhận ở lượt trước:\n{confirmed}" if confirmed else "")
            + f"\n\nTin nhắn của người dùng (cũ đến mới):\n{_messages(user_texts)}"
            + f"\n\nCâu hỏi đã viết lại (chỉ để hiểu ý, không chép dữ kiện từ đây): {question}" + feedback)


def _valid(param: dict, raw: dict | None, user_texts: list[str]) -> bool:
    value = parse_fact(param, raw, user_texts)
    return not (isinstance(value, str) and value in ERRORS)


def keep_known(tool: str, facts: dict, known: dict, user_texts: list[str]) -> dict:
    """A fact confirmed earlier stays when the new reading misses it (and is not a new conflict)."""
    params, merged = tool_specs()[tool]["params"], dict(facts)
    for name, old in known.items():
        new = merged.get(name) or {}
        if name in params and not new.get("conflict") and not _valid(params[name], new, user_texts) \
                and _valid(params[name], old, user_texts):
            merged[name] = old
    return merged


def consolidate(question: str, user_texts: list[str], llm: Any, known: dict | None = None,
                hints: list[str] | None = None) -> dict:
    """Same result shape as route_tool; never raises on LLM output."""
    started, attempts, feedback = time.perf_counter(), 0, ""
    previous = (known or {}).get("tool")
    base = {"tool": None, "facts": {}, "problems": [], "attempts": 0, "error": None}
    choices = [*tool_specs(), NO_TOOL, *([CLARIFY] if clarify_enabled() else [])]
    try:
        picked = llm.generate(select_prompt(question, user_texts, hints or [], previous),
                              system_instruction=SELECT_SYSTEM + (CLARIFY_RULE if clarify_enabled() else ""),
                              schema={"type": "object", "additionalProperties": False, "required": ["tool"],
                                      "properties": {"tool": {"type": "string", "enum": choices}}},
                              reasoning_effort="none")
    except RuntimeError as exc:
        return {**base, "problems": ["llm_error"], "error": str(exc), "latency_s": round(time.perf_counter() - started, 2)}
    tool = picked.get("tool") if isinstance(picked, dict) else None
    if tool == CLARIFY and clarify_enabled():
        return {**base, "clarify": True, "latency_s": round(time.perf_counter() - started, 2)}
    if tool not in tool_specs():
        problems = [] if tool == NO_TOOL else ["invalid_output"]
        return {**base, "problems": problems, "latency_s": round(time.perf_counter() - started, 2)}
    old_facts = ((known or {}).get("facts") or {}) if previous == tool else {}
    facts, problems, error = {}, [], None
    for attempts in (1, 2):
        try:
            raw = llm.generate(extract_prompt(tool, question, user_texts, old_facts, feedback), system_instruction=EXTRACT_SYSTEM,
                               schema=extract_schema(tool), reasoning_effort="none")
        except RuntimeError as exc:
            problems, error = ["llm_error"], str(exc)
            break
        _, facts, problems = check({"tool": tool, "facts": (raw or {}).get("facts") if isinstance(raw, dict) else None},
                                   user_texts)
        problems = [p for p in problems if p.split(": ")[-1] in RETRYABLE]
        if not problems:
            break
        feedback = ("\n\nLần trước có lỗi: " + "; ".join(problems) + ". Mỗi 'text' phải là cụm từ chép nguyên văn từ tin "
                    "nhắn người dùng, chỉ chứa một con số, và thể hiện đúng 'choice'; không nói rõ thì để null.")
    facts = keep_known(tool, facts, old_facts, user_texts)
    return {"tool": tool, "facts": facts, "problems": problems, "attempts": attempts, "error": error,
            "latency_s": round(time.perf_counter() - started, 2)}
