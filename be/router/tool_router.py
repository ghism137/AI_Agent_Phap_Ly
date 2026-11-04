"""Pick one legal tool (or none) and point at the user's words for each fact; code validates the output.

The LLM never computes, converts units or fills a fact the user did not state (decision D7, phase 2 item 6).
"""

from __future__ import annotations

import time
from typing import Any

from legal_tools.parsing import parse_fact
from legal_tools.specs import tool_specs

NO_TOOL = "none"
RETRYABLE = {"ungrounded", "ambiguous"}  # the LLM quoted badly; unit/range problems are the user's to fix

SYSTEM_INSTRUCTION = """Bạn là bộ chọn công cụ tính toán pháp lý. Bạn KHÔNG tính toán, KHÔNG quy đổi đơn vị, KHÔNG suy đoán.

Nhiệm vụ:
1. Chọn đúng MỘT công cụ CHỈ KHI người dùng muốn hệ thống tính ra một con số (số tiền, số ngày) cho TRƯỜNG HỢP
   CỦA CHÍNH HỌ, ví dụ "tính cho tôi...", "tôi được bao nhiêu tiền/ngày...", "tôi được những khoản gì" kèm hoàn cảnh.
   Chọn "none" khi người dùng hỏi quy định chung, kể cả khi câu có con số hoặc có vài dữ kiện:
   - mức, tỷ lệ luật quy định ("ít nhất bằng bao nhiêu phần trăm", "tối đa bao nhiêu ngày");
   - cách tính hay cách xử lý nói chung ("được tính thế nào", "xử lý ra sao") khi người dùng KHÔNG đưa số liệu của
     chính họ; nếu họ đưa số liệu của mình (ví dụ "tôi đặt cọc 20 triệu, tính tiền cọc thế nào") thì chọn công cụ;
   - có được hưởng hay không, điều kiện, khái niệm, thủ tục ("có được trợ cấp không", "là gì").
2. Với công cụ đã chọn, điền "facts". Mỗi dữ kiện có:
   - "text": chép NGUYÊN VĂN cụm từ NGẮN NHẤT trong tin nhắn của NGƯỜI DÙNG thể hiện dữ kiện đó, gồm con số và
     đơn vị đúng như người dùng viết (ví dụ "15 triệu", "2 giờ", "không làm ban đêm"). Mỗi "text" chỉ chứa một con số.
     Người dùng không nói rõ thì để null. Không lấy từ câu đã viết lại, không tự viết.
   - "choice": chỉ với dữ kiện dạng lựa chọn; chọn mã khớp với "text"; không rõ thì null.
3. Dữ kiện của công cụ khác và dữ kiện không được nói tới: null.
4. Khi đã đúng trường hợp ở mục 1 mà còn thiếu dữ kiện, vẫn chọn công cụ để hệ thống hỏi thêm; không chọn "none"
   chỉ vì thiếu dữ kiện.
Lưu ý: "average_salary" chỉ điền khi người dùng nói rõ đó là lương bình quân 06 tháng liền kề; con số "lương" chung
chung thì để null. "debt_type" phải chép cụm nói về lãi của khoản vay (ví dụ "lãi suất 12%/năm", "không lấy lãi"),
không chép "cho vay". Không tự đặt lý do chấm dứt hợp đồng, loại ngày, loại công việc hay việc có thỏa thuận hay không."""


def _all_params() -> dict[str, dict]:
    merged: dict[str, dict] = {}
    for spec in tool_specs().values():
        for name, param in spec["params"].items():
            if param["kind"] != "config":
                merged.setdefault(name, param)
    return merged


def response_schema() -> dict:
    facts = {}
    for name, param in _all_params().items():
        props: dict[str, Any] = {"text": {"type": ["string", "null"]}}
        if param["kind"] in ("choice", "flag"):
            codes = list(param["choices"]) if param["kind"] == "choice" else ["yes", "no"]
            props["choice"] = {"type": ["string", "null"], "enum": [*codes, None]}
        facts[name] = {"type": ["object", "null"], "properties": props, "required": list(props),
                       "additionalProperties": False}
    return {"type": "object", "additionalProperties": False, "required": ["tool", "facts"],
            "properties": {"tool": {"type": "string", "enum": [*tool_specs(), NO_TOOL]},
                           "facts": {"type": "object", "properties": facts, "required": list(facts),
                                     "additionalProperties": False}}}


def build_prompt(question: str, user_texts: list[str], feedback: str = "") -> str:
    tools = []
    for name, spec in tool_specs().items():
        params = []
        for p, param in spec["params"].items():
            if param["kind"] == "config":
                continue
            choices = ""
            if param["kind"] == "choice":
                choices = " lựa chọn: " + "; ".join(f"{k} = {v}" for k, v in param["choices"].items())
            elif param["kind"] == "flag":
                choices = " lựa chọn: yes; no"
            params.append(f"    - {p} ({param.get('unit', param['kind'])}): {param['ask']}{choices}")
        tools.append(f"- {name}: {spec['description']}\n" + "\n".join(params))
    messages = "\n".join(f"[{i}] {t}" for i, t in enumerate(user_texts, 1))
    return (f"Công cụ:\n" + "\n".join(tools) + f"\n\nTin nhắn của người dùng (cũ đến mới):\n{messages}"
            f"\n\nCâu hỏi đã viết lại (chỉ để hiểu ý, không chép dữ kiện từ đây): {question}" + feedback)


def check(response: Any, user_texts: list[str]) -> tuple[str | None, dict, list[str]]:
    """Return (tool, facts of that tool, problems that justify one retry)."""
    if not isinstance(response, dict) or response.get("tool") not in (*tool_specs(), NO_TOOL):
        return None, {}, ["invalid_output"]
    tool = response["tool"]
    if tool == NO_TOOL:
        return None, {}, []
    raw = response.get("facts") if isinstance(response.get("facts"), dict) else {}
    facts, problems = {}, []
    for name, spec in tool_specs()[tool]["params"].items():
        if spec["kind"] == "config":
            continue
        value = raw.get(name) if isinstance(raw.get(name), dict) else None
        verdict = parse_fact(spec, value, user_texts)
        if isinstance(verdict, str) and verdict in RETRYABLE:
            problems.append(f"{name}: {verdict}")
        facts[name] = value
    return tool, facts, problems


def route_tool(question: str, user_texts: list[str], llm: Any) -> dict:
    """One LLM call, plus one retry when the output fails the code checks; never raises on LLM output."""
    started, attempts, feedback = time.perf_counter(), 0, ""
    tool, facts, problems, error = None, {}, [], None
    for attempts in (1, 2):
        try:
            response = llm.generate(build_prompt(question, user_texts, feedback), system_instruction=SYSTEM_INSTRUCTION,
                                    schema=response_schema(), reasoning_effort="none")
        except RuntimeError as exc:
            tool, facts, problems, error = None, {}, ["llm_error"], str(exc)
            break
        tool, facts, problems = check(response, user_texts)
        if not problems:
            break
        feedback = ("\n\nLần trước có lỗi: " + "; ".join(problems)
                    + ". Mỗi 'text' phải là cụm từ chép nguyên văn từ tin nhắn người dùng, chỉ chứa một con số, và"
                    " phải thể hiện đúng 'choice' đã chọn; người dùng không nói rõ thì để null.")
    return {"tool": tool, "facts": facts, "problems": problems, "attempts": attempts, "error": error,
            "latency_s": round(time.perf_counter() - started, 2)}
