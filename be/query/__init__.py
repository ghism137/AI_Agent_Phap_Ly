"""Phase QU — query understanding: one structured reading of the question shared by routing and retrieval
(docs/query_understanding_plan.md). Behind QU_ENABLED (default off); QU_MULTIQUERY adds Q5."""

import os


def qu_enabled() -> bool:
    """Read on every question: QU_ENABLED=0 keeps the behaviour of tag `before-qu`."""
    return os.getenv("QU_ENABLED", "0") == "1"


def multiquery_enabled() -> bool:
    return qu_enabled() and os.getenv("QU_MULTIQUERY", "0") == "1"
