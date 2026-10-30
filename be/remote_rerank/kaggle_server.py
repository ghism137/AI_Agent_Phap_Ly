# Remote rerank server for a Kaggle GPU notebook (same model and settings as be/embeddings/bge_reranker.py).
# Kaggle cells are separated by "# %% Cell N"; kaggle_server.ipynb holds the same three cells. Steps: docs/run.md.

# %% Cell 1 — install
# !pip install -q FlagEmbedding fastapi uvicorn
# !wget -q https://github.com/cloudflare/cloudflared/releases/latest/download/cloudflared-linux-amd64 -O cloudflared
# !chmod +x cloudflared

# %% Cell 2 — server
import logging
import threading
import time

from fastapi import FastAPI, Header, HTTPException
from FlagEmbedding import FlagReranker
from kaggle_secrets import UserSecretsClient
from pydantic import BaseModel

TOKEN = UserSecretsClient().get_secret("RERANK_TOKEN")
assert TOKEN, "Add the Kaggle Secret RERANK_TOKEN first (Add-ons -> Secrets)."
MODEL_NAME = "BAAI/bge-reranker-v2-m3"
MAX_ITEMS, MAX_CHARS = 64, 8000
# Same as the backend: normalize=True at construction, max_length left at the library default (512).
model = FlagReranker(MODEL_NAME, use_fp16=True, normalize=True)
model.compute_score([("khởi động", "khởi động GPU")])  # warm-up: the first GPU call is slow (backend timed out on it)
gpu_lock = threading.Lock()
log = logging.getLogger("rerank")
app = FastAPI()


class ScoreRequest(BaseModel):
    query: str
    contents: list[str]


@app.get("/health")
def health():
    return {"ok": True, "model": MODEL_NAME, "fp16": True}


@app.post("/score")
def score(req: ScoreRequest, authorization: str = Header("")):
    if authorization != f"Bearer {TOKEN}":
        raise HTTPException(401, "unauthorized")
    if not req.contents:
        return {"scores": []}
    if len(req.contents) > MAX_ITEMS or len(req.query) > MAX_CHARS or any(len(c) > MAX_CHARS for c in req.contents):
        raise HTTPException(413, "too large")
    started = time.perf_counter()
    with gpu_lock:
        scores = model.compute_score([(req.query, c) for c in req.contents])
    scores = [float(scores)] if isinstance(scores, (float, int)) else [float(s) for s in scores]
    log.warning("scored %d items in %.2f s", len(scores), time.perf_counter() - started)  # never the texts
    return {"scores": scores}


# %% Cell 3 — run the server and open a public tunnel (keep this cell running)
import re
import subprocess

import uvicorn

threading.Thread(target=uvicorn.run, args=(app,), kwargs={"host": "0.0.0.0", "port": 8000}, daemon=True).start()
tunnel = subprocess.Popen(["./cloudflared", "tunnel", "--url", "http://localhost:8000"],
                          stderr=subprocess.PIPE, text=True)
for line in tunnel.stderr:
    found = re.search(r"https://[a-z0-9-]+\.trycloudflare\.com", line)
    if found:
        print("RERANK_URL =", found.group(0), flush=True)
        break
for line in tunnel.stderr:  # keep reading so the tunnel never blocks on a full pipe
    pass
