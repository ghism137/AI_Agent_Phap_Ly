"""Parse one blank form chunk into what an answer shows. Code only: every string returned is copied from the form.

- form number from the first line ("Mẫu số 09/PLIII"), title (upper-case line or text after "Mẫu số 01."),
- sections to fill (lines starting "Phần I", "II.", "1."),
- notes: after a "Ghi chú:" line, otherwise the "(n) …" lines after the signature block,
- strict pairing (FORM-MAP, approved 2026-10-21): a mark "(n)" is paired with note "(n)" only when the mark occurs
  exactly once in the body and exactly one note starts with it; every other note is a general note, every other mark
  is a box without guidance.
"""

from __future__ import annotations

import re
from collections import Counter
from typing import Any

FORM_NO = re.compile(r"^Mẫu\s+số\s*:?\s*([0-9]{1,3}[a-zđ]?(?:\s*/\s*[A-Za-z0-9Đđ\-]+)?)\s*[.:]?\s*(.*)$", re.I)
HEADER = re.compile(r"^(CỘNG HÒA|ĐỘC LẬP|TÊN |SỐ|KÍNH GỬI|ỦY BAN|SỞ |BỘ |CƠ QUAN|_|-{3})", re.I)
SIGN = re.compile(r"(?i)\(ký|chữ ký|ký tên|ký, ghi rõ|ký và ghi rõ|nơi nhận")
NOTES_HEAD = re.compile(r"(?i)^(ghi chú|chú thích|hướng dẫn)\b\s*:?\s*(.*)$")
NOTE_LINE = re.compile(r"^\((\d{1,2}|\*{1,3})\)\s*(.+)$")
MARK = re.compile(r"\((\d{1,2}|\*{1,3})\)")
SECTION = re.compile(r"^(Phần\s+[IVX]+\b|[IVX]+\.\s+\S|\d{1,2}\.\s+\S)")


def form_number(lines: list[str]) -> str | None:
    """From the first line, or from a table cell in the first 5 lines: a flattened header table can push the number
    right of other cells ("Xã/phường /thị trấn: | Mẫu số 03", Thông tư 11/2022)."""
    for i, line in enumerate(lines[:5]):
        for cell in (line.split("|") if i else [line]):
            match = FORM_NO.match(cell.strip())
            if match:
                return re.sub(r"\s+", "", match.group(1))
    return None


def _upper_ratio(line: str) -> float:
    letters = [c for c in line if c.isalpha()]
    return sum(c.isupper() for c in letters) / len(letters) if letters else 0.0


def _title(lines: list[str]) -> str:
    match = FORM_NO.match(lines[0]) if lines else None
    if match and match.group(2).strip():
        return match.group(2).strip()
    is_title = lambda l: "|" not in l and _upper_ratio(l) > 0.85 and not HEADER.match(l) and not SECTION.match(l)
    start = next((i for i, l in enumerate(lines[1:25], 1) if len(l) >= 12 and is_title(l)), None)
    if start is None:  # an official letter names itself in its subject line: "V/v: Đề nghị hỗ trợ kinh phí … | CỘNG HÒA …"
        subject = next((l for l in lines[1:25] if l.lower().startswith("v/v")), "")
        return subject.split("|")[0].split(":", 1)[-1].strip()
    title = [lines[start]]  # a title wrapped onto up to 2 more upper-case lines ("… VAY VỐN" / "HỖ TRỢ TẠO VIỆC LÀM …")
    for line in lines[start + 1:start + 3]:
        if not (is_title(line) and len(line) <= 120 and not SECTION.match(line)):
            break
        title.append(line)
    return " ".join(title)


def _ends_block(line: str) -> bool:
    """A line that is form again, not note: a table row, a rule, a signature or an upper-case heading."""
    return "|" in line or line.startswith("__") or bool(SIGN.search(line)) or (len(line) >= 12 and _upper_ratio(line) > 0.85)


def _notes(lines: list[str]) -> tuple[list[str], list[tuple[str | None, str]]]:
    """(body, [(mark or None, text)]). Notes are (a) the lines right under each "Ghi chú" heading up to the first line
    that is form again (a heading may sit mid-form, under a table) and (b) "(n) …" lines after the last signature
    line ("- Như trên; - Lưu: VT" there is not guidance). A numbered note may wrap onto plain lines."""
    sign = max((i for i, l in enumerate(lines) if SIGN.search(l)), default=len(lines))
    taken, notes, current = set(), [], None
    for i, line in enumerate(lines):
        head = NOTES_HEAD.match(line)
        if head:
            taken.add(i)
            current = "block"
            if head.group(2).strip():
                notes.append((None, head.group(2).strip()))
            continue
        numbered = NOTE_LINE.match(line)
        grouped = bool(numbered) and bool(MARK.match(re.sub(r"^[\s,;]*(và\s+)?", "", numbered.group(2))))
        in_block = current == "block" or (current == "numbered" and not _ends_block(line))
        if grouped and (in_block or i > sign):
            notes.append((None, line))  # "(1), (2) Ghi rõ …": one note for several marks is general, not a pair
            current = "numbered" if current != "block" else "block"
        elif numbered and (in_block or i > sign):
            notes.append((numbered.group(1), numbered.group(2).strip()))
            current = "numbered" if current != "block" else "block"
        elif current == "block" and not _ends_block(line):
            if notes and notes[-1][0] is not None and not line.startswith(("-", "+", "•")) and not MARK.match(line):
                notes[-1] = (notes[-1][0], f"{notes[-1][1]} {line}")
            else:
                notes.append((None, line))
        elif current == "numbered" and i > sign and not _ends_block(line) and not MARK.match(line):
            notes[-1] = (notes[-1][0], f"{notes[-1][1]} {line}")
        else:
            current = None
            continue
        taken.add(i)
    return [l for i, l in enumerate(lines) if i not in taken], notes


def parse(row: dict[str, Any]) -> dict[str, Any]:
    lines = [l.strip() for l in str(row.get("content") or "").replace("\r", "").split("\n") if l.strip()]
    body, notes = _notes(lines)
    # a row of column numbers "(1) | (2) | (3)" numbers table columns, it is not a box to fill
    body_marks = Counter(m for l in body[1:] if re.sub(r"[\s|]", "", MARK.sub("", l)) for m in MARK.findall(l))
    note_marks = Counter(mark for mark, _ in notes if mark is not None)
    mentioned = {m for mark, text in notes for m in [mark, *MARK.findall(text)] if m}  # "- (3), (4), (10) Ghi rõ …"
    paired = {m for m in body_marks if body_marks[m] == 1 and note_marks.get(m) == 1}
    mark_line = {m: next(l for l in body[1:] if f"({m})" in l) for m in body_marks}
    guided = [{"mark": m, "line": mark_line[m], "note": next(t for k, t in notes if k == m)}
              for m in sorted(paired, key=_mark_order)]
    # no note at all for the mark -> "no guidance"; a note exists but mark or note repeats -> ambiguous, the note is shown
    # among the general notes and the box is not called unguided
    unguided = [{"mark": m, "line": mark_line[m]} for m in sorted(body_marks, key=_mark_order) if m not in mentioned]
    ambiguous = [m for m in sorted(body_marks, key=_mark_order) if m in mentioned and m not in paired]
    general = [t if k is None else f"({k}) {t}" for k, t in notes if k not in paired]
    return {"form_no": form_number(lines), "title": _title(lines),
            "sections": [l for l in body[1:] if SECTION.match(l)], "guided": guided, "unguided": unguided,
            "ambiguous": ambiguous, "general_notes": general, "fragment": bool(row.get("is_fragment"))}


def _mark_order(mark: str) -> tuple[int, str]:
    return (int(mark), "") if mark.isdigit() else (1000, mark)
