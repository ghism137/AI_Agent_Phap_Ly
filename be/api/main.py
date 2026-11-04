"""FastAPI backend for the web UI: /api/health, /api/index-info, /api/chat, /api/chat/stream (SSE)."""

from __future__ import annotations

import inspect
import json
import logging
import os
import queue
import threading
from collections.abc import AsyncIterator, Iterator
from contextlib import asynccontextmanager
from typing import Any, Literal

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from pydantic import BaseModel

from legal_tools.specs import tool_specs
from retrieval.qdrant_store import QdrantStore  # also loads .env
from api.forms import router as forms_router

logger = logging.getLogger("api")
COLLECTION = os.getenv("QDRANT_COLLECTION", "legal_chunks")
EMBEDDING_MODEL = "BAAI/bge-m3"
RERANK_MODEL = "BAAI/bge-reranker-v2-m3"


@asynccontextmanager
async def _lifespan(_app: FastAPI) -> AsyncIterator[None]:
    if os.getenv("PRELOAD_MODELS", "0") == "1":  # load models at startup (background), not on the first question
        threading.Thread(target=_preload, name="preload", daemon=True).start()
    yield


app = FastAPI(title="Legal AI API", lifespan=_lifespan)
app.include_router(forms_router)
app.add_middleware(
    CORSMiddleware,
    allow_origins=os.getenv("CORS_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173").split(","),
    allow_methods=["*"],
    allow_headers=["*"],
    expose_headers=["Content-Disposition"],
)

_lock = threading.RLock()  # models are not shown to be thread-safe: one chat at a time
_state: dict[str, Any] = {}


class ChatRequest(BaseModel):
    message: str
    history: list[dict[str, Any]] = []  # sanitised by rag.reflection.clean_history; never logged
    thread_id: str | None = None  # conversation id; with the graph (default) an answer to an ask-back resumes this thread
    model: Literal["sol", "groq"] = "sol"  # main model, or Groq gpt-oss as the owner's fallback (picked in the UI)


def _error(status: int, message: str) -> HTTPException:
    return HTTPException(status_code=status, detail={"message": message})


def get_store() -> QdrantStore:
    with _lock:
        if "store" not in _state:
            _state["store"] = QdrantStore(collection_name=COLLECTION)
        return _state["store"]


def get_pipeline() -> Any:
    """Load the heavy models on first use so importing the app never needs Qdrant or Groq."""
    with _lock:
        if "pipeline" not in _state:
            from embeddings.bge_m3 import BgeM3Embedder
            from embeddings.bge_reranker import CrossEncoderReranker
            from llm.openai_compat import OpenAICompatClient
            from rag.pipeline import RagPipeline
            from retrieval.retriever import RerankingRetriever
            from router.semantic_router import SemanticRouter
            from router.tool_router import route_tool

            llm = OpenAICompatClient()  # fail on a missing key before loading models
            embedder = BgeM3Embedder()
            reranker = CrossEncoderReranker()
            from retrieval.hybrid import HybridRetriever  # dense only while HYBRID_ENABLED=0 (same as Retriever)
            retriever = RerankingRetriever(HybridRetriever(embedder, get_store()), reranker)
            from query.retriever import UnderstandingRetriever  # Phase QU; passes through while QU_ENABLED=0
            retriever = UnderstandingRetriever(retriever, get_store(), None)
            pipeline = RagPipeline(SemanticRouter(embedder), retriever, llm, tool_router=route_tool)
            retriever.owner = pipeline  # reads pipeline.llm / pipeline.articles at call time
            try:  # Điều numbers per document, for questions naming a Điều that does not exist
                pipeline.articles = get_store().articles_by_doc()
            except Exception as exc:  # the check is skipped, chat still works
                logger.warning("article list unavailable: %s", type(exc).__name__)
            from agent.graph import forms_enabled
            if forms_enabled():  # Part I: blank forms in their own collection, same embedder and reranker
                try:
                    from forms.lookup import FormIndex
                    pipeline.forms = FormIndex(QdrantStore(collection_name="legal_forms").client, embedder, reranker)
                except Exception as exc:  # no form index: form questions say so and take the law path
                    logger.warning("form index unavailable: %s", type(exc).__name__)
            if os.getenv("USE_GRAPH", "1") == "1":  # LangGraph agent by default (D28); USE_GRAPH=0 = single-step pipeline
                from agent.graph import AgentRunner
                pipeline = AgentRunner(pipeline)
            _state["pipeline"] = pipeline
        return _state["pipeline"]


def _preload() -> None:
    try:
        get_pipeline()
        logger.info("models preloaded")
    except Exception as exc:  # the first question loads them again and reports the error
        logger.warning("preload failed: %s", type(exc).__name__)


def to_sources(citations: list[dict[str, Any]]) -> list[dict[str, str]]:
    """Map pipeline citations (validated verbatim quotes) to the FE source shape."""
    return [
        {
            "doc_title": c.get("doc_title") or c["doc_name"],
            "article": c["article"],
            "clause": " ".join(str(c[k]) for k in ("clause", "point") if c.get(k)),
            "text": c["quote"],
        }
        for c in citations
    ]


def to_response(result: dict[str, Any]) -> dict[str, Any]:
    """One body for /api/chat and the SSE `done` event; old fields unchanged, Part E fields added (E1, E3)."""
    return {"answer": result["answer"], "sources": to_sources(result.get("citations", [])),
            "status": result.get("status"), "steps": result.get("steps", []), "thread_id": result.get("thread_id"),
            "waiting_for_user": result.get("waiting_for_user", False), "tool": _tool_view(result.get("tool_call")),
            "missing_fields": _missing_fields(result), "decline_reason": result.get("decline_reason"),
            "model": result.get("model"), "form": result.get("form")}


def _tool_view(call: dict[str, Any] | None) -> dict[str, Any] | None:
    """Parameters used and legal bases of a rule result, labelled from legal_tools.specs (written by code, not LLM)."""
    if not call:
        return None
    params = tool_specs().get(call["name"], {}).get("params", {})

    def shown(name: str, value: Any) -> Any:  # choice codes and flags in the user's words, not "public_holiday"/False
        value = value.get("text") if isinstance(value, dict) else value
        if isinstance(value, bool):
            return "Có" if value else "Không"
        return (params.get(name, {}).get("choices") or {}).get(value, value)

    inputs = [{"name": k, "label": params.get(k, {}).get("ask", k), "value": shown(k, v)}
              for k, v in (call.get("inputs") or {}).items() if params.get(k, {}).get("kind") != "config"]
    bases = [*((call.get("output") or {}).get("legal_bases") or []), *(call.get("extra_bases") or [])]
    return {"name": call["name"], "description": tool_specs().get(call["name"], {}).get("description", call["name"]),
            "inputs": [i for i in inputs if i["value"] not in (None, "")],
            "bases": [{k: b.get(k) for k in ("document", "article", "clause")} for b in bases]}


def _missing_fields(result: dict[str, Any]) -> list[dict[str, Any]]:
    """Form fields for the facts an ask-back needs: the question and, for choices, the allowed labels."""
    if result.get("status") != "need_more_info" or not result.get("tool_call"):
        return []
    params = tool_specs().get(result["tool_call"]["name"], {}).get("params", {})
    fields = []
    for name in result.get("missing") or []:
        spec = params.get(name, {})
        choices = [{"value": k, "label": v} for k, v in (spec.get("choices") or {}).items()]
        if spec.get("kind") == "flag":
            choices = [{"value": "yes", "label": "Có"}, {"value": "no", "label": "Không"}]
        fields.append({"name": name, "kind": spec.get("kind"), "ask": spec.get("ask", name), "choices": choices})
    return fields


@app.get("/api/health")
def health() -> dict[str, Any]:
    checks = {"qdrant": False, "collection": False}
    try:
        checks["qdrant"] = True
        checks["collection"] = get_store().client.collection_exists(COLLECTION)
    except Exception as exc:  # health must report, not raise
        logger.warning("health check failed: %s", exc)
        checks["qdrant"] = False
    ok = all(checks.values())
    body = {"status": "ok" if ok else "error", "service": "legal-rag", "checks": checks,
            "message": "Hệ thống sẵn sàng" if ok else "Qdrant hoặc collection chưa sẵn sàng"}
    if not ok:
        raise HTTPException(status_code=503, detail=body)
    return body


@app.get("/api/index-info")
def index_info() -> dict[str, Any]:
    try:
        info = get_store().client.get_collection(COLLECTION)
    except Exception as exc:
        logger.warning("index-info failed: %s", exc)
        raise _error(503, "Không đọc được thông tin collection Qdrant.") from None
    vectors = info.config.params.vectors
    return {
        "status": "ready",
        "corpus_name": f"Qdrant collection {COLLECTION}",
        "chunk_count": info.points_count,
        "article_count": "—",  # not stored in Qdrant; shown as a dash instead of a made-up number
        "embedding_dimension": vectors.size,
        "distance_metric": str(getattr(vectors.distance, "value", vectors.distance)).lower(),
        "embedding_model": EMBEDDING_MODEL,
        "rerank_model": RERANK_MODEL,
        "generator_model": os.getenv("MODEL", "unknown"),
        "retrieval_accuracy": "Chưa đánh giá",
    }


def _status_for(exc: Exception) -> tuple[int, str]:
    if isinstance(exc, ValueError):  # empty question, missing .env / API key
        return 400, str(exc)
    if isinstance(exc, RuntimeError):  # LLM request failed
        return 502, str(exc)
    logger.exception("chat failed")
    return 503, "Dịch vụ truy hồi chưa sẵn sàng (kiểm tra Qdrant và model)."


def _use_model(runner: Any, name: str) -> str:
    """Point the pipeline at the chosen LLM (under _lock: one chat at a time). Never switches on its own: a failing
    main model is reported to the user, who may pick the fallback."""
    if not hasattr(runner, "main_llm"):
        runner.main_llm = runner.llm
    if name == "groq" and "groq" not in _state:
        from llm.groq import GroqClient
        _state["groq"] = GroqClient()  # ValueError (-> 400) when GROQ_API_KEY is missing
    runner.llm = _state["groq"] if name == "groq" else runner.main_llm
    return str(getattr(runner.llm, "model", name))


def _run(runner: Any, req: ChatRequest) -> dict[str, Any]:
    model = _use_model(runner, req.model)
    extra = {"thread_id": req.thread_id} if "thread_id" in inspect.signature(runner.answer).parameters else {}
    return {**runner.answer(req.message, history=req.history, **extra), "model": model}


@app.post("/api/chat")
def chat(req: ChatRequest) -> dict[str, Any]:
    try:
        with _lock:
            result = _run(get_pipeline(), req)
    except Exception as exc:
        raise _error(*_status_for(exc)) from None
    return to_response(result)


@app.post("/api/chat/stream")
def chat_stream(req: ChatRequest) -> StreamingResponse:
    """SSE (Part E2): `step` events while the agent works, then `done` (same body as /api/chat) or `error`.
    The graph runs in its own thread (one chat at a time, as /api/chat); a client that disconnects stops reading
    only, the answer still finishes. ": ping" comments keep the connection alive during ~100 s lookups."""
    events: queue.Queue = queue.Queue()

    def work() -> None:
        try:
            with _lock:
                runner = get_pipeline()
                if hasattr(runner, "stream"):
                    model = _use_model(runner, req.model)
                    for kind, data in runner.stream(req.message, history=req.history, thread_id=req.thread_id):
                        events.put((kind, to_response({**data, "model": model}) if kind == "done" else data))
                else:  # USE_GRAPH=0: the single-step pipeline has no steps to stream
                    events.put(("done", to_response(_run(runner, req))))
        except Exception as exc:
            status, message = _status_for(exc)
            events.put(("error", {"status": status, "message": message}))

    def body() -> Iterator[str]:
        threading.Thread(target=work, daemon=True).start()
        while True:
            try:
                kind, data = events.get(timeout=15)
            except queue.Empty:
                yield ": ping\n\n"
                continue
            yield f"event: {kind}\ndata: {json.dumps(data, ensure_ascii=False)}\n\n"
            if kind in ("done", "error"):
                return

    return StreamingResponse(body(), media_type="text/event-stream", headers={"Cache-Control": "no-cache"})
