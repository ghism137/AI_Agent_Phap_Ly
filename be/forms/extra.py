"""Added forms (2026-10-24): rows for `legal_forms` and catalog items, rebuilt from DATA/legal_forms/extra/sources.json
and the downloaded files, so the index and the catalog are reproducible and every text is traceable to its file.

official  = a form issued with a legal document (Mẫu 23-DS, Nghị quyết 01/2017/NQ-HĐTP)
reference = a third-party template (LuatVietnam) for needs the law gives no form for (đơn xin nghỉ việc, …); always shown
            with REFERENCE_WARNING. Nothing here is written by the system.
"""

from __future__ import annotations

import hashlib
import json
import uuid
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
EXTRA = ROOT / "DATA" / "legal_forms" / "extra"
WORD = ROOT / "DATA" / "word"
DOC_LABEL = {"nghi_quyet": "Nghị quyết", "nghi_dinh": "Nghị định", "thong_tu": "Thông tư"}
REFERENCE_WARNING = ("Mẫu tham khảo của bên thứ ba ({publisher}), không phải mẫu do cơ quan nhà nước ban hành; pháp luật "
                     "không bắt buộc dùng mẫu này.")


def sources() -> list[dict[str, Any]]:
    path = EXTRA / "sources.json"
    return json.loads(path.read_text(encoding="utf-8"))["sources"] if path.is_file() else []


def doc_label(src: dict) -> str:
    if src["source_kind"] == "reference":
        return f"Mẫu tham khảo (nguồn: {src['publisher']})"
    return f"{DOC_LABEL.get(src['doc_type'], 'Văn bản')} {src['doc_number']}"


def _sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def text_of(src: dict) -> str:
    """The form text: the Word file shown to users, or the text extracted from the official PDF."""
    if src.get("docx"):
        from forms.docx_reader import read_docx
        return read_docx((WORD / src["docx"]).read_bytes())["plain_text"]
    return (EXTRA / "original" / src["text"]).read_text(encoding="utf-8")


def rows() -> list[dict[str, Any]]:
    """Rows in the v1 form_chunks shape (one chunk per form), with form number and title given by the registry."""
    out = []
    retrieved = json.loads((EXTRA / "sources.json").read_text(encoding="utf-8"))["retrieved_at"] if sources() else ""
    for src in sources():
        content = text_of(src)
        original = _sha((EXTRA / "original" / src["original"]).read_bytes())
        out.append({"chunk_id": str(uuid.uuid5(uuid.NAMESPACE_URL, "legal-form-extra:" + src["id"])),
                    "content": content, "content_hash": _sha(content.encode("utf-8")),
                    "doc_number": src["doc_number"], "doc_type": src["doc_type"], "provision_id": f"extra:{src['id']}",
                    "is_fragment": False, "form_no": src["form_no"], "title": src["title"],
                    "source_kind": src["source_kind"],
                    "source_refs": [{"source_id": "src:" + original, "source_url": src["file_url"],
                                     "page_url": src["page_url"], "locator": src["original"], "retrieved_at": retrieved,
                                     "publisher": src["publisher"]}]})
    return out


def catalog_items() -> tuple[list[dict], list[dict]]:
    """(items, errors) for the Phase 8 catalog: forms with a Word file can be read with their layout and downloaded."""
    from forms.docx_reader import read_docx
    items, errors = [], []
    for src in sources():
        if not src.get("docx"):
            continue
        try:
            data = (WORD / src["docx"]).read_bytes()
            raw = read_docx(data)
            key = f"{src['doc_number']}#{src['form_no']}"
            original = _sha((EXTRA / "original" / src["original"]).read_bytes())
            warnings = list(raw["warnings"])
            if src["source_kind"] == "reference":
                warnings.insert(0, REFERENCE_WARNING.format(publisher=src["publisher"]))
            items.append({"id": uuid.uuid5(uuid.NAMESPACE_URL, "legal-form:" + src["docx"]).hex, "key": key,
                          "title": src["title"], "aliases": src["aliases"],
                          "kind": "hợp đồng" if src["title"].startswith("HỢP ĐỒNG") else "biểu mẫu",
                          "form_no": src["form_no"], "doc_number": src["doc_number"], "doc": doc_label(src),
                          "path": src["docx"], "sha256": _sha(data), "source_ids": ["src:" + original],
                          "form_keys": [key], "mapping": "extra_sources_json", "fidelity": raw["fidelity"],
                          "warnings": warnings, "source_kind": src["source_kind"], "source_url": src["file_url"]})
        except (OSError, KeyError, ValueError) as exc:
            errors.append({"path": str(src.get("docx")), "error": str(exc)})
    return items, errors
