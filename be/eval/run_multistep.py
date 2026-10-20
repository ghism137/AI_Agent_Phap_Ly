"""Part C (C8): run golden_multistep.json, including the user's answers to ask-backs. Measurement only.

USE_GRAPH unset or 1 (default, D28) -> LangGraph agent, answers resume the same thread_id; otherwise the single-step pipeline, answers are
sent with the conversation history (what the frontend does today).
Usage (in be/): python -m eval.run_multistep --out NAME [--golden golden_multistep_v2.json]
Metrics: completed_correct (final status, tool and every expected Điều present), ask_back_correct, not_over_limit,
mean working steps (tool + lookups).
"""

from __future__ import annotations

import argparse
import inspect
import json
import sys
import time

from eval.run_eval import EVAL_DIR, CountingLLM

WORKING = ("tool", "retrieve", "retrieve_again")


def articles_of(result: dict) -> set[str]:
    found = {c.get("article") for c in result.get("citations", [])}
    call = result.get("tool_call") or {}
    for basis in [*((call.get("output") or {}).get("legal_bases") or []), *(call.get("extra_bases") or [])]:
        found.add(basis.get("article"))
    return {a for a in found if a}


def run_case(runner, case: dict) -> dict:
    graph = "thread_id" in inspect.signature(runner.answer).parameters
    thread = {"thread_id": f"ms-{case['id']}"} if graph else {}
    started, history = time.perf_counter(), []
    first = result = runner.answer(case["question"], history=[], **thread)
    turns = list(case.get("turns", []))
    statuses = [result.get("status")]
    asked = result.get("status") == "need_more_info"
    last_user = case["question"]
    while turns and result.get("status") == "need_more_info":
        turn = turns.pop(0)
        if not graph:  # the pipeline sees the ask-back through the conversation history
            history += [{"role": "user", "content": last_user}, {"role": "assistant", "content": result["answer"]}]
        result, last_user = runner.answer(turn, history=history, **thread), turn
        statuses.append(result.get("status"))
    expect = case["expect"]
    tool_ok = expect["tool"] is None or (result.get("tool_call") or {}).get("name") == expect["tool"]
    checks = {
        "completed_correct": result.get("status") == expect["status"] and tool_ok
        and set(expect["articles_all"]) <= articles_of(result),
        "ask_back_correct": asked == expect["ask_back"],
        "not_over_limit": result.get("status") != "step_limit" and "quá thời gian" not in (result.get("answer") or ""),
    }
    steps = result.get("steps") or []
    working = sum(s["node"] in WORKING for s in steps) if steps else 1
    return {"id": case["id"], "statuses": statuses, "checks": checks, "working_steps": working,
            "articles": sorted(articles_of(result)), "first_missing": first.get("missing"),
            "steps": steps, "final_validation": result.get("final_validation"), "status": result.get("status"),
            "answer": result.get("answer"), "latency_s": round(time.perf_counter() - started, 1)}


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", required=True)
    parser.add_argument("--ids")
    parser.add_argument("--golden", default="golden_multistep.json")
    args = parser.parse_args(argv)
    cases = json.loads((EVAL_DIR / args.golden).read_text(encoding="utf-8"))["cases"]
    if args.ids:
        cases = [c for c in cases if c["id"] in set(args.ids.split(","))]
    from api.main import get_pipeline
    from eval.checks import fingerprint, preflight
    preflight()
    runner = get_pipeline()
    llm = CountingLLM(runner.llm)
    runner.llm = llm
    fp = fingerprint(llm)
    if not fp["ok"]:
        print(f"!!! CẢNH BÁO: dấu vân tay model lệch ở {', '.join(fp['mismatches'])} !!!", flush=True)
    started, records = time.perf_counter(), []
    for case in cases:
        rec = run_case(runner, case)
        records.append(rec)
        failed = [k for k, v in rec["checks"].items() if not v]
        print(f"{case['id']:<5} {' -> '.join(map(str, rec['statuses'])):<40} steps={rec['working_steps']} "
              f"{'OK' if not failed else 'FAIL ' + ','.join(failed)}", flush=True)
    summary = {k: f"{sum(r['checks'][k] for r in records)}/{len(records)}" for k in records[0]["checks"]}
    summary["mean_working_steps"] = round(sum(r["working_steps"] for r in records) / len(records), 2)
    report = {"fingerprint_ok": fp["ok"], "name": args.out, "golden": args.golden, "graph": type(runner).__name__, "model": llm.llm.model,
              "served_models": sorted(getattr(llm.llm, "served_models", [])), "llm_calls": llm.calls,
              "usage": getattr(llm.llm, "usage", None), "elapsed_s": round(time.perf_counter() - started, 1),
              "fingerprint": fp, "summary": summary, "records": records}
    (EVAL_DIR / "results" / f"{args.out}.json").write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps(summary, ensure_ascii=False), f"| {llm.calls} LLM calls, {report['elapsed_s']}s, tokens {report['usage']}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
