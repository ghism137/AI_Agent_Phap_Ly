"""Checks before an answer is sent (phase 3). Rule-based only; a failed check never rewrites the LLM's words.

On failure the answer becomes "chưa đủ căn cứ" plus the valid citations (decision D20, option c).
"""

from __future__ import annotations

import json
import re
import unicodedata
from typing import Any

from rag.doc_names import all_names, mentioned_docs, normalize
from validator.numbers import all_numbers, quantities, references

DOC_TYPES = ("văn bản hợp nhất", "thông tư liên tịch", "bộ luật", "nghị định", "nghị quyết", "thông tư", "quyết định",
             "luật")
STOP = {"quy", "thì", "là", "có", "được", "về", "cho", "tại", "theo", "của", "và", "khi", "nếu", "phải", "không",
        "này", "đó", "để", "với", "các", "những", "đã", "sẽ", "trong", "nêu"}
FAILED = "Chưa đủ căn cứ trong dữ liệu đã truy xuất để khẳng định câu trả lời này"


def doc_mentions(text: str) -> list[str]:
    """Document references that carry a number ('Bộ luật Lao động 2019', 'Nghị định 52/2026/NĐ-CP')."""
    words, found, i = text.split(), [], 0
    while i < len(words):
        lowered = " ".join(w.lower() for w in words[i:i + 4])
        kind = next((k for k in DOC_TYPES if lowered.startswith(k)), None)
        if not kind:
            i += 1
            continue
        start, j = i, i + len(kind.split())
        while j < len(words) and j < start + 9 and words[j].lower().strip(".,;:()") not in STOP:
            if words[j - 1].endswith((".", ";", ":", "?", "!")) or words[j] in ("-", "–"):
                break  # a sentence ended: "Bộ luật Hình sự. - Người dưới 14" is not one name
            if re.search(r"\d", words[j]):
                found.append(" ".join(words[start:j + 1]).strip(".,;:()\"'"))
                break
            j += 1
        i = j if j > i else i + 1
    return found


def _known(mention: str, corpus: str) -> bool:
    name = re.sub(r"\bnam (\d{4})\b", r"\1", normalize(mention))  # "Bộ luật Lao động năm 2019" == "... 2019"
    return any(name in normalize(n) for n in all_names()) or name in corpus or normalize(mention) in corpus


def check(text: str, corpus_texts: list[str]) -> dict[str, Any]:
    """Numbers, document names and Điều/Khoản numbers in `text` must be backed by the corpus."""
    corpus = normalize(" ".join(corpus_texts))
    problems = []
    mentions = doc_mentions(text)
    for mention in mentions:
        if not _known(mention, corpus):
            problems.append({"type": "doc_name", "value": mention})
    for mention in mentions:  # their numbers (years, document numbers) were checked as names
        text = text.replace(mention, " ")
    cited = references(" ".join(corpus_texts), expand=True)  # lists and ranges too: "các điều 123, 173" (FU03)
    for kind, number in sorted(references(text)):
        if kind in ("điều", "khoản") and (kind, number) not in cited:
            problems.append({"type": "article" if kind == "điều" else "clause", "value": f"{kind.capitalize()} {number}"})
    # Letters outside the Latin script (Cyrillic, CJK...) are model glitches, never Vietnamese legal text (FU03 "конкрет").
    foreign = {ch for ch in text if ch.isalpha() and not unicodedata.name(ch, "").startswith("LATIN")}
    if foreign:
        problems.append({"type": "script", "value": "".join(sorted(foreign))})
    allowed = all_numbers(" ".join(corpus_texts))
    for readings in quantities(text):
        if not readings & allowed:
            problems.append({"type": "number", "value": min(readings, key=len)})
    return {"ok": not problems, "problems": problems}


def describe(problems: list[dict]) -> str:
    """What kind of thing is missing, never the blocked value itself: a blocked number must not reach the user
    (Part C fix a, case D01). The values stay in result["validation"]["problems"] for the trace."""
    labels = {"number": "có con số không tìm thấy trong căn cứ", "doc_name": "có tên văn bản không có trong danh mục dữ liệu",
              "article": "có số Điều không có trong đoạn luật được trích",
              "clause": "có số Khoản không có trong đoạn luật được trích",
              "script": "có ký tự ngoài bảng chữ Latin"}
    return "; ".join(dict.fromkeys(labels[p["type"]] for p in problems))


def rag_corpus(citations: list[dict], sources: dict[str, dict]) -> list[str]:
    """Texts an answer built on these citations may draw from: chunk content, its numbered Khoản and its metadata."""
    corpus = []
    for c in citations:
        source = sources[c["chunk_id"]]
        numbered = re.findall(r"(?m)^\s*(\d+)\.(?:\[\d+\])?\s", source["content"])  # "2." / "2.[6]" lines = Khoản 2
        corpus += [source["content"], " ".join(f"khoản {n}" for n in numbered),
                   str(source.get("doc_name") or "").replace("_", "/"), str(source.get("doc_title")),
                   str(c.get("article") or ""), str(c.get("clause") or ""), str(c.get("point") or "")]
    return corpus


def validate_rag(result: dict, sources: dict[str, dict], user_texts: list[str], evidence_header: str) -> dict:
    """Check an answered RAG result against its valid citations; option (c) on failure."""
    if result.get("status") != "answered":
        return result
    explanation, _, evidence = result["answer"].partition(evidence_header)
    verdict = check(explanation, [*user_texts, *rag_corpus(result["citations"], sources)])
    verdict["warnings"] = [f"{c['chunk_id']}: status {sources[c['chunk_id']].get('status')}" for c in result["citations"]
                           if sources[c["chunk_id"]].get("status") not in (None, "in_force")]
    result = {**result, "validation": verdict}
    if verdict["ok"]:
        return result
    return {**result, "status": "validation_failed", "pre_validation_answer": result["answer"],
            "answer": f"{FAILED} ({describe(verdict['problems'])})." + evidence_header + evidence}


def validate_tool(result: dict, user_texts: list[str], specs: dict) -> dict:
    """Tool answers are written by code: everything shown must come from tool_call, the tool specs or the user."""
    corpus = [json.dumps(result.get("tool_call"), ensure_ascii=False), json.dumps(specs, ensure_ascii=False), *user_texts]
    verdict = {**check(result["answer"], corpus), "warnings": []}
    result = {**result, "validation": verdict}
    if verdict["ok"]:
        return result
    return {**result, "status": "validation_failed", "pre_validation_answer": result["answer"],
            "answer": f"{FAILED} ({describe(verdict['problems'])})."}


def validate_final(result: dict, sources: dict[str, dict], user_texts: list[str], specs: dict,
                   evidence_header: str) -> dict:
    """Agent's last step: re-check the joined answer against everything its parts were grounded on (Part C fix a)."""
    explanation, _, evidence = result["answer"].partition(evidence_header)
    corpus = [*user_texts, *rag_corpus(result.get("citations") or [], sources)]
    if result.get("tool_call") or result.get("status") == "clarify_tool":  # the menu lists tool descriptions
        corpus += [json.dumps(result.get("tool_call"), ensure_ascii=False), json.dumps(specs, ensure_ascii=False)]
    verdict = check(explanation, corpus)
    result = {**result, "final_validation": verdict}
    if verdict["ok"]:
        return result
    return {**result, "status": "validation_failed", "pre_validation_answer": result["answer"],
            "answer": f"{FAILED} ({describe(verdict['problems'])})." + (evidence_header + evidence if evidence else "")}


def unknown_articles(question: str, articles: dict[str, set[str]] | None) -> list[tuple[str, list[str]]]:
    """Điều numbers the question names that do not exist: in the document it names, or in no indexed document when it
    names none. [(number, [doc_name, ...])]. Without the article list (tests, eval stubs) nothing is checked."""
    if not articles:
        return []
    docs = mentioned_docs(question, articles) & set(articles)
    scope = docs or set(articles)
    return [(number, sorted(docs)) for kind, number in sorted(references(question))
            if kind == "điều" and not any(number in articles[d] for d in scope)]


QUOTED = re.compile(r'"([^"]+)"')
CODE_META = re.compile(r"(?m)^Nguồn dữ liệu:.*$|\(nguồn: [0-9a-f]{8}\)|\(nguồn: full\)")


def validate_form(result: dict, contents: list[str], names: list[str]) -> dict:
    """Form answers (Part I): every straight-quoted string must come verbatim from the forms it names; the rest (form
    numbers, marks "(n)", document numbers) is checked like any answer against those forms and their document names.
    Source ids and the "@source" tag are metadata written by code, not checked as numbers."""
    squash = lambda t: re.sub(r"\s+", "", t)
    corpus = squash("\n".join(contents))
    bad = [q for q in QUOTED.findall(result["answer"]) if squash(q) not in corpus]
    verdict = check(CODE_META.sub(" ", QUOTED.sub(" ", result["answer"])), [*contents, *names])
    problems = [{"type": "quote", "value": q[:60]} for q in bad] + verdict["problems"]
    result = {**result, "validation": {"ok": not problems, "problems": problems, "warnings": []}}
    if not problems:
        return result
    return {**result, "status": "validation_failed", "pre_validation_answer": result["answer"],
            "answer": f"{FAILED} (có đoạn trích không khớp nguyên văn mẫu)."}
