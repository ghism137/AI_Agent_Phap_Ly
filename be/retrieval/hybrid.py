"""Hybrid search (dense + BGE-M3 sparse, fused by RRF inside Qdrant), behind HYBRID_ENABLED (default off).

The hybrid collection `legal_chunks_hybrid` holds the same points as `legal_chunks` (same ids, payloads and dense
vectors, copied — never recomputed) plus a sparse vector per chunk computed from the same retrieval text. `legal_chunks`
is never written; its checksum is compared before and after the build.

Usage (in be/): python -m retrieval.hybrid --build          (resumable: sparse weights cached per chunk on disk)
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path
from typing import Any

from retrieval.retriever import Retriever, _build_filter, _to_result

HYBRID_COLLECTION = os.getenv("HYBRID_COLLECTION", "legal_chunks_hybrid")
ROOT = Path(__file__).resolve().parents[1]
CACHE = ROOT / "embeddings_output" / "sparse_legal_chunks.jsonl"
PREFETCH = 20


def hybrid_enabled() -> bool:
    """Read on every question: HYBRID_ENABLED=0 keeps the dense-only search of tag `before-hybrid`."""
    return os.getenv("HYBRID_ENABLED", "0") == "1"


def sparse_vector(weights: dict[int, float]) -> Any:
    from qdrant_client.models import SparseVector
    items = sorted(weights.items())
    return SparseVector(indices=[k for k, _ in items], values=[v for _, v in items])


class HybridRetriever(Retriever):
    """Same search() as Retriever (top 20 in the shared result shape); with the switch on, the 20 come from RRF over a
    dense top 20 and a sparse top 20 of the hybrid collection, with the same payload filters."""

    def search(self, query: str, *, domain: str | None = None, doc_type: str | None = None, year: int | None = None,
               status: str | None = None) -> list[dict[str, Any]]:
        if not hybrid_enabled():
            return super().search(query, domain=domain, doc_type=doc_type, year=year, status=status)
        if not query.strip():
            raise ValueError("Query must not be empty.")
        from qdrant_client.models import Fusion, FusionQuery, Prefetch
        dense, sparse = self.embedder.encode_sparse([query], with_dense=True)
        flt = _build_filter(domain, doc_type, year, status)
        response = self.store.client.query_points(
            collection_name=HYBRID_COLLECTION,
            prefetch=[Prefetch(query=dense[0], using="dense", filter=flt, limit=PREFETCH),
                      Prefetch(query=sparse_vector(sparse[0]), using="sparse", filter=flt, limit=PREFETCH)],
            query=FusionQuery(fusion=Fusion.RRF), limit=20, with_payload=True)
        return [_to_result(point) for point in response.points]


def _load_cache() -> dict[str, dict[int, float]]:
    if not CACHE.is_file():
        return {}
    out = {}
    for line in CACHE.read_text(encoding="utf-8").splitlines():
        try:
            row = json.loads(line)
        except json.JSONDecodeError:  # a line cut by a stopped run: that chunk is computed again
            continue
        out[row["chunk_id"]] = {int(k): v for k, v in row["w"].items()}
    return out


def build(batch: int = 32) -> int:
    from embeddings.bge_m3 import BgeM3Embedder
    from ingestion.indexer import build_retrieval_text
    from qdrant_client.models import Distance, PointStruct, SparseVectorParams, VectorParams
    from retrieval.checksum import collection_checksum
    from retrieval.qdrant_store import QdrantStore, deterministic_point_id
    law = QdrantStore(collection_name="legal_chunks")
    client = law.client
    before = collection_checksum(client, "legal_chunks")
    chunks = json.loads((ROOT / "ingestion_output.json").read_text(encoding="utf-8"))
    cache = _load_cache()
    # Short texts with short texts: a batch is padded to its longest text, so mixing lengths wastes most of the CPU.
    todo = sorted((c for c in chunks if c["chunk_id"] not in cache), key=lambda c: len(build_retrieval_text(c)))
    print(f"{len(chunks)} chunks, sparse cached {len(cache)}, to compute {len(todo)}", flush=True)
    if todo:
        embedder = BgeM3Embedder()
        CACHE.parent.mkdir(parents=True, exist_ok=True)
        with CACHE.open("a", encoding="utf-8") as out:
            for i in range(0, len(todo), batch):
                part = todo[i:i + batch]
                for chunk, w in zip(part, embedder.encode_sparse([build_retrieval_text(c) for c in part])):
                    cache[chunk["chunk_id"]] = w
                    out.write(json.dumps({"chunk_id": chunk["chunk_id"], "w": w}) + "\n")
                out.flush()
                print(f"  sparse {i + len(part)}/{len(todo)}", flush=True)
    if not client.collection_exists(HYBRID_COLLECTION):
        client.create_collection(HYBRID_COLLECTION, vectors_config={"dense": VectorParams(size=1024, distance=Distance.COSINE)},
                                 sparse_vectors_config={"sparse": SparseVectorParams()})
    ids = {deterministic_point_id(c["chunk_id"]): c["chunk_id"] for c in chunks}
    offset, written = None, 0
    while True:  # copy every legal_chunks point (id, payload, dense vector) and add its sparse vector
        points, offset = client.scroll("legal_chunks", limit=256, offset=offset, with_payload=True, with_vectors=True)
        client.upsert(HYBRID_COLLECTION, points=[
            PointStruct(id=p.id, payload=p.payload, vector={"dense": p.vector, "sparse": sparse_vector(cache[ids[str(p.id)]])})
            for p in points])
        written += len(points)
        if offset is None:
            break
    after = collection_checksum(client, "legal_chunks")
    count = client.count(HYBRID_COLLECTION, exact=True).count
    print(f"{HYBRID_COLLECTION}: {count} points (written {written}); legal_chunks before {before}, after {after}")
    if after != before or count != len(chunks):
        print("LỖI: legal_chunks đổi hoặc thiếu điểm — xóa collection hybrid và kiểm tra lại.")
        return 3
    return 0


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--build", action="store_true")
    args = ap.parse_args(argv)
    return build() if args.build else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
