"""Build retrieval text, embed legal chunks, and upsert them into Qdrant."""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
from typing import Any
import numpy as np

from embeddings.bge_m3 import BgeM3Embedder
from retrieval.qdrant_store import QdrantStore


def build_retrieval_text(chunk: dict[str, Any]) -> str:
    """Build searchable context from legacy embedding fields and parsed metadata."""
    parts = []
    labels = (
        ("doc_type", "Loại văn bản"),
        ("doc_name", "Tên văn bản"),
        ("year", "Năm"),
        ("chapter", "Chương"),
        ("article", "Điều"),
        ("clause", "Khoản"),
        ("point", "Điểm"),
        ("status", "Hiệu lực"),
    )
    for key, label in labels:
        value = chunk.get(key)
        if value is None or value == "":
            continue
        parts.append(f"{label}: {value}")
    content = str(chunk.get("content", ""))
    if content:
        parts.append(content)
    if not parts:
        raise ValueError(
            f"Chunk {chunk.get('chunk_id', '<unknown>')} has no retrieval text")
    return "\n".join(parts)


def cache_file(project_root: Path, input_path: Path) -> Path:
    """One vector cache per dataset (Part I fix): the law index keeps its historical name; any other input gets its own
    file, so indexing forms can never overwrite or reuse the law vectors."""
    name = "embeddings.npy" if input_path.name == "ingestion_output.json" else f"embeddings_{input_path.stem}.npy"
    return project_root / "embeddings_output" / name


def _texts_checksum(texts: list[str]) -> str:
    return hashlib.sha256("\n\x00".join(texts).encode("utf-8")).hexdigest()


def _load_cache(cache_path: Path | None, count: int, checksum: str) -> Any:
    if not cache_path or not cache_path.exists():
        return None
    sidecar = cache_path.with_suffix(".sha256")
    if sidecar.exists():
        if sidecar.read_text(encoding="utf-8").strip() != checksum:
            print(f"Cache {cache_path.name} was built from other texts. Recomputing...")
            return None
    else:
        # shortcut: a cache saved before checksums (the law cache) is trusted on count alone; rebuild it to get a sidecar
        print(f"Cache {cache_path.name} has no checksum; trusting it only because the count matches.")
    vectors = np.load(cache_path)
    if len(vectors) != count:
        print("Cached vector count does not match chunks. Recomputing...")
        return None
    print(f"Loaded cached embeddings from {cache_path}")
    return vectors


def index_chunks(
    chunks: list[dict[str, Any]], embedder: Any, store: Any, cache_path: Path | None = None,
    text_for: Any = build_retrieval_text, payload_keys: tuple[str, ...] | None = None,
) -> int:
    """Embed and upsert chunks; vectors are cached on disk with a checksum of the texts they were computed from."""
    if not chunks:
        return 0
    texts = [text_for(chunk) for chunk in chunks]
    checksum = _texts_checksum(texts)
    vectors = _load_cache(cache_path, len(chunks), checksum)
    if vectors is None:
        vectors = embedder.encode(texts)
        if cache_path:
            cache_path.parent.mkdir(parents=True, exist_ok=True)
            np.save(cache_path, vectors)
            cache_path.with_suffix(".sha256").write_text(checksum, encoding="utf-8")
            print(f"Saved embeddings cache to {cache_path}")

    if len(vectors) != len(chunks):
        raise ValueError(
            "Embedder returned a different number of vectors than chunks")
    return store.upsert(chunks, vectors) if payload_keys is None else store.upsert(chunks, vectors, payload_keys=payload_keys)


def main(argv: list[str] | None = None) -> int:
    project_root = Path(__file__).resolve().parents[1]
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", nargs="?", type=Path,
                        default=project_root / "ingestion_output.json")
    parser.add_argument("--collection", default="legal_chunks")
    args = parser.parse_args(argv)

    chunks = json.loads(args.input.read_text(encoding="utf-8"))
    if not isinstance(chunks, list):
        raise ValueError(f"Expected a JSON array of chunks in {args.input}")

    cache_path = cache_file(project_root, args.input)

    count = index_chunks(
        chunks,
        BgeM3Embedder(),
        QdrantStore(collection_name=args.collection),
        cache_path=cache_path,
    )
    print(f"Upserted {count} chunks into Qdrant collection {args.collection}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())