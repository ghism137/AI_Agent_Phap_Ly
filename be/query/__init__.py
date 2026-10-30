"""Phase QU — query understanding: one structured reading of the question shared by routing and retrieval
(docs/query_understanding_plan.md). Behind QU_ENABLED (default on); QU_MULTIQUERY (default on) adds Q5."""

import os


def qu_enabled() -> bool:
    """Read on every question: QU_ENABLED=0 keeps the behaviour of tag `before-qu`. On by default since 30/10 (measured)."""
    return os.getenv("QU_ENABLED", "1") == "1"


def multiquery_enabled() -> bool:
    return qu_enabled() and os.getenv("QU_MULTIQUERY", "1") == "1"
