"""Phase QU: retrieval-only coverage — is the expected Điều among the top 20 (before rerank) / top 5 (after)? No LLM
unless --mode qu_mq (Q5 writes query variants). Measurement only; never tune on the held-out sets.

Usage (in be/): python -m eval.run_retrieval --mode base --out NAME      (base | qu | qu_mq)
                [--cases traps]   HYBRID_ENABLED=1 for hybrid search (dense + sparse, RRF)
Cases: lookup questions with expect.articles in golden, golden_heldout, golden_heldout_validator(_v2) (45). Follow-ups
are left out: their query depends on the LLM rewrite of the history. --cases traps: golden_retrieval_traps.json (dev).
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
import time

from eval.run_eval import EVAL_DIR

SETS = ("golden", "golden_heldout", "golden_heldout_validator", "golden_heldout_validator_v2")


def cases(which: str = "golden") -> list[dict]:
    out = []
    for name in (("golden_retrieval_traps",) if which == "traps" else SETS):
        for c in json.loads((EVAL_DIR / f"{name}.json").read_text(encoding="utf-8"))["cases"]:
            if c["expect"].get("articles") and not c["expect"].get("tool"):
                out.append({"set": name, "id": c["id"], "question": c["question"], **c["expect"]})
    return out


def _article(item: dict) -> str:
    return re.sub(r"\s+", " ", str(item["metadata"].get("article") or "")).strip()


def hit(items: list[dict], case: dict) -> list[str]:
    """Expected Điều found among items, in the hinted document."""
    hint = case.get("doc_hint") or ""
    found = {_article(i) for i in items if hint in str(i["metadata"].get("source_file") or i["metadata"].get("doc_name"))}
    return [a for a in case["articles"] if a in found]


def build(mode: str):
    from api.main import get_store
    from embeddings.bge_m3 import BgeM3Embedder
    from embeddings.bge_reranker import CrossEncoderReranker
    from retrieval.hybrid import HybridRetriever
    from retrieval.retriever import RerankingRetriever
    embedder = BgeM3Embedder()
    base = RerankingRetriever(HybridRetriever(embedder, get_store()), CrossEncoderReranker())  # HYBRID_ENABLED decides
    if mode == "base":
        return base, None
    from query.retriever import UnderstandingRetriever
    llm = None
    if mode == "qu_mq":
        from llm.openai_compat import OpenAICompatClient
        from eval.run_eval import CountingLLM
        llm = CountingLLM(OpenAICompatClient())
    return UnderstandingRetriever(base, get_store(), get_store().articles_by_doc(), llm=llm), llm


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--mode", choices=("base", "qu", "qu_mq"), default="base")
    ap.add_argument("--out")
    ap.add_argument("--cases", choices=("golden", "traps"), default="golden")
    args = ap.parse_args(argv)
    retriever, llm = build(args.mode)
    records, started = [], time.perf_counter()
    all_cases = cases(args.cases)
    for case in all_cases:
        t = time.perf_counter()
        top_20, top_5 = retriever.search(case["question"])
        rec = {"set": case["set"], "id": case["id"], "expected": case["articles"], "hit20": hit(top_20, case),
               "hit5": hit(top_5, case), "hit1": bool(hit(top_5[:1], case)),  # the best chunk is an expected Điều
               "top5": [f"{i['metadata'].get('doc_name')} {_article(i)}" for i in top_5],
               "route": getattr(retriever, "last_route", "dense"), "latency_s": round(time.perf_counter() - t, 1)}
        records.append(rec)
        print(f"{case['id']:<5} @20 {len(rec['hit20'])}/{len(case['articles'])} @5 {len(rec['hit5'])}/{len(case['articles'])}"
              f" {rec['route']:<8} {rec['latency_s']:>6}s", flush=True)
    summary = {"cases": len(records),
               "any_hit@20": sum(bool(r["hit20"]) for r in records), "any_hit@5": sum(bool(r["hit5"]) for r in records),
               "all_hit@5": sum(len(r["hit5"]) == len(r["expected"]) for r in records),
               "hit@1": sum(r["hit1"] for r in records), "hybrid": os.getenv("HYBRID_ENABLED", "0") == "1",
               "elapsed_s": round(time.perf_counter() - started, 1),
               "llm_calls": getattr(llm, "calls", 0), "usage": getattr(getattr(llm, "llm", None), "usage", None)}
    for name in sorted({r["set"] for r in records}):
        rs = [r for r in records if r["set"] == name]
        summary[name] = f"@20 {sum(bool(r['hit20']) for r in rs)}/{len(rs)}, @5 {sum(bool(r['hit5']) for r in rs)}/{len(rs)}"
    if args.out:
        (EVAL_DIR / "results" / f"{args.out}.json").write_text(
            json.dumps({"mode": args.mode, "summary": summary, "records": records}, ensure_ascii=False, indent=1),
            encoding="utf-8")
    print(json.dumps(summary, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
