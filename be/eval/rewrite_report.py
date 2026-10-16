"""Offline report on follow-up rewrites: block rate per word-coverage threshold and wrongly blocked cases.

Usage (from be/): python -m eval.rewrite_report <result name>   e.g. followup_phase1
Reads eval/results/<name>.json only; no service calls.
"""

from __future__ import annotations

import json
import sys

from eval.run_eval import EVAL_DIR
from rag.reflection import WORD_COVERAGE_THRESHOLD

THRESHOLDS = (0.7, 0.75, 0.8, 0.85, 0.9, 0.95, 1.0)


def candidates(records: list[dict]) -> list[dict]:
    """One row per LLM rewrite candidate that went through check_rewrite."""
    rows = []
    for r in records:
        rewrite = r.get("rewrite") or {}
        check = rewrite.get("check")
        if not check:
            continue
        rows.append({"id": r["id"], "expect": r.get("rewrite_expect"), "status": rewrite["status"],
                     "numbers_ok": not check["ungrounded_numbers"] and not check["ungrounded_quantities"],
                     "coverage": check["word_coverage"], "unknown_words": check["unknown_words"],
                     "ungrounded": check["ungrounded_numbers"] + check["ungrounded_quantities"]})
    return rows


def blocked(row: dict, threshold: float) -> bool:
    return not row["numbers_ok"] or row["coverage"] < threshold


def wrongly_blocked(row: dict, threshold: float) -> bool:
    """A rewrite that should happen and is blocked only by word coverage (numbers were fine)."""
    return row["expect"] == "rewrite" and row["numbers_ok"] and row["coverage"] < threshold


def main(argv: list[str]) -> int:
    if len(argv) != 1:
        print(__doc__)
        return 2
    report = json.loads((EVAL_DIR / "results" / f"{argv[0]}.json").read_text(encoding="utf-8"))
    records = report["records"]
    statuses: dict[str, int] = {}
    for r in records:
        status = (r.get("rewrite") or {}).get("status", "missing")
        statuses[status] = statuses.get(status, 0) + 1
    print(f"{report.get('golden')}: {len(records)} cases, rewrite status: {statuses}")
    rows = candidates(records)
    print(f"\nthreshold  blocked/candidates  wrongly_blocked   (current = {WORD_COVERAGE_THRESHOLD})")
    for t in THRESHOLDS:
        print(f"{t:>9}  {sum(blocked(r, t) for r in rows):>7}/{len(rows):<10}  {sum(wrongly_blocked(r, t) for r in rows):>8}")
    print("\nper candidate:")
    for r in rows:
        flag = "WRONGLY BLOCKED" if wrongly_blocked(r, WORD_COVERAGE_THRESHOLD) else (
            "blocked" if blocked(r, WORD_COVERAGE_THRESHOLD) else "accepted")
        print(f"{r['id']:<5} expect={r['expect']:<9} coverage={r['coverage']:<5} {flag:<16}"
              f" unknown={r['unknown_words']} ungrounded={r['ungrounded']}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
