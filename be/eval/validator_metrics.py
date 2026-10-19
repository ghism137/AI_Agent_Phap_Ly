"""Phase 3 metrics (Part B4). Added next to the frozen ones; nothing here changes an old metric.

- numbers_grounded_v2: numbers_grounded, but numbers inside official document names (doc_title, doc_names table) count.
- doc_name_valid: the answer before validation names no document outside the table / cited documents.
- validator_false_block: passes unless the validator blocked an answer the old checks judge correct
  (tool categories: any block; lookup/follow_up: citation_correct on the kept citations and no ungrounded number).
- validator_miss: passes unless the validator let through an answer with numbers the v2 check still finds ungrounded.
"""

from __future__ import annotations

import json
import re

from eval.run_eval import EVIDENCE_HEADER, numbers
from rag.doc_names import all_names

TOOL_CATEGORIES = ("calculation", "missing_facts", "declined")


def ungrounded_v2(case: dict, result: dict, answer: str | None = None) -> list[str]:
    explanation = (result.get("answer") if answer is None else answer) or ""
    explanation = re.sub(r"\(\d{1,2}\)", " ", explanation.split(EVIDENCE_HEADER)[0])  # inline list markers "(3)"
    allowed = [case["question"], *(m["content"] for m in case.get("history", [])), *all_names()]
    for c in result.get("citations", []):
        allowed += [str(c.get(k) or "") for k in ("quote", "doc_name", "doc_title", "article", "clause", "point")]
    if result.get("tool_call"):
        allowed.append(json.dumps(result["tool_call"], ensure_ascii=False))
    return sorted(numbers(explanation, skip_list_markers=True) - numbers(" ".join(allowed)))


def extra_checks(case: dict, result: dict) -> dict[str, bool]:
    category, status, checks = case["category"], result.get("status"), {}
    if category in ("lookup", "follow_up", "calculation", "missing_facts") and status in ("answered", "tool_result"):
        checks["numbers_grounded_v2"] = not ungrounded_v2(case, result)
    validation = result.get("validation")
    if validation is None:
        return checks  # the validator did not run (no answer to check, or an old result file)
    blocked = status == "validation_failed"
    if category in ("lookup", "follow_up"):
        checks["doc_name_valid"] = not any(p["type"] == "doc_name" for p in validation["problems"])
        expect = case["expect"]
        cites_right = any(c.get("article") in expect["articles"] and expect["doc_hint"] in str(c.get("doc_name"))
                          for c in result.get("citations", []))  # citations are kept when blocked
        pre_ok = cites_right and not ungrounded_v2(case, result, result.get("pre_validation_answer"))
        checks["validator_false_block"] = not (blocked and pre_ok)
    elif category in TOOL_CATEGORIES:
        checks["validator_false_block"] = not blocked
    # Same scope as numbers_grounded: ask-back and decline texts are code-written from the tool specs (fixed after the
    # first Part B run, where they were wrongly counted as misses).
    if status in ("answered", "tool_result") and category in ("lookup", "follow_up", *TOOL_CATEGORIES):
        checks["validator_miss"] = not ungrounded_v2(case, result)
    return checks
