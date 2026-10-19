"""Official document names (be/config/official_doc_names.json, D8): display names and a known-name check.

The validator of phase 3 will use is_known_name(); here it is only used to show names instead of file names.
"""

from __future__ import annotations

import json
import re
import unicodedata
from functools import lru_cache
from pathlib import Path

CONFIG = Path(__file__).resolve().parents[1] / "config" / "official_doc_names.json"


def normalize(name: str) -> str:
    """Case-, accent- and spacing-insensitive form: 'Nghị định 145/2020/NĐ-CP' == 'nghi dinh 145/2020/nd-cp'."""
    text = unicodedata.normalize("NFD", name or "").replace("đ", "d").replace("Đ", "D")
    text = "".join(ch for ch in text if unicodedata.category(ch) != "Mn")
    return re.sub(r"\s+", " ", text).strip(" .,;:").lower()


@lru_cache(maxsize=1)
def _documents() -> dict[str, dict]:
    return json.loads(CONFIG.read_text(encoding="utf-8"))["documents"]


def display_name(doc_name: str) -> str:
    """Short official name for a doc_name (file name) in the table; otherwise the doc_name itself."""
    return (_documents().get(doc_name) or {}).get("short_name") or doc_name


def is_known_name(name: str) -> bool:
    """True when the name is an official name, short name or alias in the table."""
    wanted = normalize(name)
    return bool(wanted) and any(wanted == normalize(n) for doc in _documents().values()
                                for n in (doc["official_name"], doc["short_name"], *doc["aliases"]))


def all_names() -> list[str]:
    """Every official name, short name and alias in the table (for substring checks by the validator)."""
    return [n for doc in _documents().values() for n in (doc["official_name"], doc["short_name"], *doc["aliases"])]
