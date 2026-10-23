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
            "warnings": item.get("warnings", raw["warnings"]),  # added forms: the third-party warning comes first
            "source_label": path.name, "sources": [item.get("source_url") or path.name], "notice": NOTICE,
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
            "doc_number": form["doc_number"], "source_kind": form.get("source_kind", "official"),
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


def _title_hits(question: str, index) -> list[tuple[float, int, dict]]:
    """(coverage, distinctive words, form) for indexed forms whose title words are (almost) all in the question:
    "làm đơn hưởng trợ cấp thất nghiệp" finds "ĐỀ NGHỊ HƯỞNG TRỢ CẤP THẤT NGHIỆP" when the dense search ranks it too
    low. Best coverage first, then the more specific title."""
    from forms.extra import sources
    words, q = set(catalog.normalize(question).split()), f" {catalog.normalize(question)} "
    aliases = {f"{s['doc_number']}#{s['form_no']}": s["aliases"] for s in sources()}  # added forms' other names
    scored = []
    for form in (index.forms.values() if index is not None else []):
        # Only the words that tell forms apart: "ĐỀ NGHỊ HỖ TRỢ" keeps 2 words and never matches on its own.
        title = [w for w in catalog.normalize(form["title"] or "").split() if w not in GENERIC_TITLE_WORDS]
        cover = sum(w in words for w in title) / len(title) if len(title) >= 3 else 0
        # a registry alias said in full ("đơn khởi kiện", 3+ words) counts as the whole name
        named = [len(a.split()) for a in map(catalog.normalize, aliases.get(form["key"], [])) if len(a.split()) >= 3
                 and f" {a} " in q]
        if named:
            cover, title = 1.0, ["x"] * max(named)
        if cover >= 0.8:
            scored.append((cover, len(title), form))
    return sorted(scored, key=lambda s: (-s[0], -s[1], s[2]["key"]))


def _clear_winner(hits: list[tuple[float, int, dict]]) -> dict | None:
    """The one form whose whole title is in the question and is more specific than any other full match ("không
    hưởng trợ cấp thất nghiệp" contains both Mẫu 10 and Mẫu 11 titles: Mẫu 11 has one word more)."""
    full = [(n, f) for c, n, f in hits if c == 1.0]
    if full and (len(full) == 1 or full[0][0] > full[1][0]):
        return full[0][1]
    # "đơn xin trợ cấp thất nghiệp" misses "hưởng" (4/5 words) but no other title comes close
    if not full and hits and (len(hits) == 1 or hits[0][0] - hits[1][0] >= 0.2):
        return hits[0][2]
    return None


def _result(kind: str, items: list[dict], answer: str, extra: list[str] = ()) -> dict:
    return {"kind": kind, "answer": answer, "phase8": True,
            "form": {"kind": kind, "phase8": True, "items": items},
            "contents": [i["plain_text"] for i in items] + list(extra)}


def _finish(items: list[dict], auto: bool, question: str = "", index=None) -> dict:
    if len(items) == 1 and auto:
        from forms.guide import guide
        from query.scope import out_of_scope
        topic = out_of_scope(question)
        text, related = guide(items[0], index, topic.get("note") if topic else None)
        return _result("document", items, f"{text}\n\nNội dung mẫu được mở bên dưới. {NOTICE}",
                       [f["content"] for f in related])
    # name each form and its document in the text too (a number shared by several documents must list them)
    names = "\n".join(f"- {i['title']} — {i['doc']}" for i in items)
    from forms.answer import FRAGMENT
    warn = f"{FRAGMENT}\n\n" if any(i.get("fragment") for i in items) else ""  # condition 3: the warning comes first
    return _result("candidates", items, f"{warn}Có các mẫu sau phù hợp với yêu cầu:\n{names}\n"
                                        "Chọn “Xem nội dung” để mở đúng mẫu.")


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
            return _finish(items, len(items) == 1, question, index)
    else:
        hits = catalog.search(question)
        if prefixes:
            hits = [(r, score) for r, score in hits if any(r["doc_number"].startswith(p) for p in prefixes)]
        exact = [r for r, score in hits if score == 1.0]
        if exact:
            return _finish([raw_view(r) for r in exact], len(exact) == 1, question, index)
        title_hits = _title_hits(question, index)
        winner = _clear_winner(title_hits)
        if winner is not None:  # the whole title is in the question: open it, no 30-40 s rerank
            return _finish([_index_view(winner)], True, question, index)
        # A resignation/leave letter with no form of that name in the data must not turn into an unrelated template.
        # Only a request FOR such a letter; "tôi đang nghỉ việc, … đơn trợ cấp thất nghiệp" is not one.
        if not title_hits and re.search(r"(?i)(?:đơn|mẫu)(?:\s+xin)?\s+(?:nghỉ\s+việc|thôi\s+việc|nghỉ\s+phép)", question):
            return _result("not_found", [], "Chưa tìm thấy đúng mẫu đơn nghỉ việc/nghỉ phép này trong dữ liệu.")
        semantic = index.search(question) if index is not None else []
        items, seen = [], set()
        for form in [*(f for _, _, f in title_hits), *(f for f, _score in semantic)]:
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
