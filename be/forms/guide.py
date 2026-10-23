"""Form guide (option A, approved 24/10): what a blank form asks for, written by code from the form text only.

Many forms have no numbered boxes "(1)", "(2)" — they are lines like "Tên tôi là: ......" or "Sinh ngày … / … / …".
fields() reads those labels; recipient() reads "Kính gửi: …"; guide() turns them into the answer. Every label is copied
from the form, so validate_form passes; nothing is inferred from law or memory.
"""

from __future__ import annotations

import re

from forms import catalog

BLANK = r"(?:\.{3,}|…|_{3,})"
BLANK_RUN = re.compile(r"(?:\.{3,}|…+|_{3,})[\s.…_/]*")  # a blank to fill, with the dots/slashes that follow it
# Not a box: the date line, the signature, the "Số: …/…" reference, the recipient line.
SKIP = re.compile(r"(?i)^(số|ngày|tháng|năm|nơi nhận|kính gửi|tại|vnđ|đồng|người)$|^lưu\b|^đề nghị$|^căn cứ|nđ-cp|tt-|qđ-|ký|chữ ký|^kính gửi|^\(|^ngày\b.*tháng")
RECIPIENT = re.compile(r"(?im)^\s*kính gửi\s*:?\s*(.+)$")
MAX_FIELDS = 30


def _upper_ratio(text: str) -> float:
    letters = [c for c in text if c.isalpha()]
    return sum(c.isupper() for c in letters) / len(letters) if letters else 1.0


def _clean(label: str) -> str:
    label = re.split(r"[.;]\s+", label)[-1]  # "… tháng. Đã hưởng trợ cấp" -> "Đã hưởng trợ cấp"
    label = re.sub(r"^[\s\-–•+*]+|^\d{1,2}[.)]\s*|^[a-zđ]\)\s*", "", label).strip()
    return re.sub(r"\s+", " ", label).rstrip(" ,;:")


def fields(text: str) -> list[str]:
    """Labels of the blanks to fill, in form order, without repeats: the text right before each blank on a line
    ("Tên tôi là: ......", "Sinh ngày … / … / …", "- Tên chủ tài khoản: ......Số tài khoản: ......")."""
    out: list[str] = []
    for line in (text or "").splitlines():
        for cell in re.split(r"[|\t]", line):
            parts = BLANK_RUN.split(cell)
            for part in parts[:-1]:  # every part but the last is followed by a blank
                label = _clean(part)
                # a label opens with a capital letter; ", ngày", ") của", "tại địa chỉ" are pieces of a sentence
                if (2 <= len(label) <= 90 and label[0].isalpha() and label[0].isupper() and _upper_ratio(label) < 0.85
                        and not SKIP.search(label) and label not in out):
                    out.append(label)
    return out[:MAX_FIELDS]


def _section_label(line: str) -> str:
    """"3. Điện thoại cố định: ......Điện thoại di động:\t(4)" -> "Điện thoại cố định … Điện thoại di động"; long
    sentences are cut at a word boundary (the cut text is still a substring of the form)."""
    label = re.sub(r"\((\d{1,2}|\*{1,3})\)", "", line)
    label = BLANK_RUN.sub(" … ", re.sub(r"[\t ]+", " ", label))
    label = re.sub(r"^\d{1,2}\.\s*", "", label).strip(" …:")
    return label if len(label) <= 120 else label[:120].rsplit(" ", 1)[0] + " …"


def recipient(text: str) -> str | None:
    m = RECIPIENT.search(text or "")
    if not m:
        return None
    to = re.split(r"[|\t]", m.group(1))[0]
    to = re.sub(BLANK + r".*$", "", to).strip(" .;:")
    return to or None


def related(item: dict, index) -> list[dict]:
    """Other forms of the same document whose title shares most distinctive words (Mẫu 10 ↔ Mẫu 11)."""
    from forms.documents import GENERIC_TITLE_WORDS
    if index is None:
        return []
    core = lambda t: {w for w in catalog.normalize(t or "").split() if w not in GENERIC_TITLE_WORDS}
    mine, out = core(item.get("title")), []
    for form in index.forms.values():
        if form["key"] == item.get("key") or form["doc_number"] != (item.get("key") or "#").split("#")[0]:
            continue
        theirs = core(form["title"])
        if len(mine) >= 3 and len(mine & theirs) >= max(3, int(0.7 * len(mine))):
            out.append(form)
    return out[:2]


def guide(item: dict, index=None, missing_topic: str | None = None) -> tuple[str, list[dict]]:
    """(answer, related forms) for one opened form: title, recipient, what to prepare, guidance in the form, related
    forms. The related forms' texts must join the validator's sources (their numbers and titles are quoted)."""
    from forms.parse import parse
    text = item.get("plain_text") or ""
    reference = item.get("source_kind") == "reference"
    # a template's own "TK-01" is our label, not a number of the form: not printed (and not checked as a number)
    lines = [f"{item['title']} — {item['doc']}" + (f" (Mẫu số {item['form_no']})" if item.get("form_no") and not reference
                                                    else "")]
    if reference:
        from forms.extra import REFERENCE_WARNING
        lines.append("Lưu ý: " + REFERENCE_WARNING.format(publisher=item["doc_number"]))
    if item.get("fragment"):  # FORM-MAP condition 3: the fragment warning comes first, never "toàn bộ"
        from forms.answer import FRAGMENT
        lines.insert(0, FRAGMENT)
    to = recipient(text)
    if to:
        lines.append(f"Gửi tới: {to}")
    labels = fields(text)
    sections = parse({"content": text})["sections"]
    if len(sections) > len(labels):  # numbered items ("1. Tên cơ sở(2):") say more than the few dotted blanks
        labels = [_section_label(s) for s in sections]
    if labels:
        lines.append("Thông tin cần chuẩn bị trước khi điền (theo các ô của mẫu):")
        lines += [f"- {label}" for label in labels]
    notes = [f"({g['mark']}) {g['note']}" for g in item.get("guided") or []] + list(item.get("general_notes") or [])
    lines.append("Hướng dẫn có trong mẫu:" if notes else "Mẫu không kèm hướng dẫn điền.")
    lines += [f"- {n}" for n in notes]
    if missing_topic:
        lines.append(missing_topic)
    others = related(item, index)
    for form in others:
        lines.append(f"Mẫu liên quan: {form['title']}." if reference else
                     f"Mẫu liên quan cùng văn bản: Mẫu số {form['form_no']} — {form['title']}.")
    return "\n".join(lines), others
