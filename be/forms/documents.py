"""Phase 8 source views and selection. No generation, arithmetic or vector writes."""
from __future__ import annotations

import re
import uuid

from forms import catalog, detect
from forms.docx_reader import read_docx
from forms.parse import parse

GENERIC_TITLE_WORDS = set("de nghi don mau so giay bao cao to khai phieu van ban thong v ve viec cua va cho".split())
NOTICE = "Mẫu tham khảo từ nguồn dữ liệu; chưa xác minh hiệu lực và mức phù hợp với trường hợp của bạn."


def raw_view(item: dict) -> dict:
    path, data = catalog.source_bytes(item)
    raw = read_docx(data)
    guidance = parse({"content": raw["plain_text"]})
    return {**catalog.public(item), **raw, "origin": "docx", "fragment": False,
            "source_label": path.name, "sources": [path.name], "notice": NOTICE,
            "download_url": f"/api/forms/{item['id']}/download",
            "guided": guidance["guided"], "general_notes": guidance["general_notes"]}


def text_view(form: dict) -> dict:
    """The exact stored source text; never call a fragment or a PDF a complete DOCX."""
    from forms.answer import _sources, doc_name
    return {"id": "text-" + uuid.uuid5(uuid.NAMESPACE_URL, form["key"]).hex, "key": form["key"],
            "title": form["title"] or f"Mẫu số {form['form_no']}", "form_no": form["form_no"],
            "doc": doc_name(form), "origin": "indexed_text", "fragment": form["fragment"],
            "blocks": [{"type": "paragraph", "text": form["content"], "align": "left"}],
            "plain_text": form["content"], "sources": _sources(form), "download_url": None,
            "warnings": ["Chỉ có bản text đã trích; chưa có DOCX gốc được đối chiếu cho mẫu này."],
            "fidelity": "text_only", "notice": NOTICE,
            "guided": form["parsed"]["guided"], "general_notes": form["parsed"]["general_notes"]}


def detail(form_id: str, index=None) -> dict:
    if form_id.startswith("text-") and index is not None:
        for form in index.forms.values():
            if "text-" + uuid.uuid5(uuid.NAMESPACE_URL, form["key"]).hex == form_id:
                return text_view(form)
        raise KeyError("Không tìm thấy bản text của mẫu.")
    return raw_view(catalog.get_record(form_id))


def _index_view(form: dict) -> dict:
    linked = catalog.by_key(form["key"])
    # Require the source of this result to match the raw source, not just the legal form number.
    source_ids = {r["source_id"] for group in form["sources"] for r in group}
    linked = [r for r in linked if source_ids & set(r["source_ids"])]
    return raw_view(linked[0]) if len(linked) == 1 else text_view(form)


def _title_hits(question: str, index) -> list[dict]:
    """Indexed forms whose title words are (almost) all in the question: "làm đơn hưởng trợ cấp thất nghiệp" finds
    "ĐỀ NGHỊ HƯỞNG TRỢ CẤP THẤT NGHIỆP" when the dense search ranks it too low. Best coverage first."""
    words = set(catalog.normalize(question).split())
    scored = []
    for form in (index.forms.values() if index is not None else []):
        # Only the words that tell forms apart: "ĐỀ NGHỊ HỖ TRỢ" keeps 2 words and never matches on its own.
        title = [w for w in catalog.normalize(form["title"] or "").split() if w not in GENERIC_TITLE_WORDS]
        cover = sum(w in words for w in title) / len(title) if len(title) >= 3 else 0
        if cover >= 0.8:
            scored.append((cover, form["key"], form))
    return [form for _, _, form in sorted(scored, key=lambda s: (-s[0], s[1]))]


def _result(kind: str, items: list[dict], answer: str) -> dict:
    return {"kind": kind, "answer": answer, "phase8": True,
            "form": {"kind": kind, "phase8": True, "items": items},
            "contents": [i["plain_text"] for i in items]}


def _finish(items: list[dict], auto: bool) -> dict:
    if len(items) == 1 and auto:
        item = items[0]
        return _result("document", items, f"{item['title']} — {item['doc']}\n\nNội dung nguồn được mở bên dưới. {NOTICE}")
    return _result("candidates", items, "Có các mẫu sau phù hợp với yêu cầu. Chọn “Xem nội dung” để mở đúng mẫu.")


def answer_document(question: str, index=None, drafting: bool = False) -> dict | None:
    """drafting=True: the request to draft is refused by the caller; this only finds the forms to point to."""
    if not catalog.enabled() or (detect.wants_filling(question) and not drafting) or detect.asks_annex(question):
        return None
    # Specific questions about a note keep the established verbatim-guidance path.
    if index is not None and re.search(r"(?i)(ô\s+.+(?:ghi|điền)|hướng dẫn\s+(?:ghi|điền)|ghi\s+.+thế nào)", question):
        return None
    number, prefixes = detect.form_number(question), detect.doc_prefixes(question)
    if number:
        raw = [r for r in catalog.records() if r["form_no"].lower() == number.lower()
               and (not prefixes or any(r["doc_number"].startswith(p) for p in prefixes))]
        found = index.by_number(number, prefixes) if index is not None else []
        # Preserve distinct source variants rather than collapsing them by form number.
        items = [_index_view(f) for f in found]
        present = {i["id"] for i in items}
        items += [raw_view(r) for r in raw if r["id"] not in present and not any(
            f["key"] in r["form_keys"] for f in found)]
        if items:
            return _finish(items, len(items) == 1)
    else:
        hits = catalog.search(question)
        if prefixes:
            hits = [(r, score) for r, score in hits if any(r["doc_number"].startswith(p) for p in prefixes)]
        exact = [r for r, score in hits if score == 1.0]
        if exact:
            return _finish([raw_view(r) for r in exact], len(exact) == 1)
        # Missing specific document types must not turn into a vaguely similar unrelated template.
        # Only a request FOR a resignation/leave letter; "tôi đang nghỉ việc, … đơn trợ cấp thất nghiệp" is not one.
        if re.search(r"(?i)(?:đơn|mẫu)(?:\s+xin)?\s+(?:nghỉ\s+việc|thôi\s+việc|nghỉ\s+phép)", question):
            return _result("not_found", [], "Chưa tìm thấy đúng mẫu đơn nghỉ việc/nghỉ phép này trong dữ liệu.")
        semantic = index.search(question) if index is not None else []
        items, seen = [], set()
        for form in [*_title_hits(question, index), *(f for f, _score in semantic)]:
            if len(items) >= 3:
                break
            item = _index_view(form)
            if item["id"] not in seen:
                items.append(item)
                seen.add(item["id"])
        for record, _score in hits:
            if record["id"] not in seen and len(items) < 3:
                items.append(raw_view(record))
                seen.add(record["id"])
        if items:
            return _finish(items, False)
    return _result("not_found", [], "Chưa tìm thấy đúng mẫu trong dữ liệu. Bạn có thể bổ sung tên hoặc mục đích của văn bản.")
