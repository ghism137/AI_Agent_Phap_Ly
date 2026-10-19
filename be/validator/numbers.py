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
REFERENCES = re.compile(r"\b(?:điều|khoản|điểm|chương|mục)\s+\d+[a-zđ]?\b" + NOT_AMOUNT + r"|\b\d+/\d{4}/[\wđ\-]+",
                        re.IGNORECASE)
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
    text = REFERENCES.sub(" ", text.lower())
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


def all_numbers(text: str) -> set[str]:
    """Every reading of every number in the corpus, digits inside legal references included: a cited "các điều 123,
    134" must back an answer listing "các điều: 123, 134" (seen on V10)."""
    if not text:
        return set()
    return set().union(*quantities(text)) | {_text(Decimal(d)) for d in re.findall(r"\d+", text)}
