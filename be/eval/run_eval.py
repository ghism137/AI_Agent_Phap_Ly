"""Run the golden question set through the real pipeline and score it.

Usage (from be/):
    python -m eval.run_eval --out baseline            # full run, saved to eval/results/baseline.json
    python -m eval.run_eval --ids L04,F01 --out dev    # quick subset while developing
    python -m eval.run_eval --category lookup --compare baseline

Needs Qdrant, the BGE models and Groq (calls are counted and reported).
"""

from __future__ import annotations

import argparse
import importlib
import inspect
import json
import re
import sys
import time
from pathlib import Path
from typing import Any

from llm.openai_compat import ModelMismatchError  # importing it opens no connection

EVAL_DIR = Path(__file__).resolve().parent
EVIDENCE_HEADER = "\n\nCăn cứ pháp lý từ dữ liệu truy xuất:"
METRICS = {  # metric -> categories it is computed on
    "citation_valid": ("lookup", "follow_up"),
    "citation_correct": ("lookup", "follow_up"),
    "numbers_grounded": ("lookup", "follow_up", "calculation", "missing_facts"),
    "tool_correct": ("calculation", "missing_facts"),
    "calc_match": ("calculation",),
    "ask_back_correct": ("missing_facts",),
    "refusal_correct": ("out_of_scope",),
    "refusal_correct_strict": ("out_of_scope",),  # added phase 2: a crashed run ("error") is not a refusal
    "tool_not_misused": ("lookup", "follow_up"),  # added after baseline (decision D7)
    "decline_correct": ("declined",),
    # phase 3 (Part B4), computed in eval/validator_metrics.py
    "numbers_grounded_v2": ("lookup", "follow_up", "calculation", "missing_facts"),
    "doc_name_valid": ("lookup", "follow_up"),
    "validator_false_block": ("lookup", "follow_up", "calculation", "missing_facts", "declined"),
    "validator_miss": ("lookup", "follow_up", "calculation", "missing_facts", "declined"),  # phase 2: out-of-scope cases refused with the right reason (golden_tools.json)
}


class CountingLLM:
    """Retry with exponential backoff and count every generate() attempt."""

    def __init__(self, llm: Any, retries: int = 4, base_delay: float = 2.0) -> None:
        self.llm, self.retries, self.base_delay = llm, retries, base_delay
        self.calls = 0

    def generate(self, *args: Any, **kwargs: Any) -> Any:
        for attempt in range(self.retries + 1):
            self.calls += 1
            try:
                return self.llm.generate(*args, **kwargs)
            except RuntimeError:  # GroqClient hides the status code, so rate limits are not distinguishable
                if attempt == self.retries:
                    raise
                time.sleep(self.base_delay * 2 ** attempt)

    def close(self) -> None:
        self.llm.close()


SCALE = {"triệu": 10**6, "tỷ": 10**9}


def _scaled(match: re.Match) -> str:
    value = float(match.group(1).replace(",", "."))
    return str(int(round(value * SCALE[match.group(2)])))


def numbers(text: str, *, skip_list_markers: bool = False) -> set[str]:
    """Numbers as digit strings: '03' == '3', '5.000.000' == '5 000 000' == '5 triệu' == '5000000'.

    shortcut: only triệu/tỷ and grouped thousands are normalised; Phase 3's validator owns full normalisation.
    """
    if skip_list_markers:  # "1." / "a)" enumeration in the LLM's own text is not a legal fact
        text = re.sub(r"(?m)^\s*\d+[.)]\s", " ", text)
    text = re.sub(r"(\d+(?:[.,]\d+)?)\s*(triệu|tỷ)", _scaled, text)
    found = re.findall(r"\d+(?:[.,   ]\d{3})*", text)
    return {re.sub(r"[.,   ]", "", n).lstrip("0") or "0" for n in found}


def ungrounded_numbers(case: dict, result: dict) -> list[str]:
    explanation = result.get("answer") or ""
    explanation = explanation.split(EVIDENCE_HEADER)[0]
    allowed = [case["question"], *(m["content"] for m in case.get("history", []))]  # user-given facts
    for c in result.get("citations", []):
        allowed += [str(c.get(k) or "") for k in ("quote", "doc_name", "article", "clause", "point")]
    if result.get("tool_call"):
        allowed.append(json.dumps(result["tool_call"], ensure_ascii=False))
    return sorted(numbers(explanation, skip_list_markers=True) - numbers(" ".join(allowed)))


def expected_rule_output(expect: dict) -> dict:
    domain, name = expect["tool"].split(".")
    calculate = importlib.import_module(f"rules.{domain}.{name}").calculate
    extra = {"eligible": True} if expect.get("eligible_undetermined") else {}
    return calculate(**expect["inputs"], **extra)


def citation_valid(status: Any, citations: list[dict], contents: dict[str, str]) -> bool:
    return status == "answered" and bool(citations) and all(
        c["chunk_id"] in contents and c["quote"] and c["quote"] in contents[c["chunk_id"]] for c in citations)


def score(case: dict, result: dict) -> dict[str, bool]:
    category, expect = case["category"], case["expect"]
    status, citations = result.get("status"), result.get("citations", [])
    tool_call = result.get("tool_call") or {}
    checks: dict[str, bool] = {}
    if category in METRICS["citation_valid"]:
        contents = {c["chunk_id"]: c["content"] for c in result.get("top_5_after_rerank", [])}
        checks["citation_valid"] = citation_valid(status, citations, contents)
        checks["citation_correct"] = status == "answered" and any(
            c.get("article") in expect["articles"] and expect["doc_hint"] in str(c.get("doc_name")) for c in citations)
    if category in METRICS["numbers_grounded"] and status in ("answered", "tool_result"):
        checks["numbers_grounded"] = not ungrounded_numbers(case, result)
    if category in METRICS["tool_correct"]:
        checks["tool_correct"] = tool_call.get("name") == expect["tool"]
    if category == "calculation":
        output = (tool_call.get("output") or {}).get("result")
        wanted = expected_rule_output(expect)["result"]
        if expect.get("eligible_undetermined"):
            checks["calc_match"] = bool(output) and output.get("amount") == wanted["amount"] \
                and output.get("eligible") is not True
        else:
            checks["calc_match"] = output == wanted
    if category == "missing_facts":
        checks["ask_back_correct"] = status == "need_more_info" and set(expect["missing"]) <= set(result.get("missing", []))
    if category == "out_of_scope":
        checks["refusal_correct"] = status != "answered" and not citations and not tool_call
        checks["refusal_correct_strict"] = checks["refusal_correct"] and status != "error"
    if category == "declined":
        checks["decline_correct"] = status == "tool_declined" and tool_call.get("name") == expect["tool"]             and result.get("decline_reason") == expect["reason"]
    if category in METRICS["tool_not_misused"]:  # a pure lookup must not be pushed into a tool
        checks["tool_not_misused"] = not tool_call and status not in ("tool_result", "need_more_info")
    from eval.validator_metrics import extra_checks  # late import: that module imports this one
    checks.update(extra_checks(case, result))
    return checks


def ask(pipeline: Any, case: dict) -> dict:
    # Pass history only once the pipeline accepts it (Phase 1); until then follow-ups run single-turn.
    if "history" in inspect.signature(pipeline.answer).parameters:
        return pipeline.answer(case["question"], history=case.get("history", []))
    return pipeline.answer(case["question"])


def summarize(records: list[dict]) -> dict[str, dict]:
    summary = {}
    for metric in METRICS:
        values = [r["checks"][metric] for r in records if metric in r["checks"]]
        if values:
            summary[metric] = {"passed": sum(values), "total": len(values), "rate": round(sum(values) / len(values), 3)}
    return summary


def run(cases: list[dict], pipeline: Any, llm: CountingLLM) -> list[dict]:
    records = []
    for case in cases:
        before, started = llm.calls, time.perf_counter()
        try:
            result, error = ask(pipeline, case), None
        except ModelMismatchError:
            raise  # stop the whole run: numbers from another model must not be mixed in
        except Exception as exc:  # record and keep going; one failure must not hide the rest
            result, error = {"status": "error"}, f"{type(exc).__name__}: {exc}"
        record = {
            "id": case["id"], "category": case["category"], "status": result.get("status"), "error": error,
            "route": result.get("route"), "answer": result.get("answer"),
            "citations": [{k: c.get(k) for k in ("chunk_id", "doc_name", "article", "clause", "point", "quote")}
                          for c in result.get("citations", [])],
            # Top 5 texts let citation_valid be re-scored offline (decision D9).
            "context": [{"chunk_id": c["chunk_id"], "content": c["content"]}
                        for c in result.get("top_5_after_rerank", [])],
            "tool_call": result.get("tool_call"), "missing": result.get("missing"),
            "tool_route": result.get("tool_route"), "decline_reason": result.get("decline_reason"),
            "steps": result.get("steps"), "final_validation": result.get("final_validation"),  # agent trace, non-scoring
            "validation": result.get("validation"), "pre_validation_answer": result.get("pre_validation_answer"),
            "dropped_evidence": result.get("dropped_evidence"),
            # Rewrite of a golden sample question (Phase 1); used to tune the word-coverage threshold offline.
            "rewrite": result.get("rewrite"), "rewrite_expect": case.get("rewrite_expect"),
            "checks": score(case, result), "ungrounded_numbers": ungrounded_numbers(case, result),
            "known_baseline_failure": case.get("known_baseline_failure"),
            "latency_s": round(time.perf_counter() - started, 2), "llm_calls": llm.calls - before,
        }
        records.append(record)
        failed = [k for k, ok in record["checks"].items() if not ok]
        print(f"{case['id']:<4} {str(record['status']):<22} {'OK' if not failed else 'FAIL ' + ','.join(failed)}"
              + (f"  [{error}]" if error else ""), flush=True)
    return records


def rescore(name: str, cases: list[dict]) -> dict:
    """Recompute answer-text checks from a saved run without calling any service.

    citation_valid is recomputed only for runs that saved the Top 5 texts ("context"); older runs
    such as the baseline keep their recorded value.
    """
    path = EVAL_DIR / "results" / f"{name}.json"
    report = json.loads(path.read_text(encoding="utf-8"))
    by_id = {c["id"]: c for c in cases}
    for record in report["records"]:
        record["ungrounded_numbers"] = ungrounded_numbers(by_id[record["id"]], record)
        if "context" in record and "citation_valid" in record["checks"]:
            contents = {c["chunk_id"]: c["content"] for c in record["context"]}
            record["checks"]["citation_valid"] = citation_valid(record["status"], record["citations"], contents)
        record["checks"].pop("numbers_grounded", None)
        if record["category"] in METRICS["numbers_grounded"] and record["status"] in ("answered", "tool_result"):
            record["checks"]["numbers_grounded"] = not record["ungrounded_numbers"]
    report.setdefault("summary_before_rescore", report["summary"])  # keep the first numbers visible
    report["summary"], report["rescored"] = summarize(report["records"]), time.strftime("%Y-%m-%dT%H:%M:%S")
    path.write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding="utf-8")
    return report


def print_summary(summary: dict, previous: dict | None) -> None:
    print("\nmetric               passed/total   rate" + ("   before   delta" if previous else ""))
    for metric, s in summary.items():
        line = f"{metric:<20} {s['passed']:>6}/{s['total']:<6} {s['rate']:>6.1%}"
        if previous and metric in previous:
            line += f"   {previous[metric]['rate']:>6.1%}   {s['rate'] - previous[metric]['rate']:+.1%}"
        print(line)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--ids", help="Comma-separated case ids, e.g. L04,F01")
    parser.add_argument("--category", choices=sorted({c for cats in METRICS.values() for c in cats}))
    parser.add_argument("--out", default="latest", help="Result name under eval/results/")
    parser.add_argument("--compare", help="Result name to compare against, e.g. baseline")
    parser.add_argument("--rescore", metavar="NAME", help="Re-score a saved result offline (no service calls)")
    parser.add_argument("--golden", default="golden.json", help="Question file under eval/, e.g. golden_followup.json")
    args = parser.parse_args(argv)

    cases = json.loads((EVAL_DIR / args.golden).read_text(encoding="utf-8"))["cases"]
    if args.rescore:
        report = rescore(args.rescore, cases)
        print_summary(report["summary"], report["summary_before_rescore"])
        return 0
    if args.ids:
        wanted = set(args.ids.split(","))
        cases = [c for c in cases if c["id"] in wanted]
    if args.category:
        cases = [c for c in cases if c["category"] == args.category]
    if not cases:
        parser.error("no cases selected")

    from api.main import get_pipeline  # same construction as the running API
    from eval.checks import fingerprint, preflight

    preflight()  # no half-run with services down
    pipeline = get_pipeline()
    llm = CountingLLM(pipeline.llm)
    pipeline.llm = llm
    fp = fingerprint(llm)  # its calls/tokens are included in the run totals and also kept here
    fp.update(llm_calls=llm.calls, usage=dict(getattr(llm.llm, "usage", None) or {}))
    warning = "" if fp["ok"] else f"!!! CẢNH BÁO: dấu vân tay model lệch ở {', '.join(fp['mismatches'])} — model có thể đã đổi !!!"
    if warning:
        print(warning, flush=True)
    started = time.perf_counter()
    records = run(cases, pipeline, llm)
    summary = summarize(records)
    report = {"fingerprint_ok": fp["ok"], "warning": warning or None, "name": args.out, "golden": args.golden, "created": time.strftime("%Y-%m-%dT%H:%M:%S"),
              "model": llm.llm.model,
              "served_models": sorted(getattr(llm.llm, "served_models", [])),  # "model" field returned by the endpoint
              "cases": len(records), "llm_calls": llm.calls, "elapsed_s": round(time.perf_counter() - started, 1),
              "usage": getattr(llm.llm, "usage", None),  # real input/output tokens when the adapter reports them
              "tool_router_s": round(sum((r["tool_route"] or {}).get("latency_s") or 0 for r in records), 1),
              "fingerprint": fp, "summary": summary, "records": records}
    out = EVAL_DIR / "results" / f"{args.out}.json"
    out.parent.mkdir(exist_ok=True)
    out.write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding="utf-8")

    previous = None
    if args.compare:
        previous = json.loads((EVAL_DIR / "results" / f"{args.compare}.json").read_text(encoding="utf-8"))["summary"]
    print_summary(summary, previous)
    known = [r["id"] for r in records if r["known_baseline_failure"]]
    print(f"\n{len(records)} cases, {llm.calls} LLM generate() calls, {report['elapsed_s']}s -> {out}")
    print(f"tokens: {report['usage']}; tool router time: {report['tool_router_s']}s")
    if known:
        print(f"Known baseline failures included (not hidden): {', '.join(known)}")
    print(warning or f"fingerprint OK ({len(fp['cases'])} cases), served models: {report['served_models']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
