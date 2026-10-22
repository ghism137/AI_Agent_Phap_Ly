"""Q2 — everyday words -> the legal terms the documents use. Deterministic table, no LLM. The terms are appended to the
search query (never replace the user's words), so dense search and the reranker see both."""

from __future__ import annotations

import re

# (pattern on the question, legal term). Patterns are lower-case Vietnamese with diacritics; keep each entry narrow.
LAY_TO_LEGAL: tuple[tuple[str, str], ...] = (
    (r"nghỉ phép(?: năm)?|phép năm", "nghỉ hằng năm"),
    (r"tăng ca|làm ngoài giờ|làm thêm", "làm thêm giờ"),
    (r"đuổi việc|cho (?:tôi )?nghỉ việc|bị cho thôi việc", "người sử dụng lao động đơn phương chấm dứt hợp đồng lao động"),
    (r"(?:tự|xin) nghỉ việc|muốn nghỉ việc|bỏ việc", "người lao động đơn phương chấm dứt hợp đồng lao động"),
    (r"mất việc", "trợ cấp mất việc làm"),
    (r"\bnợ lương|không trả lương|chậm (?:trả )?lương|trả lương chậm", "trả lương; thời hạn trả lương"),
    (r"bầu bì|mang bầu|có bầu|có thai", "lao động nữ mang thai"),
    (r"sinh con|\bđẻ\b", "chế độ thai sản"),
    (r"tiền cọc|\bcọc\b", "đặt cọc"),
    (r"mượn tiền|vay tiền|cho vay|cho mượn", "hợp đồng vay tài sản"),
    (r"trả chậm|trả trễ|trễ hạn|quá hạn (?:chưa )?trả", "chậm thực hiện nghĩa vụ trả tiền"),
    (r"ăn trộm|trộm đồ|móc túi", "tội trộm cắp tài sản"),
    (r"đánh người|đánh (?:nhau|bị thương)|gây thương tích", "tội cố ý gây thương tích"),
    (r"đi tù|ngồi tù|ở tù", "hình phạt tù"),
    (r"bị bắt giam|bị giam", "tạm giam"),
    # "kiện" alone is everywhere ("điều kiện", "sự kiện", "bưu kiện"): only as a verb
    (r"\b(?:đi|muốn|bị|định|có thể|nên|phải|sẽ|được) kiện\b|\bkiện (?:đòi|ra tòa|công ty|người)", "khởi kiện"),
    (r"chia (?:tài sản|của) (?:khi|sau khi) (?:chết|mất)|của thừa kế|để lại tài sản", "thừa kế"),
    (r"\bbhxh\b", "bảo hiểm xã hội"),
    (r"\bbhtn\b", "bảo hiểm thất nghiệp"),
    (r"\bbhyt\b", "bảo hiểm y tế"),
    (r"\bhđlđ\b|\bhdld\b", "hợp đồng lao động"),
    (r"\bnlđ\b", "người lao động"),
    (r"\bnsdlđ\b|\bsếp\b|ông chủ|bà chủ", "người sử dụng lao động"),
)


def legal_terms(question: str) -> list[str]:
    """Legal terms for the everyday words in the question, skipping those the question already contains."""
    q = (question or "").lower()
    out: list[str] = []
    for pattern, term in LAY_TO_LEGAL:
        if re.search(pattern, q) and term not in q and term not in out:
            out.append(term)
    return out


def expand(question: str) -> str:
    """The search query: the question, then the legal terms in brackets ("… (thuật ngữ: nghỉ hằng năm)")."""
    terms = legal_terms(question)
    return f"{question} (thuật ngữ: {'; '.join(terms)})" if terms else question
