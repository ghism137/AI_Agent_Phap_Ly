"""Vietnamese answer text for tool outcomes, built by code only (the LLM never writes these numbers)."""

from __future__ import annotations

from legal_tools.specs import active_tools, tool_specs

RULE_HEADER = "\n\nCăn cứ pháp lý của phép tính:"
PROBLEM_TEXT = {
    "ambiguous": "thông tin bạn đưa chưa rõ con số hoặc đơn vị, vui lòng ghi rõ",
    "unit": "vui lòng ghi theo đơn vị {unit}",
    "out_of_range": "giá trị bạn đưa nằm ngoài khoảng hợp lệ",
    "conflict": "bạn đã đưa nhiều giá trị khác nhau: {candidates}; vui lòng cho biết giá trị đúng",
}


def bases_text(bases: list[dict]) -> str:
    lines = []
    specific = {(b["document"], b["article"]) for b in bases if b and b.get("clause")}
    for b in bases:
        if not b or (not b.get("clause") and (b["document"], b["article"]) in specific):
            continue  # e.g. the overtime rule lists "Điều 98" without a clause when night work does not apply
        where = " ".join(x for x in (b.get("point"), b.get("clause"), b.get("article")) if x)
        line = f"- {where}, {b['document']} (nguồn: {b['source']})"
        if line not in lines:
            lines.append(line)
    return RULE_HEADER + "\n" + "\n".join(lines) if lines else ""


def render_menu() -> str:
    """Layer 0 (D43): what the system can compute, from the tool registry, when the user asked for a computation
    without saying which."""
    items = [t.description for t in active_tools().values() if t.in_menu]
    return ("Bạn muốn tính khoản nào? Hệ thống hiện tính được:\n" + "\n".join(f"- {d}" for d in items)
            + "\nHãy nêu khoản cần tính và hoàn cảnh của bạn (mức lương, số giờ, số ngày, loại hợp đồng...); hệ thống sẽ "
            "hỏi thêm nếu còn thiếu. Hệ thống chưa tính được lương thực nhận (Gross/Net), thuế thu nhập cá nhân hay tiền "
            "đóng bảo hiểm xã hội, vì dữ liệu chưa có các văn bản này.")


def render_outcome(outcome: dict) -> str:
    """Answer text for tool_result / need_more_info / tool_declined; also fills tool_call['display']."""
    status = outcome["status"]
    if status == "tool_result":
        call = outcome["tool_call"]
        lines, call["display"] = active_tools()[call["name"]].render(call["inputs"], call["output"]["result"])
        notes = "\n".join(f"Lưu ý: {n}" for n in call.get("notes", []))
        body = "\n".join(lines) + ("\n" + notes if notes else "")
        return body + bases_text(call["extra_bases"] + call["output"]["legal_bases"])
    if status == "need_more_info":
        specs = tool_specs()[outcome["tool"]]["params"]
        asks = []
        for i, name in enumerate(outcome["missing"], 1):
            problem = PROBLEM_TEXT.get(outcome["problems"].get(name), "")
            candidates = " / ".join(f"\"{c}\"" for c in outcome.get("conflicts", {}).get(name, []))
            suffix = f" ({problem.format(unit=specs[name].get('unit', ''), candidates=candidates)})" if problem else ""
            asks.append(f"{i}. {specs[name]['ask']}{suffix}")
        context = "".join(line + "\n" for line in outcome.get("context", []))
        return (context + "Để tính chính xác (" + tool_specs()[outcome["tool"]]["description"].rstrip(".")
                + "), tôi cần thêm các thông tin sau:\n" + "\n".join(asks)
                + "\nBạn có thể trả lời tất cả trong một tin nhắn.")
    if status == "tool_declined":
        return outcome["message"] + bases_text(outcome["legal_bases"])
    raise ValueError(f"Unknown tool outcome status: {status}")
