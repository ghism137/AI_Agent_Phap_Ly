"""Phase 8 catalog: verified source hashes, allowlisted paths and offline title lookup."""
from __future__ import annotations

import hashlib
import json
import os
import re
import unicodedata
from functools import lru_cache
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CATALOG = ROOT / "be/config/phase8_forms.json"
RAW_ROOT = ROOT / "DATA/word"


def enabled() -> bool:
    return os.getenv("FORMS_PHASE8", "1") == "1"


def normalize(text: str) -> str:
    text = unicodedata.normalize("NFD", text.lower().replace("đ", "d"))
    return " ".join(re.findall(r"[a-z0-9]+", "".join(c for c in text if unicodedata.category(c) != "Mn")))


@lru_cache(maxsize=4)
def _load(path: str, stamp: int) -> tuple[dict, ...]:
    return tuple(json.loads(Path(path).read_text(encoding="utf-8"))["items"])


def records() -> tuple[dict, ...]:
    if not CATALOG.is_file():
        return ()
    return _load(str(CATALOG), CATALOG.stat().st_mtime_ns)


def get_record(form_id: str) -> dict:
    item = next((r for r in records() if r["id"] == form_id), None)
    if item is None:
        raise KeyError("Không có mẫu này trong catalog.")
    return item


def source_bytes(item: dict) -> tuple[Path, bytes]:
    path = (RAW_ROOT / item["path"]).resolve()
    if not path.is_relative_to(RAW_ROOT.resolve()) or path.suffix.lower() != ".docx":
        raise ValueError("Đường dẫn mẫu không hợp lệ.")
    if not path.is_file():
        raise FileNotFoundError("File mẫu gốc không còn tại vị trí đã đăng ký.")
    data = path.read_bytes()
    if hashlib.sha256(data).hexdigest() != item["sha256"]:
        raise ValueError("File mẫu đã thay đổi; cần đối chiếu và cập nhật catalog.")
    return path, data


def public(item: dict) -> dict:
    return {**{k: item[k] for k in ("id", "key", "title", "form_no", "doc", "doc_number", "kind", "sha256")},
            "source_kind": item.get("source_kind", "official")}


def by_key(key: str) -> list[dict]:
    return [r for r in records() if key in r["form_keys"]]


def search(question: str) -> list[tuple[dict, float]]:
    """Use curated, source-backed names; partial lexical matches never auto-open."""
    q = normalize(question)
    stop = set("toi muon xem noi dung toan bo cho xin mau bieu van ban giay cua ve viec mot nay giup".split())
    wanted = set(q.split()) - stop
    ranked = []
    for item in records():
        names = [item["title"], *item.get("aliases", [])]
        # Generic names ("ĐƠN ĐỀ NGHỊ", 3 words) appear in many requests: never an exact match.
        exact = any(normalize(name) in q for name in names if len(normalize(name)) > 10 and len(normalize(name).split()) >= 4)
        tokens = set(normalize(" ".join(names)).split()) - stop
        overlap = len(wanted & tokens)
        score = 1.0 if exact else overlap / max(len(wanted), 1) * 0.8
        if score >= 0.45 and overlap >= 2:
            ranked.append((item, score))
    return sorted(ranked, key=lambda pair: (-pair[1], pair[0]["id"]))[:6]
