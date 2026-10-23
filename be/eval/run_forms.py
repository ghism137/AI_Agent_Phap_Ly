"""Part I: measure golden_forms(.json|_heldout.json), and form_not_misused offline. Measurement only.

Usage (in be/): FORMS_ENABLED=1 python -m eval.run_forms --golden golden_forms.json --out NAME   (also golden_forms_phase8.json)
                python -m eval.run_forms --misused        (offline: old golden questions caught by the form keywords)
Checks per case (only those that apply to its kind): kind_correct, key_correct (named form, or one expected key in the top
3), notes_verbatim, fragment_warning_first (and never "toàn bộ"), no_guidance_said, docs_listed (number shared by
several documents), refusal_with_privacy, validator_ok.
"""

from __future__ import annotations

import argparse
import json
import sys
import time

from eval.run_eval import EVAL_DIR, CountingLLM

OLD_SETS = ("golden", "golden_followup", "golden_tools", "golden_heldout", "golden_heldout_validator",
            "golden_heldout_validator_v2", "golden_multistep", "golden_multistep_v2")
# Phase 8 answers the same intents in new shapes (24/10): a clear need opens the form ("document") instead of listing it,
# a named form opens as a reader, a number shared by documents is a list with buttons ("candidates"), a missing form says
# so without the law path ("form_not_found"). Expectations in the JSON files are unchanged; only these shapes are accepted.
STATUS = {"candidates": {"form_candidates", "form_document"}, "form": {"form_form", "form_document", "form_candidates"},
          "ambiguous": {"form_ambiguous", "form_candidates"}, "refused": {"form_refused"}, "annex": {"form_annex"},
          "document": {"form_document"}}
NO_GUIDANCE_P8 = "Mẫu không kèm hướng dẫn điền"
REFERENCE = "Mẫu tham khảo của bên thứ ba"


def misused() -> dict:
    from forms.detect import is_form_question
    caught, total = [], 0
    for name in OLD_SETS:
        for case in json.loads((EVAL_DIR / f"{name}.json").read_text(encoding="utf-8"))["cases"]:
            texts = [case["question"], *case.get("turns", []),
                     *(m["content"] for m in case.get("history", []) if m.get("role") == "user")]
            total += 1
            if any(is_form_question(t) for t in texts):
                caught.append(f"{name}:{case['id']}")
    return {"questions": total, "caught": caught, "form_not_misused": f"{total - len(caught)}/{total}"}


def checks(case: dict, result: dict) -> dict[str, bool]:
    from forms.answer import FRAGMENT, NO_GUIDANCE
    exp, answer, status = case["expect"], result.get("answer") or "", result.get("status")
    items = [i["key"] for i in (result.get("form") or {}).get("items", [])]
    steps = [(s["node"], s.get("detail", "")) for s in result.get("steps", [])]
    out = {"validator_ok": status != "validation_failed"}
    if exp["kind"] == "law":  # a law question: the form branch must never run
        out["kind_correct"] = "form_lookup" not in [node for node, _ in steps]
        return out
    if exp["kind"] == "not_found":
        out["kind_correct"] = status == "form_not_found" or (
            answer.startswith("Không tìm thấy") and ("form_lookup", "not_found → law path") in steps)
        return out
    out["kind_correct"] = status in STATUS[exp["kind"]]
    if exp["kind"] == "candidates":
        out["key_correct"] = any(k in items[:exp["top"]] for k in exp["form_keys"])
    if exp.get("form_key"):  # every item is that form (B2: its two sources may both be listed)
        out["key_correct"] = bool(items) and all(k.split("@")[0] == exp["form_key"] for k in items)
    if exp.get("notes"):  # the form's own note, verbatim (Part I quotes it, the Phase 8 guide lists it)
        out["notes_verbatim"] = all(n["text"] in answer for n in exp["notes"])
    shown = (result.get("form") or {}).get("items", [])
    if exp.get("fragment_warning") and (not shown or any(i.get("fragment", True) for i in shown)):
        out["fragment_warning_first"] = answer.startswith(FRAGMENT) and "toàn bộ các mục" not in answer
    elif exp.get("fragment_warning"):  # Phase 8 shows the verified full Word file: "cắt mảnh" would now be false
        out["fragment_replaced_by_full_docx"] = "toàn bộ các mục" not in answer
    if exp.get("no_guidance"):
        out["no_guidance_said"] = NO_GUIDANCE in answer or NO_GUIDANCE_P8 in answer
    if exp.get("docs"):
        out["docs_listed"] = all(d in answer for d in exp["docs"])
    if exp["kind"] == "refused":
        out["refusal_with_privacy"] = "thông tin cá nhân" in answer
    if exp.get("reference"):  # a third-party template is always labelled as such
        out["reference_labelled"] = REFERENCE in answer
    if exp.get("says"):  # phrases the guide must show (recipient, a field), copied from the form
        out["guide_content"] = all(s in answer for s in exp["says"])
    return out


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--golden", default="golden_forms.json")
    ap.add_argument("--out")
    ap.add_argument("--misused", action="store_true")
    args = ap.parse_args(argv)
    if args.misused:
        print(json.dumps(misused(), ensure_ascii=False, indent=1))
        return 0
    cases = json.loads((EVAL_DIR / args.golden).read_text(encoding="utf-8"))["cases"]
    from api.main import get_pipeline
    from eval.checks import fingerprint, preflight
    preflight()
    runner = get_pipeline()
    if getattr(runner.pipeline if hasattr(runner, "pipeline") else runner, "forms", None) is None:
        print("FORMS_ENABLED is not 1 or the form index did not load: nothing to measure.")
        return 2
    llm = CountingLLM(runner.llm)
    runner.llm = llm
    fp = fingerprint(llm)
    started, records = time.perf_counter(), []
    for case in cases:
        t, calls = time.perf_counter(), llm.calls
        result = runner.answer(case["question"])
        rec = {"id": case["id"], "kind": case["expect"]["kind"], "status": result.get("status"),
               "checks": checks(case, result), "answer": result.get("answer"), "form": result.get("form"),
               "steps": result.get("steps"), "llm_calls": llm.calls - calls, "latency_s": round(time.perf_counter() - t, 1)}
        records.append(rec)
        bad = [k for k, v in rec["checks"].items() if not v]
        print(f"{case['id']:<5} {rec['kind']:<10} {rec['status']:<18} {rec['latency_s']:>6}s {'OK' if not bad else 'FAIL ' + ','.join(bad)}",
              flush=True)
    keys = sorted({k for r in records for k in r["checks"]})
    summary = {k: f"{sum(r['checks'][k] for r in records if k in r['checks'])}/{sum(k in r['checks'] for r in records)}" for k in keys}
    report = {"name": args.out, "golden": args.golden, "fingerprint_ok": fp["ok"], "model": llm.llm.model,
              "served_models": sorted(getattr(llm.llm, "served_models", [])), "llm_calls": llm.calls,
              "usage": getattr(llm.llm, "usage", None), "elapsed_s": round(time.perf_counter() - started, 1),
              "summary": summary, "records": records}
    if args.out:
        (EVAL_DIR / "results" / f"{args.out}.json").write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps(summary, ensure_ascii=False), f"| {llm.calls} LLM calls, {report['elapsed_s']}s, tokens {report['usage']}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
