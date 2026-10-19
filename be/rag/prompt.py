"""Build grounded prompts and render only validated, verbatim source excerpts."""

from __future__ import annotations

import json
from typing import Any

from rag.doc_names import display_name
from rag.system_instruction import SYSTEM_INSTRUCTION  # re-exported: callers import it from here

INSUFFICIENT = "Không tìm thấy đủ thông tin trong dữ liệu để trả lời câu hỏi này."

RESPONSE_SCHEMA = {
    "type": "object",
    "properties": {
        "sufficient": {
            "type": "boolean",
            "description": (
                "True nếu retrieved_context đủ căn cứ để trả lời câu hỏi. "
                "False nếu thiếu căn cứ, thiếu dữ kiện hoặc không thể kết luận chắc chắn."
            ),
        },

        "answer": {
            "type": "string",
            "description": (
                "Câu trả lời bằng tiếng Việt dành cho người dùng. "
                "Phải dễ hiểu, tự nhiên và chỉ dựa trên retrieved_context. "
                "Không được tự tạo điều luật, nguồn hoặc dữ kiện."
            ),
        },

        "evidence": {
            "type": "array",
            "description": (
                "Các trích đoạn nguyên văn từ retrieved_context dùng để chứng minh "
                "cho câu trả lời."
            ),
            "maxItems": 5,

            "items": {
                "type": "object",

                "properties": {
                    "chunk_id": {
                        "type": "string",
                        "description": (
                            "chunk_id chính xác của đoạn văn bản trong retrieved_context."
                        ),
                    },

                    "quote": {
                        "type": "string",
                        "description": (
                            "Đoạn trích nguyên văn, liên tục từ content của chunk tương ứng."
                        ),
                    },
                },

                "required": [
                    "chunk_id",
                    "quote",
                ],

                "additionalProperties": False,
            },
        },
    },

    "required": [
        "sufficient",
        "answer",
        "evidence",
    ],

    "additionalProperties": False,
}


def _text(value: Any) -> bool:
    return isinstance(value, str) and bool(value.strip())


def build_prompt(query: str, top_5: list[dict[str, Any]]) -> tuple[str, dict[str, dict]]:
    """Only cite candidates with document name, article and an actual source locator."""
    sources: dict[str, dict] = {}
    for result in top_5[:5]:
        metadata = result.get("metadata") or {}
        source = next((metadata.get(key) for key in ("source_url", "source_path", "source_file")
                       if _text(metadata.get(key))), None)
        fields = [result.get("chunk_id"), result.get("content"),
                  metadata.get("doc_name"), metadata.get("article"), source]
        if not all(_text(value) for value in fields):
            continue
        chunk_id, content, doc_name, article, source = fields
        if chunk_id in sources:
            raise ValueError("Duplicate chunk_id in reranked context.")
        sources[chunk_id] = {
            # doc_title: official short name (D8) shown to the LLM and the user; doc_name stays the metadata value
            "chunk_id": chunk_id, "content": content, "doc_name": doc_name, "doc_title": display_name(doc_name),
            "article": article, "clause": metadata.get("clause"),
            "point": metadata.get("point"), "source": source,
            "status": metadata.get("status"), "effective_date": metadata.get("effective_date"),
        }
    prompt = json.dumps({"question": query, "retrieved_context": list(sources.values())},
                        ensure_ascii=False)
    return prompt, sources


def _evidence_problem(item: Any, sources: dict[str, dict]) -> str | None:
    """Why one evidence item cannot be cited, or None when it can (exact chunk id, verbatim quote)."""
    if not isinstance(item, dict) or set(item) != {"chunk_id", "quote"}:
        return "malformed"
    if not _text(item["chunk_id"]) or not _text(item["quote"]):
        return "empty"
    if item["chunk_id"] not in sources:
        return "unknown_chunk"
    if _verbatim(item["quote"], sources[item["chunk_id"]]["content"]) is None:
        return "quote_not_verbatim"
    return None


def _verbatim(quote: str, content: str) -> str | None:
    """The quote as it appears in the chunk, or None. A literal backslash-n (the model double-escaping a line break
    in its JSON) is read as the line break it stands for; nothing else is changed."""
    for candidate in (quote, quote.replace("\\n", "\n")):
        if candidate in content:
            return candidate
    return None


def render_answer(
    response: Any,
    sources: dict[str, dict]
) -> dict[str, Any]:
    """Validate LLM output, evidence and verbatim quotes before rendering."""

    fallback = {
        "answer": INSUFFICIENT,
        "citations": [],
        "status": "insufficient_context",
    }

    # 1. Kiểm tra response trước khi truy cập các key
    if not isinstance(response, dict):
        return {
            **fallback,
            "status": "invalid_grounding",
        }

    # Chỉ cho phép đúng 3 trường
    if set(response) != {
        "sufficient",
        "answer",
        "evidence",
    }:
        return {
            **fallback,
            "status": "invalid_grounding",
        }

    sufficient = response["sufficient"]
    answer_text = response["answer"]
    evidence = response["evidence"]

    # 2. Kiểm tra kiểu sufficient
    if not isinstance(sufficient, bool):
        return {
            **fallback,
            "status": "invalid_grounding",
        }

    # 3. Kiểm tra answer
    if not _text(answer_text):
        return {
            **fallback,
            "status": "invalid_grounding",
        }

    # 4. Nếu LLM xác định không đủ căn cứ
    if sufficient is False:
        # Không cho evidence khi insufficient
        if evidence != []:
            return {
                **fallback,
                "status": "invalid_grounding",
            }

        return {
            "answer": answer_text,
            "citations": [],
            "status": "insufficient_context",
        }

    # 5. sufficient=True bắt buộc phải có evidence
    if (
        not isinstance(evidence, list)
        or not 1 <= len(evidence) <= 5
    ):
        return {
            **fallback,
            "status": "invalid_grounding",
        }

    citations = []
    paragraphs = []
    dropped = []  # phase 3 (B1): a bad evidence item is dropped on its own instead of failing the whole answer

    # 6. Kiểm tra từng evidence
    for item in evidence:
        reason = _evidence_problem(item, sources)
        if reason:
            dropped.append({"evidence": item if isinstance(item, dict) else repr(item), "reason": reason})
            continue

        chunk_id = item["chunk_id"]
        source = sources[chunk_id]
        quote = _verbatim(item["quote"], source["content"])
        citation = {
            key: source[key]
            for key in (
                "chunk_id",
                "doc_name",
                "doc_title",
                "article",
                "clause",
                "point",
                "source",
            )
        }

        citation["quote"] = quote
        citations.append(citation)

        locator = " — ".join(
            str(source[key])
            for key in (
                "doc_title",
                "article",
                "clause",
                "point",
            )
            if source[key]
        )

        paragraphs.append(
            f'"{quote}"\n'
            f'Căn cứ: {locator}\n'
            f'Nguồn: {source["source"]}'
        )

    if not citations:
        return {**fallback, "status": "invalid_grounding", "dropped_evidence": dropped}

    # 7. Ghép phần tư vấn + căn cứ
    return {
        "answer": (
            answer_text
            + "\n\n"
            + "Căn cứ pháp lý từ dữ liệu truy xuất:\n\n"
            + "\n\n".join(paragraphs)
        ),
        "citations": citations,
        "status": "answered",
        "dropped_evidence": dropped,
    }
