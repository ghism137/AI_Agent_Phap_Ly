"""Answers about blank forms, built by code from the form text (FORM-MAP, approved 2026-10-21). No LLM writes or
rephrases anything: every string taken from a form is put in straight double quotes so the validator can check it verbatim; examples
written by code use curly quotes “…”."""

from __future__ import annotations

from typing import Any

from forms import detect

DISCLAIMER = "Mẫu chỉ để tham khảo; hiệu lực của mẫu chưa được kiểm tra pháp lý; hãy tải mẫu gốc từ nguồn chính thức."
PRIVACY = "Đừng nhập thông tin cá nhân (họ tên, CCCD, địa chỉ, số điện thoại) vào ô chat."
NO_GUIDANCE = "mẫu không có hướng dẫn cho ô này"
FRAGMENT = ("⚠ Mẫu này trong dữ liệu bị cắt mảnh: dưới đây chỉ là phần có trong dữ liệu, không phải toàn bộ mẫu. "
            "Hãy xem bản gốc tại nguồn chính thức.")
DOC_TYPES = {"nghi_dinh": "Nghị định", "thong_tu": "Thông tư", "quyet_dinh": "Quyết định", "nghi_quyet": "Nghị quyết"}


def doc_name(form: dict[str, Any]) -> str:
    if form.get("doc_type") == "tham_khao":  # a third-party template: name the publisher, never a legal document
        return f"Mẫu tham khảo (nguồn: {form['doc_number']})"
    return f"{DOC_TYPES.get(form.get('doc_type'), 'Văn bản')} {form['doc_number']}"


def form_name(form: dict[str, Any]) -> str:
    title = f' — "{form["title"]}"' if form["title"] else ""
    source = f" (nguồn: {form['key'].split('@')[1]})" if "@" in form["key"] else ""
    return f"Mẫu số {form['form_no']}{title}, kèm theo {doc_name(form)}{source}"


def _sources(form: dict[str, Any]) -> list[str]:
    refs = [r for group in form["sources"] for r in group[:1]]
    return [r.get("source_url") or f"{r.get('source_id', '')[:20]}… ({r.get('locator')})" for r in refs]


def form_answer(form: dict[str, Any]) -> str:
    p = form["parsed"]
    lines = [FRAGMENT] if form["fragment"] else []  # condition 3: the warning comes first, never "đây là toàn bộ"
    lines += [form_name(form), "", "1. Các mục cần điền" + (" (phần có trong dữ liệu):" if form["fragment"] else ":")]
    lines += [f'- "{s}"' for s in p["sections"]] or ["- Mẫu không có mục đánh số; xem toàn văn mẫu gốc."]
    lines += ["", "2. Ô có hướng dẫn chính thức (nguyên văn từ mẫu):"]
    lines += [f'- ({g["mark"]}) "{g["line"]}": "{g["note"]}"' for g in p["guided"]] or ["- Không có ô nào có ghi chú riêng."]
    lines += ["", "3. Ô mẫu không có hướng dẫn:"]
    if p["unguided"]:
        lines += [f'- ({u["mark"]}) "{u["line"]}": {NO_GUIDANCE}' for u in p["unguided"]]
    elif not p["guided"] and not p["ambiguous"]:
        lines.append(f"- Mẫu không đánh số ô nào: {NO_GUIDANCE}.")
    else:
        lines.append("- Không có.")
    if p["general_notes"]:
        lines += ["", "Ghi chú chung của mẫu (nguyên văn):", *[f'- "{n}"' for n in p["general_notes"]]]
    lines += ["", "Nguồn dữ liệu: " + "; ".join(_sources(form)), DISCLAIMER]
    return "\n".join(lines)


def list_answer(intro: str, forms: list[dict[str, Any]], outro: str) -> str:
    """One line per form; forms whose text is identical (same hashes) share one line (condition 4)."""
    merged: dict[tuple, list[dict[str, Any]]] = {}
    for form in forms:
        merged.setdefault(form["hashes"], []).append(form)
    lines = [intro]
    for same in merged.values():
        also = f" (cùng nội dung trong: {', '.join(doc_name(f) for f in same[1:])})" if len(same) > 1 else ""
        lines.append(f"- {form_name(same[0])}{also}")
    return "\n".join([*lines, outro, DISCLAIMER])


def view(form: dict[str, Any]) -> dict[str, Any]:
    p = form["parsed"]
    return {"key": form["key"], "form_no": form["form_no"], "title": form["title"], "doc": doc_name(form),
            "fragment": form["fragment"], "sections": p["sections"], "guided": p["guided"], "unguided": p["unguided"],
            "general_notes": p["general_notes"], "sources": _sources(form)}


def answer_for(question: str, index: Any) -> dict[str, Any]:
    """{kind, answer, form (view for the UI), contents (texts the quotes must come from)}; kind "not_found" means: go
    back to the law path and say no form was found (condition 6)."""
    from forms.documents import answer_document
    document = answer_document(question, index)
    if document is not None:
        return document
    if detect.wants_filling(question):
        # Phase 8: refuse the drafting, but still show the forms that match so the user can read and fill them alone.
        found = answer_document(question, index, drafting=True)
        items = (found or {}).get("form", {}).get("items", [])
        if items:
            names = "; ".join(f"“{i['title']}” ({i['doc']})" for i in items)
            text = (f"Hệ thống không soạn hay điền văn bản thay bạn; bạn có thể tự điền theo mẫu dưới đây.\n\n{found['answer']}"
                    if found["kind"] == "document" else  # one clear form: its guide (what to prepare, recipient)
                    f"Hệ thống không soạn hay điền văn bản thay bạn. Dữ liệu có mẫu phù hợp: {names}. Chọn “Xem nội "
                    "dung” để đọc toàn văn mẫu và hướng dẫn có trong mẫu, rồi tự điền.")
            return {"kind": "refused", "phase8": True, "answer": f"{text} {PRIVACY}",
                    "form": {"kind": "refused", "phase8": True, "items": items}, "contents": found["contents"]}
        return {"kind": "refused", "answer": "Hệ thống không điền hay soạn văn bản thay bạn. Bạn có thể hỏi “Mẫu số … "
                "<văn bản> gồm những mục nào?” để xem các mục cần điền và hướng dẫn chính thức của mẫu. " + PRIVACY,
                "form": {"kind": "refused"}, "contents": []}
    if detect.asks_annex(question):
        return {"kind": "annex", "answer": "Hiện chưa hỗ trợ tra cứu phụ lục; chỉ hỗ trợ các biểu mẫu (“Mẫu số …”). Hãy "
                "hỏi theo số mẫu, ví dụ “Mẫu số … <văn bản> gồm những mục nào?”.",
                "form": {"kind": "annex"}, "contents": []}
    number, prefixes = detect.form_number(question), detect.doc_prefixes(question)
    if number:
        found = index.by_number(number, prefixes)
        docs = {f["doc_number"] for f in found}
        if not found:
            where = f" của văn bản {', '.join(p.rstrip('/') for p in prefixes)}" if prefixes else ""
            return {"kind": "not_found", "answer": f"Không tìm thấy Mẫu số {number}{where} trong dữ liệu biểu mẫu.",
                    "contents": []}
        if len(docs) > 1:
            text = list_answer(f"Mẫu số {number} có trong {len(docs)} văn bản của dữ liệu biểu mẫu:", found,
                               "Bạn muốn xem mẫu của văn bản nào? Hãy hỏi kèm số hiệu văn bản.")
            return {"kind": "ambiguous", "answer": text, "form": {"kind": "ambiguous", "items": [view(f) for f in found]},
                    "contents": [f["content"] for f in found]}
        if len(found) > 1:  # B2: one form from several sources, listed separately, each with its fragment warning
            text = "\n\n".join(form_answer(f) for f in found)
        else:
            text = form_answer(found[0])
        return {"kind": "form", "answer": text, "form": {"kind": "form", "items": [view(f) for f in found]},
                "contents": [f["content"] for f in found]}
    hits = [f for f, _ in index.search(question)]
    if not hits:
        return {"kind": "not_found", "answer": "Không tìm thấy biểu mẫu phù hợp trong dữ liệu biểu mẫu.", "contents": []}
    text = list_answer("Các mẫu gần nhất với câu hỏi trong dữ liệu biểu mẫu (tìm theo nội dung; hãy kiểm tra đúng nhu cầu):",
                       hits, "Hỏi “Mẫu số … <văn bản> gồm những mục nào?” để xem các mục cần điền.")
    return {"kind": "candidates", "answer": text, "form": {"kind": "candidates", "items": [view(f) for f in hits]},
            "contents": [f["content"] for f in hits]}
