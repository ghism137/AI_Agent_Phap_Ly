"""Before an eval run: refuse to start without the services it needs, and fingerprint the model (D17)."""

from __future__ import annotations

import json
from typing import Any

from eval.run_eval import EVAL_DIR


def preflight() -> None:
    """Stop with a clear message instead of recording a run full of connection errors."""
    try:
        from api.main import COLLECTION, get_store
        points = get_store().client.get_collection(COLLECTION).points_count or 0
    except Exception as exc:
        raise SystemExit(f"Dừng: không kết nối được Qdrant ({type(exc).__name__}). Mở Docker Desktop rồi chạy "
                         "`docker start legal-qdrant`.") from None
    if points == 0:
        raise SystemExit(f"Dừng: collection {COLLECTION} trong Qdrant không có điểm nào; cần index dữ liệu.")
    try:
        from llm.openai_compat import OpenAICompatClient
        OpenAICompatClient().close()
    except ValueError as exc:
        raise SystemExit(f"Dừng: cấu hình LLM chưa hợp lệ: {exc}") from None


def observe(question: str, llm: Any, user_texts: list[str] | None = None) -> dict:
    """What the tool path decides for one question (no retrieval), in the form fingerprint.json stores."""
    from legal_tools.runner import run_tool
    from router.tool_consolidator import consolidate, consolidate_enabled
    from router.tool_router import route_tool
    user_texts = user_texts or [question]
    route = consolidate(question, user_texts, llm) if consolidate_enabled() else route_tool(question, user_texts, llm)
    if route["error"]:
        raise RuntimeError(route["error"])
    if not route["tool"]:
        return {"tool": None}
    outcome = run_tool(route["tool"], route["facts"], user_texts)
    seen = {"tool": route["tool"], "status": outcome["status"]}
    if outcome["status"] == "tool_result":
        seen["inputs"] = outcome["tool_call"]["inputs"]
    elif outcome["status"] == "need_more_info":
        seen["missing"] = outcome["missing"]
    else:
        seen["reason"] = outcome["reason"]
    return seen


def fingerprint(llm: Any) -> dict:
    """Compare the model's tool decisions on fixed, clear questions with the stored answers. Warns, never blocks."""
    cases = json.loads((EVAL_DIR / "fingerprint.json").read_text(encoding="utf-8"))["cases"]
    results = []
    for case in cases:
        try:
            seen = observe(case["question"], llm)
        except RuntimeError as exc:
            if not results:  # the very first call failing means the LLM is unreachable
                raise SystemExit(f"Dừng: không gọi được LLM ({exc}).") from None
            seen = {"error": str(exc)}
        results.append({"id": case["id"], "ok": seen == case["expect"], "expected": case["expect"], "observed": seen})
    return {"ok": all(r["ok"] for r in results), "mismatches": [r["id"] for r in results if not r["ok"]],
            "cases": results}
