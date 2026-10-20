"""Point count and content checksum of a Qdrant collection (Part I index safety; read-only).

Usage (in be/): python -m retrieval.checksum [collection]   -> prints "<collection> <count> <sha256>"
The checksum covers every point id, vector and payload, sorted by id, so any change to the law index shows up.
"""

from __future__ import annotations

import hashlib
import json
import sys

import numpy as np


def collection_checksum(client, collection: str) -> tuple[int, str]:
    rows, offset = [], None
    while True:
        points, offset = client.scroll(collection, limit=1000, offset=offset, with_payload=True, with_vectors=True)
        rows += [(str(p.id), np.asarray(p.vector, dtype=np.float32).tobytes(),
                  json.dumps(p.payload, ensure_ascii=False, sort_keys=True)) for p in points]
        if offset is None:
            break
    digest = hashlib.sha256()
    for point_id, vector, payload in sorted(rows):
        digest.update(point_id.encode() + vector + payload.encode("utf-8"))
    return len(rows), digest.hexdigest()


def main(argv: list[str]) -> int:
    from retrieval.qdrant_store import QdrantStore
    collection = argv[0] if argv else "legal_chunks"
    store = QdrantStore(collection_name=collection)
    try:
        count, digest = collection_checksum(store.client, collection)
    finally:
        store.client.close()
    print(collection, count, digest)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
