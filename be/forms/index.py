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
PAYLOAD_KEYS = ("chunk_id", "content", "form_key", "form_no", "title", "doc_number", "doc_type", "provision_id",
                "content_hash", "is_fragment", "part", "source_refs", "legal_metadata_status")


def load_rows(path: Path = SOURCE) -> list[dict[str, Any]]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def form_key(doc_number: str, form_no: str | None) -> str:
    """Document + form number; the appendix is part of the number when the form names it ("09/PLIII")."""
    return f"{doc_number}#{form_no}"


def key_collisions(rows: list[dict[str, Any]]) -> dict[str, list[list[str]]]:
    """Keys that would name two different forms. Allowed under one key: parts of the same provision, and copies of a
    provision from another source whose parts are byte-identical (same content hashes). Anything else is a collision."""
    by_key: dict[str, dict[str, list[str]]] = defaultdict(lambda: defaultdict(list))
    for row in rows:
        by_key[form_key(row["doc_number"], parse(row)["form_no"])][row["provision_id"]].append(row["content_hash"])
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
        points.append({**{k: row.get(k) for k in ("chunk_id", "content", "doc_number", "doc_type", "provision_id",
                                                  "content_hash", "is_fragment", "source_refs")},
                       "form_key": form_key(row["doc_number"], p["form_no"]), "form_no": p["form_no"],
                       "title": p["title"], "part": seen[row["provision_id"]], "legal_metadata_status": "PENDING_REVIEW"})
    return points


def retrieval_text(point: dict[str, Any]) -> str:
    """What is embedded: number, title, document and the sections to fill (not the whole form; median 2.115 chars)."""
    p = parse(point)
    head = f"Mẫu số {point['form_no']} — {point['title']} — {point['doc_number']}"
    return "\n".join([head, *p["sections"][:15]])[:1500]


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--check", action="store_true", help="key check only")
    ap.add_argument("--limit", type=int, default=0, help="index only the first N forms (trial)")
    args = ap.parse_args(argv)
    rows = load_rows()
    collisions = key_collisions(rows)
    if collisions:
        print(f"DỪNG: {len(collisions)} khóa trùng giữa các mẫu khác nội dung (điều kiện 5). Không ghi gì vào index.")
        for key, variants in sorted(collisions.items()):
            print(f"  {key}: {len(variants)} bản khác nhau")
        return 2
    print(f"Khóa: {len({form_key(r['doc_number'], parse(r)['form_no']) for r in rows})} mẫu, không trùng.")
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
