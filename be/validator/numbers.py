"""Numbers in Vietnamese legal text, normalised so the same quantity matches however it is written.

'15 triệu' == '15.000.000', '1,5' == '1.5', '12 tháng' also counts as '1 năm', 'mười hai tháng' == '12 tháng'.
List markers ('(3)', '1.', 'a)') and legal references (Điều/Khoản/điểm, document numbers) are not quantities;
callers check references separately.
"""

from __future__ import annotations

import re
import unicodedata
from decimal import Decimal, InvalidOperation

UNIT_WORDS = "ngày|tháng|năm|giờ|tuần|lần|phút|người|phần trăm|%"
DIGITS = {"một": 1, "hai": 2, "ba": 3, "bốn": 4, "tư": 4, "năm": 5, "lăm": 5, "sáu": 6, "bảy": 7, "tám": 8, "chín": 9}
WORD = "(một|hai|ba|bốn|tư|năm|lăm|sáu|bảy|tám|chín)"
# "mười hai", "hai mươi", "hai mươi lăm", "mười", "năm" — only when a unit follows, so "năm" (year) is not read as 5.
SPELLED = re.compile(
    r"\b(?:(mười)(?:\s+" + WORD + r")?|" + WORD + r"\s+mươi(?:\s+" + WORD + r")?|" + WORD + r")\s+(?=(?:"
    + UNIT_WORDS + r")\b)")
SEP = "[.,  ]"  # thousands/decimal separators, incl. the no-break spaces LLMs emit; a plain space is not one
SCALE = {"tỷ": Decimal(10**9), "triệu": Decimal(10**6), "nghìn": Decimal(10**3), "ngàn": Decimal(10**3)}
QUANTITY = re.compile(r"(\d+(?:" + SEP + r"\d+)*)\s*(tỷ|triệu|nghìn|ngàn)?\s*(" + UNIT_WORDS + r")?")
# "khoản 20%" is an amount ("khoản tiền"), not Khoản 20: a legal reference is never followed by a unit (seen on FU13).
NOT_AMOUNT = r"(?!\s*(?:%|phần trăm|đồng|triệu|tỷ|nghìn|ngày|tháng|năm|giờ))"
DOC_NUMBER = re.compile(r"\b\d+/\d{4}/[\wđ\-]+", re.IGNORECASE)
# One legal reference or a run of them: "Điều 12", "điều 12, 13 và 14", "các điều: 123, 124, 173", "từ Điều 5 đến
# Điều 8", "khoản 1 và khoản 2". A number followed by a unit ends the run ("Điều 12, 30 ngày" -> only Điều 12).
_ITEM = r"\d+[a-zđ]?\b" + NOT_AMOUNT
_JOIN = r"\s*(?:,|;|và|hoặc|đến|tới|-|–)\s*"
REFERENCE_RUN = re.compile(r"\b(điều|khoản|điểm|chương|mục)(?:\s*:)?\s+(" + _ITEM + r"(?:" + _JOIN + r"(?:\1\s+)?"
                           + _ITEM + r")*)", re.IGNORECASE)
RANGE_MAX = 100  # "từ Điều 5 đến Điều 8" covers 6 and 7; a wider span is more likely a misread than a range
LIST_MARKERS = re.compile(r"(?m)^\s*(?:\(?\d{1,2}[.)]|[a-zđ]\))\s|\(\d{1,2}\)")


def _spelled(match: re.Match) -> str:
    tens_word, after_ten, tens_digit, units_digit, single = match.groups()
    if tens_word:
        value = 10 + (DIGITS[after_ten] if after_ten else 0)
    elif tens_digit:
        value = DIGITS[tens_digit] * 10 + (DIGITS[units_digit] if units_digit else 0)
    else:
        value = DIGITS[single]
    return f"{value} "


def _decimal(token: str) -> Decimal | None:
    """'.' groups thousands, ',' marks decimals; '1.5' (one short group) is a decimal; otherwise ambiguous."""
    groups, seps = re.split(SEP, token), re.findall(SEP, token)
    try:
        if not seps:
            return Decimal(token)
        if seps[-1] == "," and seps.count(",") == 1:
            return Decimal("".join(groups[:-1]) + "." + groups[-1])
        if all(len(g) == 3 for g in groups[1:]):
            return Decimal("".join(groups))
        if seps == ["."]:
            return Decimal(token)
    except InvalidOperation:
        return None
    return None


def _text(value: Decimal) -> str:
    return format(value.normalize(), "f")


def prepare(text: str) -> str:
    """Lower-case NFC text with list markers and legal references removed and spelled numbers turned into digits."""
    text = unicodedata.normalize("NFC", text or "")
    text = LIST_MARKERS.sub(" ", text)
    text = DOC_NUMBER.sub(" ", REFERENCE_RUN.sub(" ", text.lower()))
    return SPELLED.sub(_spelled, text)


def quantities(text: str) -> list[set[str]]:
    """One set of equivalent readings per number found: {'12', '1'} for '12 tháng', {'15000000'} for '15 triệu'."""
    found = []
    for match in QUANTITY.finditer(prepare(text)):
        value = _decimal(match.group(1))
        if value is None:
            continue
        if match.group(2):
            value *= SCALE[match.group(2)]
        readings = {_text(value)}
        unit = match.group(3)
        if unit == "năm" and value < 1000:  # 1000+ before 'năm' is a calendar year, not a duration
            readings.add(_text(value * 12))
        elif unit == "tháng" and value and value % 12 == 0:
            readings.add(_text(value / 12))
        found.append(readings)
    return found


def references(text: str, expand: bool = False) -> set[tuple[str, str]]:
    """{("điều", "173"), ...} for every Điều/Khoản/... number, lists and ranges included. expand=True fills a range
    ("từ Điều 5 đến Điều 8" -> 5, 6, 7, 8): use it on the cited sources, not on the answer being checked."""
    found = set()
    for match in REFERENCE_RUN.finditer(unicodedata.normalize("NFC", text or "").lower()):
        kind, run = match.group(1), match.group(2)
        numbers = re.findall(r"\d+[a-zđ]?", run)
        joins = re.findall(r"\d+[a-zđ]?\s*(?:" + kind + r"\s+)?(,|;|và|hoặc|đến|tới|-|–)", run)
        found |= {(kind, n) for n in numbers}
        for (a, b), join in zip(zip(numbers, numbers[1:]), joins):
            if expand and join in ("đến", "tới", "-", "–") and a.isdigit() and b.isdigit() and 0 < int(b) - int(a) <= RANGE_MAX:
                found |= {(kind, str(n)) for n in range(int(a), int(b))}
    return found


def all_numbers(text: str) -> set[str]:
    """Every reading of every number in the corpus, plus bare digits (document numbers, list markers), but never the
    digits of an Điều/Khoản reference: "Điều 30" must not back "30 ngày" (Part C fix b). A cited "các điều 123, 134"
    backs an answer listing those articles through references() instead."""
    if not text:
        return set()
    bare = REFERENCE_RUN.sub(" ", unicodedata.normalize("NFC", text).lower())
    return set().union(*quantities(text)) | {_text(Decimal(d)) for d in re.findall(r"\d+", bare)}
