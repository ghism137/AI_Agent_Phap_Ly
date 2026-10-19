"""Turn facts extracted from the user's words into a rule call, a follow-up question, or a reasoned refusal.

Every number is parsed by code from text the user actually wrote; the LLM only points at that text.
"""

from __future__ import annotations

import importlib
import re
import unicodedata
from decimal import Decimal, InvalidOperation
from typing import Any

from legal_tools.specs import TOOL_SPECS, asked_params, civil, decree, labour
from rules.dan_su.late_payment import MAX_ANNUAL_RATE

SCALE = {"tỷ": 10**9, "triệu": 10**6, "tr": 10**6, "nghìn": 10**3, "ngàn": 10**3, "k": 10**3}
NUMBER = re.compile(r"(\d+(?:[.,   ]\d+)*)\s*(tỷ|triệu|tr\b|nghìn|ngàn|k\b)?")
NEGATION = re.compile(r"\b(chưa|không)\b")
ERRORS = frozenset({"missing", "ungrounded", "ambiguous", "unit", "out_of_range"})


def percent(rate: Decimal) -> str:
    return format((rate * 100).normalize(), "f")


def normalize(text: str) -> str:
    return re.sub(r"\s+", " ", unicodedata.normalize("NFC", text)).strip().lower()


def grounded(text: str | None, user_texts: list[str]) -> bool:
    """The extracted words must appear verbatim (up to case/spacing) in a message the user wrote."""
    needle = normalize(text or "").strip(" .,;:!?\"'")
    return bool(needle) and any(needle in normalize(t) for t in user_texts)


def _decimal_from(number: str) -> Decimal | None:
    """Vietnamese style: '.'/space group thousands, ',' marks decimals; '1.5' (one short group) is a decimal."""
    groups = re.split(r"[.,   ]", number)
    seps = re.findall(r"[.,   ]", number)
    if not seps:
        return Decimal(number)
    if "," in seps:
        if seps.count(",") > 1 or seps[-1] != ",":
            return None  # '10,000,000' or '1,5.000': ambiguous mix
        if len(groups[-1]) == 3 and len(seps) == 1:
            return None  # '1,500': 1.5 or 1500?
        whole = groups[:-1]
        if any(len(g) != 3 for g in whole[1:]):
            return None
        return Decimal("".join(whole) + "." + groups[-1])
    if all(len(g) == 3 for g in groups[1:]):
        return Decimal("".join(groups))
    if len(seps) == 1 and seps[0] == ".":
        return Decimal(number)  # '1.5'
    return None


def parse_quantity(text: str) -> Decimal | str:
    """Exactly one number (with an optional tỷ/triệu/nghìn scale) or an error code."""
    matches = list(NUMBER.finditer(normalize(text)))
    if len(matches) != 1:
        return "missing" if not matches else "ambiguous"
    try:
        value = _decimal_from(matches[0].group(1))
    except InvalidOperation:
        value = None
    if value is None:
        return "ambiguous"
    return value * SCALE[matches[0].group(2)] if matches[0].group(2) else value


def parse_rate(text: str) -> Decimal | str:
    """'15%', '15 %/năm', '15' -> 0.15. A bare 0 < x < 1 or a monthly rate is ambiguous and must be asked."""
    lowered = normalize(text)
    value = parse_quantity(lowered)
    if isinstance(value, str):
        return value
    if "tháng" in lowered:
        return "ambiguous"
    if "%" in lowered or "phần trăm" in lowered or value >= 1:
        return value / 100
    return "ambiguous"


def parse_fact(spec: dict, raw: dict | None, user_texts: list[str]) -> Any:
    """Return the value, or one of the error codes 'missing', 'ungrounded', 'ambiguous', 'unit', 'out_of_range'."""
    raw = raw or {}
    text, choice = raw.get("text"), raw.get("choice")
    if not text:
        return "missing"
    if not grounded(text, user_texts):
        return "ungrounded"
    kind = spec["kind"]
    if kind in ("choice", "flag"):
        allowed = ("yes", "no") if kind == "flag" else tuple(spec["choices"])
        if choice not in allowed:
            return "missing" if choice is None else "ambiguous"
        must, must_not = spec.get("evidence", {}).get(choice, (None, None))
        lowered = normalize(text)
        if (must and not re.search(must, lowered)) or (must_not and re.search(must_not, lowered)):
            return "ungrounded"  # the quoted words do not support this choice
        return choice == "yes" if kind == "flag" else choice
    if kind == "rate":
        return parse_rate(text)
    lowered = normalize(text)
    value = parse_quantity(lowered)
    if value == "missing" and kind == "count" and NEGATION.search(lowered):
        value = Decimal("0")  # "chưa từng nhận" -> 0 months
    if isinstance(value, str):
        return value
    unit = spec.get("unit")
    if unit == "tháng" and "năm" in lowered and "tháng" not in lowered:
        value *= 12
    elif unit == "năm" and "tháng" in lowered and "năm" not in lowered:
        value /= 12
    elif unit == "ngày" and re.search(r"tháng|năm|tuần", lowered):
        return "unit"  # months and weeks have no fixed day count here: ask in days
    low_ok = value > spec.get("min", 0) if spec.get("exclusive_min") or kind == "money" else value >= spec.get("min", 0)
    if not low_ok or ("max" in spec and value > spec["max"]):
        return "out_of_range"
    return value


def _decline(tool: str, reason: str, message: str, bases: list[dict], facts: dict, display: dict | None = None) -> dict:
    return {"status": "tool_declined", "tool": tool, "reason": reason, "message": message,
            "legal_bases": bases, "facts": _plain(facts), "display": display or {}}


def _plain(facts: dict) -> dict:
    return {k: str(v) if isinstance(v, Decimal) else v for k, v in facts.items()}


def check_declines(tool: str, facts: dict) -> dict | None:
    """Cases the approved scope does not compute (phase 2b backlog); each answers with its legal basis."""
    if tool == "lao_dong.insurance":
        return _decline(tool, "no_rate_table", "Chưa có bảng tỷ lệ đóng bảo hiểm đã được duyệt, nên hệ thống chưa tính "
                        "tiền đóng bảo hiểm.", [labour("Điều 168", "Khoản 1")], facts)
    if tool == "lao_dong.overtime" and facts.get("night") is True:
        return _decline(tool, "night_overtime", "Hệ thống chưa hỗ trợ tính tiền lương làm thêm giờ vào ban đêm.",
                        [labour("Điều 98", "Khoản 2"), labour("Điều 98", "Khoản 3"), decree("Điều 57", "Khoản 1")], facts)
    months, years = facts.get("worked_months"), facts.get("years_with_employer")
    if tool == "lao_dong.leave" and isinstance(months, Decimal) and isinstance(years, Decimal) \
            and months < 12 and years >= 5:
        return _decline(tool, "leave_proration_with_seniority", "Hệ thống chưa hỗ trợ tính số ngày nghỉ hằng năm khi "
                        "làm việc chưa đủ 12 tháng và có ngày nghỉ tăng thêm theo thâm niên.",
                        [decree("Điều 66", "Khoản 1"), labour("Điều 113", "Khoản 2"), labour("Điều 114")], facts)
    if tool == "dan_su.late_payment" and facts.get("debt_type") == "interest_bearing_loan":
        return _decline(tool, "interest_bearing_loan", "Hệ thống chưa hỗ trợ tính lãi khi chậm trả khoản vay có lãi.",
                        [civil("Điều 466", "Khoản 5")], facts)
    rate = facts.get("annual_rate")
    if tool == "dan_su.late_payment" and isinstance(rate, Decimal) and rate > MAX_ANNUAL_RATE:
        return _decline(tool, "rate_above_cap", f"Lãi suất thỏa thuận {percent(rate)}%/năm vượt mức trần "
                        f"{percent(MAX_ANNUAL_RATE)}%/năm; phần vượt quá không có hiệu lực, nên hệ thống không tính.",
                        [civil("Điều 468", "Khoản 1"), civil("Điều 357", "Khoản 2")], facts,
                        {"rate_percent": percent(rate), "cap_percent": percent(MAX_ANNUAL_RATE)})
    if tool == "dan_su.deposit" and facts.get("custom_agreement") is True:
        return _decline(tool, "custom_agreement", "Hai bên có thỏa thuận riêng về xử lý tiền cọc, nên kết quả theo thỏa "
                        "thuận đó; hệ thống không tính theo mức luật định.", [civil("Điều 328", "Khoản 2")], facts)
    return None


def _call(tool: str, facts: dict) -> dict:
    """Run the rule with the user's facts; returns tool_call {name, inputs, output, extra_bases, notes}."""
    params = TOOL_SPECS[tool]["params"]
    inputs = {name: (str(v) if isinstance(v, Decimal) else v) for name, v in facts.items()
              if name in params and not params[name].get("fact_only") and params[name]["kind"] != "config"}
    extra_bases, notes = [], []
    if tool in ("lao_dong.severance", "lao_dong.job_loss"):
        inputs["eligible"] = True  # amount "if eligible"; eligibility itself is not decided here (D4)
    domain, name = tool.split(".")
    output = importlib.import_module(f"legal_tools.{domain}.{name}").run(**inputs)
    if "eligible" in inputs:
        output["result"]["eligible"] = None if output["result"]["eligible"] else False
        notes.append("Chưa xác định người lao động có đủ điều kiện hưởng hay không.")
    if tool in ("lao_dong.severance", "lao_dong.job_loss"):  # the answer names Khoản 1 as the eligibility clause
        extra_bases.append(labour("Điều 46" if tool.endswith("severance") else "Điều 47", "Khoản 1"))
    if tool == "lao_dong.severance":  # lawful vs unlawful termination changes entitlement (BLLĐ Điều 40 K1, 41 K2)
        extra_bases += [labour("Điều 40", "Khoản 1"), labour("Điều 41", "Khoản 2")]
    if tool == "dan_su.late_payment":
        notes.append("Quy ước tính: một năm có 365 ngày (luật không quy định số ngày của năm).")
        if not facts.get("rate_agreed"):
            notes.append("Không có thỏa thuận lãi suất: áp dụng 50% mức lãi suất giới hạn 20%/năm.")
            extra_bases.append(civil("Điều 468", "Khoản 2"))
        if facts.get("debt_type") == "interest_free_loan":
            extra_bases.insert(0, civil("Điều 466", "Khoản 4"))
    return {"name": tool, "inputs": inputs, "output": output, "extra_bases": extra_bases, "notes": notes}


def run_tool(tool: str, raw_facts: dict, user_texts: list[str]) -> dict:
    """Outcome: tool_result (with tool_call), need_more_info (missing/invalid facts) or tool_declined."""
    specs = TOOL_SPECS[tool]["params"]
    facts, problems = {}, {}
    for name, spec in specs.items():
        if spec["kind"] == "config":
            continue
        value = parse_fact(spec, (raw_facts or {}).get(name), user_texts)
        if isinstance(value, str) and value in ERRORS:
            problems[name] = value
        else:
            facts[name] = value
    declined = check_declines(tool, facts)
    if declined:
        return declined
    needed = [name for name in asked_params(tool, facts) if name in problems]
    if needed:
        return {"status": "need_more_info", "tool": tool, "missing": needed,
                "problems": {n: problems[n] for n in needed}, "facts": _plain(facts)}
    return {"status": "tool_result", "tool_call": _call(tool, facts)}
