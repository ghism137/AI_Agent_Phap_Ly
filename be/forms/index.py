"""Index the 212 blank forms into the separate collection `legal_forms` (FORM-MAP, approved 2026-10-21).

Usage (in be/): python -m forms.index --check            key check only, writes nothing
                python -m forms.index [--limit N]        check keys, then index (N forms for a trial run)
Safety: the key check runs before anything is written and STOPS on a real collision (condition 5); the law collection
`legal_chunks` is counted and checksummed before and after, and indexing stops with an error if it changed.
"""

from __future__ import annotations

import argparse
import json
import sys
from collections import defaultdict
from pathlib import Path
from typing import Any

from forms.parse import parse

ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / "DATA" / "legal_forms" / "v1" / "form_chunks.jsonl"
COLLECTION = "legal_forms"
# A (owner, 2026-10-21): list-of-forms fragments labelled as the form they list; kept in the source data, never indexed.
# Full text of each and of the real form it shadows: docs/form_map.md section 9.
EXCLUDED = frozenset({
    "cfe4c611-9fb1-528b-9981-b9790f59be81", "354a65ba-86a9-5f96-b2a2-95d1d2f3faa9", "ff5375f1-2392-5b9e-8428-eeb709a05497",
    "3c25c781-c6f0-5071-9f5f-a62f4f721d77", "fd723365-1214-5378-a678-d2633b3c7335", "75effede-ab2a-502f-97f6-edf3c7d17988",
    "7bc23dba-8f96-58c9-bf63-72e13b896d3c", "53cc5d40-590e-55bf-a0c2-e9f2cbbc05fa", "1c8d82a3-9596-52c3-9732-b8cb8b2a74c1",
    "f965c3ae-dc02-5081-9375-c60d65cdd5cd", "2fdbcbda-342d-56eb-b5d1-c0d3a1a08ece", "42b49bdc-26f0-5429-8786-d42a8dc6cd0f",
    "3ff39903-445a-51d0-be6d-abc5bb97e299", "d2d7998a-3505-5539-ae37-19eabd32739a",
})
# B2 (owner, 2026-10-21): one form from two sources cut differently; both kept under "<key>@<source>", both marked as
# fragments, listed separately. Any other key with differing content still stops the index (condition 5).
SPLIT_BY_SOURCE = frozenset({"11/2022/TT-BLĐTBXH#02"})
PAYLOAD_KEYS = ("chunk_id", "content", "form_key", "form_no", "title", "doc_number", "doc_type", "provision_id",
                "content_hash", "is_fragment", "part", "source_refs", "legal_metadata_status", "source_kind")


def load_rows(path: Path = SOURCE) -> list[dict[str, Any]]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def form_key(doc_number: str, form_no: str | None) -> str:
    """Document + form number; the appendix is part of the number when the form names it ("09/PLIII")."""
    return f"{doc_number}#{form_no}"


def source_tag(provision_id: str) -> str:
    """"full" for the form inside the full document, else the first 8 hex digits of its standalone source."""
    return provision_id.split("src:")[1][:8] if "src:" in provision_id else "full"


def row_key(row: dict[str, Any]) -> str:
    key = form_key(row["doc_number"], row.get("form_no") or parse(row)["form_no"])  # added forms carry their number
    return f"{key}@{source_tag(row['provision_id'])}" if key in SPLIT_BY_SOURCE else key


def indexable(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    return [r for r in rows if r["chunk_id"] not in EXCLUDED]


def key_collisions(rows: list[dict[str, Any]]) -> dict[str, list[list[str]]]:
    """Keys that would name two different forms. Allowed under one key: parts of the same provision, and copies of a
    provision from another source whose parts are byte-identical (same content hashes). Anything else is a collision."""
    by_key: dict[str, dict[str, list[str]]] = defaultdict(lambda: defaultdict(list))
    for row in rows:
        by_key[row_key(row)][row["provision_id"]].append(row["content_hash"])
    collisions = {}
    for key, provisions in by_key.items():
        variants = {tuple(sorted(hashes)) for hashes in provisions.values()}
        if len(variants) > 1:
            collisions[key] = [list(v) for v in sorted(variants)]
    return collisions


def to_points(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """One point per chunk (stable id = chunk_id); parts of a provision keep their source order in `part`."""
    seen: dict[str, int] = defaultdict(int)
    points = []
    for row in rows:
        p = parse(row)
        seen[row["provision_id"]] += 1
        key = row_key(row)
        points.append({**{k: row.get(k) for k in ("chunk_id", "content", "doc_number", "doc_type", "provision_id",
                                                  "content_hash", "source_refs")},
                       "is_fragment": bool(row.get("is_fragment")) or "@" in key,  # B2: both sources warn as fragments
                       "form_key": key, "form_no": row.get("form_no") or p["form_no"],
                       "title": row.get("title") or p["title"], "part": seen[row["provision_id"]],
                       "legal_metadata_status": "PENDING_REVIEW", "source_kind": row.get("source_kind", "official")})
    return points


def retrieval_text(point: dict[str, Any], limit: int = 1200) -> str:
    """What is embedded and reranked: number, title, document, the sections to fill and the opening of the body (forms
    without numbered sections, like "GIẤY ĐỀ NGHỊ VAY VỐN", say what they are for there). Not the whole form."""
    p = parse(point)
    head = f"Mẫu số {point['form_no']} — {point['title']} — {point['doc_number']}"
    body = " ".join(str(point.get("content") or "").split())[:600]
    return "\n".join([head, *p["sections"][:12], body])[:limit]


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--check", action="store_true", help="key check only")
    ap.add_argument("--limit", type=int, default=0, help="index only the first N forms (trial)")
    args = ap.parse_args(argv)
    from forms.extra import rows as extra_rows
    rows = indexable(load_rows()) + extra_rows()  # v1 + forms added 2026-10-24 (DATA/legal_forms/extra/sources.json)
    collisions = key_collisions(rows)
    if collisions:
        print(f"DỪNG: {len(collisions)} khóa trùng giữa các mẫu khác nội dung (điều kiện 5). Không ghi gì vào index.")
        for key, variants in sorted(collisions.items()):
            print(f"  {key}: {len(variants)} bản khác nhau")
        return 2
    print(f"Khóa: {len({row_key(r) for r in rows})} mẫu, không trùng; điểm kỳ vọng: {len(rows)} "
          f"({len(load_rows())} đoạn v1 trừ {len(EXCLUDED)} đoạn loại, cộng {len(rows) - len(indexable(load_rows()))} mẫu bổ sung).")
    if args.check:
        return 0
    from embeddings.bge_m3 import BgeM3Embedder
    from ingestion.indexer import cache_file, index_chunks
    from retrieval.checksum import collection_checksum
    from retrieval.qdrant_store import QdrantStore
    law = QdrantStore(collection_name="legal_chunks")
    before = collection_checksum(law.client, "legal_chunks")
    points = to_points(rows)
    if args.limit:
        keep = list(dict.fromkeys(p["provision_id"] for p in points))[:args.limit]
        points = [p for p in points if p["provision_id"] in keep]
    count = index_chunks(points, BgeM3Embedder(), QdrantStore(collection_name=COLLECTION),
                         cache_path=cache_file(ROOT / "be", Path(f"{COLLECTION}{'_trial' if args.limit else ''}.json")),
                         text_for=retrieval_text, payload_keys=PAYLOAD_KEYS)
    after = collection_checksum(law.client, "legal_chunks")
    print(f"Upserted {count} form chunks into {COLLECTION}; legal_chunks before {before}, after {after}")
    if after != before:
        print("LỖI: legal_chunks đã thay đổi — khôi phục theo docs/rollback_forms.md")
        return 3
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
