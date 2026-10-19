"""Vietnamese answer text for tool outcomes, built by code only (the LLM never writes these numbers)."""

from __future__ import annotations

from decimal import ROUND_HALF_UP, Decimal

from legal_tools.specs import TOOL_SPECS

RULE_HEADER = "\n\nCăn cứ pháp lý của phép tính:"
PROBLEM_TEXT = {
    "ambiguous": "thông tin bạn đưa chưa rõ con số hoặc đơn vị, vui lòng ghi rõ",
    "unit": "vui lòng ghi theo đơn vị {unit}",
    "out_of_range": "giá trị bạn đưa nằm ngoài khoảng hợp lệ",
}


def money(value: str) -> str:
    """Round to the đồng and group thousands with dots: '82191.78' -> '82.192'."""
    return f"{Decimal(value).quantize(Decimal('1'), ROUND_HALF_UP):,}".replace(",", ".")


def number(value: str) -> str:
    """Up to 2 decimals with a decimal comma: '5.8333' -> '5,83', '13' -> '13'."""
    rounded = Decimal(value).quantize(Decimal("0.01"), ROUND_HALF_UP).normalize()
    return format(rounded, "f").replace(".", ",")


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


def _result_lines(tool: str, inputs: dict, result: dict) -> tuple[list[str], dict]:
    """Sentences for one rule result plus every number they show (stored as tool_call['display'])."""
    if tool == "lao_dong.overtime":
        d = {"amount": money(result["amount"]), "hours": number(inputs["hours"]),
             "wage": money(inputs["hourly_wage"]), "multiplier": number(result["multiplier"])}
        lines = [f"Tiền lương làm thêm giờ tối thiểu: {d['amount']} đồng "
                 f"({d['hours']} giờ × {d['wage']} đồng/giờ × hệ số {d['multiplier']})."]
        if inputs["day_type"] == "public_holiday":
            lines.append("Khoản này chưa kể tiền lương ngày lễ, tết, ngày nghỉ có hưởng lương đối với người lao động "
                         "hưởng lương ngày.")
        return lines, d
    if tool == "lao_dong.leave":
        d = {"days": number(result["days"])}
        return [f"Số ngày nghỉ hằng năm: {d['days']} ngày làm việc (chưa làm tròn)."], d
    if tool in ("lao_dong.severance", "lao_dong.job_loss"):
        d = {"amount": money(result["amount"]), "years": number(result["benefit_years"]),
             "salary": money(inputs["average_salary"]), "min_months": "2", "min_worked_months": "12"}
        article, label = ("Điều 46", "trợ cấp thôi việc") if tool.endswith("severance") else ("Điều 47", "trợ cấp mất việc làm")
        if result["eligible"] is False:
            return [f"Thời gian làm việc thực tế chưa đủ {d['min_worked_months']} tháng, nên không thuộc trường hợp "
                    f"được {label} theo {article} Bộ luật Lao động."], d
        formula = ("× một nửa tháng lương" if tool.endswith("severance")
                   else f"× một tháng lương, ít nhất bằng {d['min_months']} tháng lương")
        return [f"Nếu bạn đủ điều kiện hưởng {label} theo {article} Bộ luật Lao động, số tiền là {d['amount']} đồng "
                f"(thời gian tính trợ cấp {d['years']} năm {formula}; tiền lương bình quân {d['salary']} đồng).",
                "Hệ thống chưa xác định bạn có đủ điều kiện hưởng hay không; điều kiện được nêu tại "
                f"{article} Khoản 1 Bộ luật Lao động."] + ([
                "Kết quả chỉ áp dụng nếu hợp đồng chấm dứt thuộc các trường hợp được hưởng, tùy việc chấm dứt hợp đồng là "
                "hợp pháp hay trái luật: người lao động đơn phương chấm dứt trái pháp luật thì không được trợ cấp thôi việc "
                "(Điều 40 Khoản 1); người sử dụng lao động đơn phương chấm dứt trái pháp luật mà người lao động không muốn "
                "tiếp tục làm việc thì vẫn được trợ cấp thôi việc theo Điều 46, ngoài các khoản khác (Điều 41 Khoản 2)."]
                if tool.endswith("severance") else []), d
    if tool == "dan_su.late_payment":
        d = {"interest": money(result["interest_amount"]), "total": money(result["total_amount"]),
             "rate": number(str(Decimal(result["annual_rate"]) * 100)), "days": number(inputs["overdue_days"])}
        return [f"Tiền lãi chậm trả: {d['interest']} đồng (làm tròn đến đồng), lãi suất {d['rate']}%/năm trong "
                f"{d['days']} ngày; tổng số tiền phải trả: {d['total']} đồng."], d
    if tool == "dan_su.deposit":
        d = {"depositor": money(result["amount_due_to_depositor"]), "recipient": money(result["amount_due_to_recipient"])}
        return [f"Bên đặt cọc nhận: {d['depositor']} đồng; bên nhận đặt cọc được hưởng: {d['recipient']} đồng."], d
    raise ValueError(f"No answer template for {tool}.")


def render_outcome(outcome: dict) -> str:
    """Answer text for tool_result / need_more_info / tool_declined; also fills tool_call['display']."""
    status = outcome["status"]
    if status == "tool_result":
        call = outcome["tool_call"]
        lines, call["display"] = _result_lines(call["name"], call["inputs"], call["output"]["result"])
        notes = "\n".join(f"Lưu ý: {n}" for n in call.get("notes", []))
        body = "\n".join(lines) + ("\n" + notes if notes else "")
        return body + bases_text(call["extra_bases"] + call["output"]["legal_bases"])
    if status == "need_more_info":
        specs = TOOL_SPECS[outcome["tool"]]["params"]
        asks = []
        for i, name in enumerate(outcome["missing"], 1):
            problem = PROBLEM_TEXT.get(outcome["problems"].get(name), "")
            suffix = f" ({problem.format(unit=specs[name].get('unit', ''))})" if problem else ""
            asks.append(f"{i}. {specs[name]['ask']}{suffix}")
        return ("Để tính chính xác (" + TOOL_SPECS[outcome["tool"]]["description"].rstrip(".")
                + "), tôi cần thêm các thông tin sau:\n" + "\n".join(asks)
                + "\nBạn có thể trả lời tất cả trong một tin nhắn.")
    if status == "tool_declined":
        return outcome["message"] + bases_text(outcome["legal_bases"])
    raise ValueError(f"Unknown tool outcome status: {status}")
