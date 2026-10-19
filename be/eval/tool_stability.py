"""Run only the tool-selection path N times per question and list the questions whose decision changes.

Usage (in be/): python -m eval.tool_stability --runs 3 golden_tools.json golden_heldout.json golden.json:M02
Follow-up questions get their earlier user messages but no LLM rewrite (shortcut: measures tool choice only).
Reports numbers only; nothing is tuned from it.
"""

from __future__ import annotations

import argparse
import json
import sys
import time

from eval.checks import observe, preflight
from eval.run_eval import EVAL_DIR


def load(specs: list[str]) -> list[dict]:
    cases = []
    for spec in specs:
        name, _, ids = spec.partition(":")
        wanted = set(ids.split(",")) if ids else None
        cases += [dict(c, golden=name) for c in json.loads((EVAL_DIR / name).read_text(encoding="utf-8"))["cases"]
                  if wanted is None or c["id"] in wanted]
    return cases


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("golden", nargs="+", help="file.json or file.json:ID1,ID2")
    parser.add_argument("--runs", type=int, default=3)
    parser.add_argument("--out", default="tool_stability")
    args = parser.parse_args(argv)
    preflight()
    from llm.openai_compat import OpenAICompatClient
    llm, rows, started = OpenAICompatClient(), [], time.perf_counter()
    for case in load(args.golden):
        texts = [m["content"] for m in case.get("history", []) if m["role"] == "user"] + [case["question"]]
        seen = []
        for _ in range(args.runs):
            try:
                seen.append(observe(case["question"], llm, texts))
            except RuntimeError as exc:
                seen.append({"error": str(exc)})
        distinct = {json.dumps(s, sort_keys=True, ensure_ascii=False) for s in seen}
        rows.append({"golden": case["golden"], "id": case["id"], "consistent": len(distinct) == 1, "runs": seen})
        print(f"{case['id']:<5} {'ok' if len(distinct) == 1 else 'VARIES'}  {sorted(distinct)[0][:110]}", flush=True)
    report = {"model": llm.model, "served_models": sorted(llm.served_models), "runs": args.runs, "usage": llm.usage,
              "elapsed_s": round(time.perf_counter() - started, 1),
              "inconsistent": [r["id"] for r in rows if not r["consistent"]], "rows": rows}
    (EVAL_DIR / "results" / f"{args.out}.json").write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"\ninconsistent {len(report['inconsistent'])}/{len(rows)}: {report['inconsistent']}")
    print(f"model {report['model']} served {report['served_models']} tokens {report['usage']} {report['elapsed_s']}s")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
