"""BGE cross-encoder reranking, loaded only when instantiated.

RERANK_URL (default empty = off) sends the pairs to a remote GPU server running the same model (be/remote_rerank/);
any remote failure falls back to the local CPU model, which is always loaded.
"""

from __future__ import annotations

import logging
import math
import os
from collections.abc import Sequence
from typing import Any

logger = logging.getLogger(__name__)


class CrossEncoderReranker:
    """Score query/content pairs with BGE's cross-encoder reranker."""

    def __init__(
        self,
        model_name: str = "BAAI/bge-reranker-v2-m3",
        use_fp16: bool = False,
        model: Any | None = None,
    ) -> None:
        if model is None:
            try:
                from FlagEmbedding import FlagReranker
            except ImportError as exc:
                raise RuntimeError(
                    "Cross-encoder reranking requires FlagEmbedding."
                ) from exc
            model = FlagReranker(model_name, use_fp16=use_fp16, normalize=True)
        self.model = model
        self.last_source = "cpu"

    def score(self, query: str, contents: Sequence[str]) -> list[float]:
        """Return one normalized rerank score for each content, in order."""
        if not contents:
            return []
        url = os.getenv("RERANK_URL", "").strip()
        if url:
            try:
                scores = _remote_scores(url, query, contents)
                self.last_source = "remote"
                return scores
            except Exception as exc:  # any remote problem: same model on CPU; never log the token or the texts
                if os.getenv("RERANK_REQUIRE_REMOTE", "0") == "1":  # GPU-only measurements: fail, never mix in CPU scores
                    raise RuntimeError(f"Remote rerank failed ({type(exc).__name__}) and RERANK_REQUIRE_REMOTE=1.") from None
                logger.warning("Remote rerank failed (%s); using local CPU.", type(exc).__name__)
                self.last_source = "cpu_fallback"
        else:
            self.last_source = "cpu"
        scores = self.model.compute_score([(query, content) for content in contents])
        if isinstance(scores, (float, int)):
            return [float(scores)]
        return [float(score) for score in scores]


def _remote_scores(url: str, query: str, contents: Sequence[str]) -> list[float]:
    import httpx

    response = httpx.post(
        url.rstrip("/") + "/score",
        json={"query": query, "contents": list(contents)},
        headers={"Authorization": f"Bearer {os.getenv('RERANK_TOKEN', '')}"},
        timeout=float(os.getenv("RERANK_TIMEOUT_S", "30")),
    )
    if response.status_code != 200:
        raise RuntimeError(f"HTTP {response.status_code}")
    scores = response.json()["scores"]
    if not isinstance(scores, list) or len(scores) != len(contents):
        raise ValueError("score count mismatch")
    if not all(isinstance(s, (int, float)) and not isinstance(s, bool) and math.isfinite(s) for s in scores):
        raise ValueError("non-finite or non-numeric score")
    return [float(s) for s in scores]
