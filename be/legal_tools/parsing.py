"""Read one fact from the user's own words: a number (with tỷ/triệu/nghìn scale and unit checks), a rate or a choice.

Every number is parsed by code from text the user actually wrote; the LLM only points at that text.
"""

from __future__ import annotations

import re
import unicodedata
from decimal import Decimal, InvalidOperation
from typing import Any

SCALE = {"tỷ": 10**9, "triệu": 10**6, "tr": 10**6, "nghìn": 10**3, "ngàn": 10**3, "k": 10**3}
NUMBER = re.compile(r"(\d+(?:[.,   ]\d+)*)\s*(tỷ|triệu|tr\b|nghìn|ngàn|k\b)?")
NEGATION = re.compile(r"\b(chưa|không)\b")
ERRORS = frozenset({"missing", "ungrounded", "ambiguous", "unit", "out_of_range"})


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
