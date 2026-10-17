"""Offline: could a keyword/digit filter replace the LLM tool router? Reports numbers only, changes nothing.

Usage (in be/): python -m eval.keyword_filter_report <result name> [<result name> ...]
A question "needs a tool" when its golden category is calculation, missing_facts or declined.
"""

from __future__ import annotations

import json
import re
import sys

from eval.run_eval import EVAL_DIR

NEEDS_TOOL = {"calculation", "missing_facts", "declined"}
KEYWORDS = re.compile(r"\btính\b|bao nhiêu tiền|được (nhận )?bao nhiêu|bao nhiêu ngày|lãi chậm trả|trợ cấp|đóng bao nhiêu",
                      re.IGNORECASE)


def flagged(question: str) -> dict[str, bool]:
    return {"digits": bool(re.search(r"\d", question)), "keywords": bool(KEYWORDS.search(question)),
            "digits_or_keywords": bool(re.search(r"\d", question) or KEYWORDS.search(question))}


def main(argv: list[str]) -> int:
    rows = []
    for name in argv:
        report = json.loads((EVAL_DIR / "results" / f"{name}.json").read_text(encoding="utf-8"))
        cases = {c["id"]: c for c in json.loads((EVAL_DIR / report["golden"]).read_text(encoding="utf-8"))["cases"]}
        for record in report["records"]:
            case = cases[record["id"]]
            llm_tool = bool((record.get("tool_route") or {}).get("tool"))
            rows.append({"id": record["id"], "needs": case["category"] in NEEDS_TOOL, "llm": llm_tool,
                         **flagged(case["question"])})
    for method in ("llm", "digits", "keywords", "digits_or_keywords"):
        missed = [r["id"] for r in rows if r["needs"] and not r[method]]
        misused = [r["id"] for r in rows if not r["needs"] and r[method]]
        print(f"{method:<20} needs-tool missed {len(missed)}/{sum(r['needs'] for r in rows)} {missed}  "
              f"lookup flagged {len(misused)}/{sum(not r['needs'] for r in rows)} {misused}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
