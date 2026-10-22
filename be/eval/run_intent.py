"""Phase QU Q3: form-vs-law intent on the dev variants, golden_forms (in-sample), golden_forms_heldout (measure only)
and the 139 old law questions. Keywords alone vs the cascade. The LLM is called only for the grey zone.

Usage (in be/): python -m eval.run_intent --out NAME [--no-llm]
"""

from __future__ import annotations

import argparse
import json
import sys

from eval.run_eval import EVAL_DIR, CountingLLM
from eval.run_forms import OLD_SETS


def rows() -> list[tuple[str, str, bool, str]]:
    out = [("dev", c["id"], c["form"], c["question"])
           for c in json.loads((EVAL_DIR / "golden_query_variants.json").read_text(encoding="utf-8"))["cases"]]
    for name, label in (("golden_forms", "forms"), ("golden_forms_heldout", "forms_heldout")):
        out += [(label, c["id"], True, c["question"])
                for c in json.loads((EVAL_DIR / f"{name}.json").read_text(encoding="utf-8"))["cases"]]
    for name in OLD_SETS:
        for c in json.loads((EVAL_DIR / f"{name}.json").read_text(encoding="utf-8"))["cases"]:
            out.append(("old", f"{name}:{c['id']}", False, c["question"]))
    return out


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--out")
    ap.add_argument("--no-llm", action="store_true")
    args = ap.parse_args(argv)
    from embeddings.bge_m3 import BgeM3Embedder
    from forms.detect import is_form_question
    from query.intent import IntentClassifier
    llm = None
    if not args.no_llm:
        from llm.openai_compat import OpenAICompatClient
        llm = CountingLLM(OpenAICompatClient())
    clf = IntentClassifier(BgeM3Embedder(), llm)
    records = []
    for group, cid, form, q in rows():
        out = clf.classify(q)
        records.append({"group": group, "id": cid, "expected": form, "keywords": is_form_question(q), **out, "question": q})
    summary = {}
    for group in ("dev", "forms", "forms_heldout", "old"):
        rs = [r for r in records if r["group"] == group]
        summary[group] = {"n": len(rs), "keywords_correct": sum(r["keywords"] == r["expected"] for r in rs),
                          "cascade_correct": sum(r["form"] == r["expected"] for r in rs),
                          "by_llm": sum(r["by"] == "llm" for r in rs)}
    summary["llm_calls"] = getattr(llm, "calls", 0)
    summary["usage"] = getattr(getattr(llm, "llm", None), "usage", None)
    if args.out:
        (EVAL_DIR / "results" / f"{args.out}.json").write_text(
            json.dumps({"summary": summary, "records": records}, ensure_ascii=False, indent=1), encoding="utf-8")
    for r in records:
        if r["form"] != r["expected"] or r["by"] == "llm":
            print(f"{r['id']:<34} exp={r['expected']!s:<5} got={r['form']!s:<5} by={r['by']:<9} m={r['margin']} "
                  f"norm={r.get('normalized')!r}")
    print(json.dumps(summary, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
