"""Build a separate raw-form catalog. Reads raw/v1; never writes a vector collection."""
from __future__ import annotations

import hashlib
import json
import re
import uuid
from collections import defaultdict
from pathlib import Path

from forms.catalog import CATALOG, RAW_ROOT, ROOT
from forms.docx_reader import read_docx
from forms.index import indexable, load_rows, to_points
from forms.parse import parse


def title_for(text: str) -> str:
    lines = [s.strip() for s in text.replace("\t", "\n").splitlines() if s.strip()]
    prefixes = ("HỢP ĐỒNG", "GIẤY CHỨNG NHẬN", "GIẤY XÁC NHẬN", "GIẤY PHÉP", "ĐƠN ĐỀ NGHỊ", "PHIẾU ",
                "VĂN BẢN", "BÁO CÁO", "QUYẾT ĐỊNH", "THÔNG BÁO", "LÝ LỊCH", "SỔ THEO DÕI", "DANH MỤC", "CAM KẾT")
    for i, line in enumerate(lines[:28]):
        if line.startswith(prefixes):
            result = [line]
            for following in lines[i + 1:i + 3]:
                if following.startswith(("Về việc", "TÌNH HÌNH", "HOẠT ĐỘNG", "Tổng hợp", "....")):
                    if not following.startswith("...."):
                        result.append(following)
                elif following.isupper() and len(following) > 10 and not following.startswith(("CỘNG", "ĐỘC", "TÊN", "KÍNH")):
                    result.append(following)
                else:
                    break
            return " ".join(result)
    return parse({"content": text})["title"]


def build() -> dict:
    registry = json.loads((ROOT / "DATA/legal_forms/v1/source_registry.json").read_text(encoding="utf-8"))
    hashes: dict[str, list] = defaultdict(list)
    for source in registry:
        hashes[source["sha256"]].append(source)
    points = to_points(indexable(load_rows()))
    items, errors = [], []
    for path in sorted(RAW_ROOT.rglob("*.docx")):
        if not path.name.lower().startswith("mau so"):
            continue
        try:
            data = path.read_bytes()
            digest = hashlib.sha256(data).hexdigest()
            sources = hashes.get(digest, [])
            if not sources:
                raise ValueError("Không khớp SHA256 với source registry v1.")
            ids = {s["source_id"] for s in sources}
            matched = [p for p in points if ids & {r["source_id"] for r in p["source_refs"]}]
            docs = {p["doc_number"] for p in matched}
            if len(docs) != 1:
                raise ValueError("Không xác định duy nhất văn bản nguồn từ provenance.")
            doc = next(iter(docs))
            raw = read_docx(data)
            parsed = parse({"content": raw["plain_text"]})
            title = title_for(raw["plain_text"])
            if not title or not parsed["form_no"]:
                raise ValueError("Thiếu tiêu đề hoặc số mẫu trong raw DOCX.")
            relative = path.relative_to(RAW_ROOT).as_posix()
            kind = "hợp đồng" if title.startswith("HỢP ĐỒNG") else "biểu mẫu"
            aliases = []
            if title.startswith("HỢP ĐỒNG LAO ĐỘNG GIÚP VIỆC"):
                aliases = ["hợp đồng giúp việc", "hợp đồng người giúp việc", "hợp đồng thuê người giúp việc"]
            if title.startswith("PHIẾU ĐĂNG KÝ DỰ TUYỂN"):
                aliases = ["phiếu đăng ký dự tuyển", "phiếu dự tuyển lao động"]
            label = "Thông tư" if "/TT-" in doc else "Nghị định"
            items.append({"id": uuid.uuid5(uuid.NAMESPACE_URL, "legal-form:" + relative).hex,
                          "key": doc + "#" + parsed["form_no"], "title": title, "aliases": aliases,
                          "kind": kind, "form_no": parsed["form_no"], "doc_number": doc, "doc": label + " " + doc,
                          "path": relative, "sha256": digest, "source_ids": sorted(ids),
                          "form_keys": sorted({p["form_key"] for p in matched}),
                          "mapping": "source_sha256_match", "fidelity": raw["fidelity"], "warnings": raw["warnings"]})
        except (ValueError, OSError, KeyError) as exc:
            errors.append({"path": path.relative_to(RAW_ROOT).as_posix(), "error": str(exc)})
    from forms.extra import catalog_items  # forms added 2026-10-24, matched by DATA/legal_forms/extra/sources.json
    extra, extra_errors = catalog_items()
    return {"version": 1, "items": items + extra, "errors": errors + extra_errors}


def main() -> None:
    result = build()
    if result["errors"]:
        raise ValueError(json.dumps(result["errors"], ensure_ascii=False))
    CATALOG.parent.mkdir(parents=True, exist_ok=True)
    # One record per line: generated data stays inspectable and below the repository's 300-line limit.
    lines = [json.dumps(item, ensure_ascii=False) for item in result["items"]]
    CATALOG.write_text('{"version":1,"items":[\n' + ',\n'.join(lines) + '\n],"errors":[]}\n', encoding="utf-8")
    print(f"Catalog: {len(lines)} raw DOCX, all matched by source SHA256; no source/index writes.")


if __name__ == "__main__":
    main()
