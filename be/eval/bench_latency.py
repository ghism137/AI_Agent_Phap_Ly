"""Small, opt-in latency experiment. Run from be/; never modifies an index.

trace calls the configured LLM for one public sample question and its fingerprint.
sweep is offline from the LLM: compares rerank settings against indexed evidence.
Only this benchmark process is instrumented; production settings are unchanged.
"""

from __future__ import annotations

import argparse
import json
import os
import platform
import sys
import time
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path

QUESTION = "Thời gian thử việc tối đa theo luật là bao lâu và tiền lương thử việc được tính thế nào?"
ROOT = Path(__file__).resolve().parents[1]


def save(path: Path, report: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")


def timed(events: list, name: str, function, details=None):
    def call(*args, **kwargs):
        started = time.perf_counter()
        event = {"stage": name}
        if details:
            event.update(details(args, kwargs))
        try:
            return function(*args, **kwargs)
        except Exception as exc:
            event["error_type"] = type(exc).__name__
            raise
        finally:
            event["seconds"] = round(time.perf_counter() - started, 4)
            events.append(event)
            print(json.dumps(event, ensure_ascii=False), flush=True)
    return call


def llm_details(args, kwargs):
    props = kwargs["schema"].get("properties", {})
    kind = "answer" if "evidence" in props else "plan" if "steps" in props else "rewrite" if "standalone" in props else "tool"
    return {"kind": kind}


def compact(result: dict) -> dict:
    keys = ("status", "answer", "citations", "validation", "final_validation", "steps", "parts", "plan",
            "dropped_evidence", "pre_validation_answer", "context_chunk_ids", "tool_route")
    return {k: result[k] for k in keys if k in result}


def trace(args, report: dict) -> None:
    from api.main import get_pipeline, get_store
    from eval.checks import fingerprint

    started = time.perf_counter()
    runner = get_pipeline()
    p = runner.pipeline if hasattr(runner, "pipeline") else runner
    report["load_seconds"] = round(time.perf_counter() - started, 3)
    report["model"] = p.llm.model
    report["reranker_defaults"] = {k: getattr(p.retriever.reranker.model, k, None)
                                    for k in ("max_length", "batch_size", "query_max_length")}
    events, lookups = report["events"], report.setdefault("lookups", [])
    llm = p.llm
    llm.generate = timed(events, "llm", llm.generate, llm_details)
    report["phase"] = "fingerprint"
    save(args.out, report)
    report["fingerprint"] = fingerprint(llm)
    report["fingerprint_usage"] = dict(llm.usage)
    report["fingerprint_events"] = list(events)
    events.clear()
    embedder = p.retriever.retriever.embedder
    embedder.encode = timed(events, "embedding", embedder.encode, lambda a, k: {"texts": len(a[0])})
    client = get_store().client
    client.query_points = timed(events, "qdrant", client.query_points)
    reranker = p.retriever.reranker
    reranker.score = timed(events, "rerank", reranker.score, lambda a, k: {"candidates": len(a[1])})
    original_search = p.retriever.search

    def search(query, **filters):
        top20, top5 = original_search(query, **filters)
        lookups.append({"query": query, "filters": filters, "top20": top20, "top5": top5})
        return top20, top5

    p.retriever.search = search
    for name in ("answer_with_rag", "answer_with_tool"):
        original = getattr(p, name)

        def capture(*a, _name=name, _original=original, **kw):
            result = _original(*a, **kw)
            if result is not None:
                report.setdefault("parts", []).append({"kind": _name, "query": a[0], **compact(result)})
            save(args.out, report)
            return result

        setattr(p, name, capture)
    report["phase"] = "trace"
    save(args.out, report)
    started = time.perf_counter()
    try:
        if args.merged:
            from rag.reflection import reflect_route
            import rag.pipeline as pipeline_module
            report["experiment"] = "Single RAG lookup; direct FP32 rerank, batch 4; forbid invented numeric examples."
            reranker.score = timed(events, "rerank_direct", lambda q, cs: direct_scores(
                reranker.model, q, [{"content": c} for c in cs], 512, 4))
            route = reflect_route(p.router.route(QUESTION))
            original_instruction = pipeline_module.SYSTEM_INSTRUCTION
            pipeline_module.SYSTEM_INSTRUCTION += ("\nCâu hỏi này chỉ hỏi quy định chung. Không đưa ví dụ với số liệu tự đặt, "
                                                   "không tự chọn mức lương, không tự tính số tiền; chỉ nêu tỷ lệ có trong context.")
            try:
                report["result"] = compact(p.answer_with_rag(QUESTION, QUESTION, [], {"query": QUESTION}, route))
            finally:
                pipeline_module.SYSTEM_INSTRUCTION = original_instruction
        else:
            for kind, data in runner.stream(QUESTION):
                if kind == "step":
                    print(json.dumps({"agent": data}, ensure_ascii=False), flush=True)
                else:
                    report["result"] = compact(data)
    finally:
        report["total_seconds"] = round(time.perf_counter() - started, 3)
        report["usage"] = dict(llm.usage)
        report["served_models"] = sorted(llm.served_models)
        totals = defaultdict(float)
        for event in events:
            totals[event["stage"]] += event["seconds"]
        report["stage_seconds"] = dict(totals)
        save(args.out, report)
        llm.close()
        client.close()


def retrieval_cases():
    cases = [
        {"id": "probation_time", "question": "Thời gian thử việc tối đa theo luật là bao lâu?",
         "expect": {"doc_hint": "VBPLHN2026", "articles": ["Điều 25"]}},
        {"id": "probation_salary", "question": "Tiền lương thử việc được tính thế nào?",
         "expect": {"doc_hint": "VBPLHN2026", "articles": ["Điều 26"]}},
        {"id": "probation_combined", "question": QUESTION,
         "expect": {"doc_hint": "VBPLHN2026", "articles": ["Điều 25", "Điều 26"]}},
    ]
    return cases


def evidence_hit(rows, expect):
    found = {r["metadata"].get("article") for r in rows
             if expect["doc_hint"] in str(r["metadata"].get("doc_name"))}
    return sorted(set(expect["articles"]) & found)


def direct_scores(reranker, query, rows, length, batch_size):
    """Same encoder/token preparation, without the library's duplicate batch-size probe forward."""
    import torch
    from FlagEmbedding.utils.tokenizer_compat import pad_with_compat, prepare_for_model_compat

    tokenizer = reranker.tokenizer
    queries = tokenizer([query] * len(rows), add_special_tokens=False, max_length=length * 3 // 4,
                        truncation=True)["input_ids"]
    passages = tokenizer([r["content"] for r in rows], add_special_tokens=False, max_length=length,
                         truncation=True)["input_ids"]
    inputs = [prepare_for_model_compat(tokenizer, q, d, truncation="only_second", max_length=length, padding=False)
              for q, d in zip(queries, passages)]
    order = sorted(range(len(inputs)), key=lambda i: -len(inputs[i]["input_ids"]))
    scores = [0.0] * len(inputs)
    reranker.model.to("cpu").eval()
    with torch.inference_mode():
        for start in range(0, len(order), batch_size):
            indices = order[start:start + batch_size]
            batch = pad_with_compat(tokenizer, [inputs[i] for i in indices], padding=True, return_tensors="pt")
            values = reranker.model(**batch, return_dict=True).logits.view(-1).float().sigmoid().tolist()
            for index, value in zip(indices, values):
                scores[index] = value
    return scores


def sweep(args, report: dict) -> None:
    import torch
    from embeddings.bge_m3 import BgeM3Embedder
    from embeddings.bge_reranker import CrossEncoderReranker
    from retrieval.qdrant_store import QdrantStore
    from retrieval.retriever import Retriever

    torch.set_num_threads(args.threads)
    started = time.perf_counter()
    cache = json.loads(args.candidates_from.read_text(encoding="utf-8")) if args.candidates_from else None
    embedder = None if cache else BgeM3Embedder()
    reranker, store = CrossEncoderReranker(), QdrantStore()
    report["load_seconds"] = round(time.perf_counter() - started, 3)
    retriever = Retriever(embedder, store) if embedder else None
    report["candidates_from"] = str(args.candidates_from) if cache else None
    prepared = []
    cases = [c for c in retrieval_cases() if not args.case_ids or c["id"] in args.case_ids.split(",")]
    for case in cases:
        t = time.perf_counter()
        # The observed production route for this question has no domain filter.
        if cache:
            rows = next(x["top20"] for x in cache["lookups"] if x["query"] == case["question"])
        else:
            rows = retriever.search(case["question"])
        prepared.append((case, rows))
        report.setdefault("candidate_search", []).append({"id": case["id"], "seconds": round(time.perf_counter() - t, 3),
                                                          "hit20": evidence_hit(rows, case["expect"])})
    report["rows"] = []
    baseline_ids = {}
    baseline_scores = {}
    forwards = []
    model = reranker.model.model
    model.forward = timed(forwards, "model_forward", model.forward,
                          lambda a, k: {"batch": int(k["input_ids"].shape[0]), "tokens": int(k["input_ids"].shape[1])})
    for config in args.configs.split(","):
        fields = config.split(":")
        count, length, threads, batch_size = (int(v) for v in fields[:4])
        engine = fields[4] if len(fields) > 4 else "upstream"
        torch.set_num_threads(threads)
        # Warm the same execution path; first-use overhead is not part of a comparison.
        reranker.model.compute_score([["warmup", "warmup"]], max_length=length, batch_size=count, normalize=True)
        for case, all_rows in prepared:
            rows = all_rows[:count]
            forwards.clear()
            started = time.perf_counter()
            if engine == "direct":
                scores = direct_scores(reranker.model, case["question"], rows, length, batch_size)
            else:
                scores = reranker.model.compute_score([(case["question"], r["content"]) for r in rows],
                                                      max_length=length, batch_size=batch_size, normalize=True)
            seconds = time.perf_counter() - started
            scores = [scores] if isinstance(scores, (int, float)) else scores
            by_id = {r["chunk_id"]: float(s) for r, s in zip(rows, scores)}
            baseline_scores.setdefault(case["id"], by_id)
            score_delta = max(abs(s - baseline_scores[case["id"]][cid]) for cid, s in by_id.items())
            ranked = sorted(zip(rows, scores), key=lambda v: -v[1])[:5]
            top5 = [r for r, _ in ranked]
            ids = {r["chunk_id"] for r in top5}
            baseline_ids.setdefault(case["id"], ids)
            row = {"case": case["id"], "config": config, "seconds": round(seconds, 3),
                   "forward_passes": len(forwards), "forward_batches": [f["batch"] for f in forwards],
                   "max_score_delta_from_baseline": score_delta,
                   "expected_articles": case["expect"]["articles"], "hit5": evidence_hit(top5, case["expect"]),
                   "overlap_baseline_top5": len(ids & baseline_ids[case["id"]]),
                   "top5": [{"chunk_id": r["chunk_id"], "article": r["metadata"].get("article"),
                             "doc_name": r["metadata"].get("doc_name"), "score": float(s)} for r, s in ranked]}
            report["rows"].append(row)
            save(args.out, report)
            print(json.dumps(row, ensure_ascii=False), flush=True)
    store.client.close()


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("phase", choices=("trace", "sweep"))
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--threads", type=int, default=8)
    ap.add_argument("--configs", default="20:512:8:128:upstream,20:512:8:20:direct,10:512:8:10:direct,20:256:8:20:direct")
    ap.add_argument("--note", default="")
    ap.add_argument("--merged", action="store_true", help="trace only: experimental single RAG lookup, no tool/planner")
    ap.add_argument("--case-ids", default="", help="sweep only: comma-separated retrieval case IDs")
    ap.add_argument("--candidates-from", type=Path, help="sweep only: reuse exact Top 20 from a trace JSON")
    args = ap.parse_args()
    if args.out.exists():
        ap.error("Choose a new output filename; existing measurements are never overwritten.")
    os.environ.setdefault("HF_HUB_OFFLINE", "1")
    os.environ.setdefault("HF_HUB_DISABLE_TELEMETRY", "1")
    import torch
    torch.set_num_threads(args.threads)
    report = {"phase": args.phase, "question": QUESTION, "events": [], "note": args.note,
              "created_utc": datetime.now(timezone.utc).isoformat(), "python": platform.python_version(),
              "torch": torch.__version__, "threads": torch.get_num_threads(), "cuda": torch.cuda.is_available(),
              "llm_calls_in_sweep": 0, "served_models": [],
              "fingerprint": {"not_run": "No LLM used in sweep; trace replaces this with the model fingerprint."}}
    save(args.out, report)
    try:
        (trace if args.phase == "trace" else sweep)(args, report)
        report["completed"] = True
    except Exception as exc:
        report["error_type"] = type(exc).__name__  # never persist a request, URL or secret-bearing exception
        raise
    finally:
        save(args.out, report)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
