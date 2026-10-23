"""Which questions go to the form branch (FORM-MAP condition 6): keywords only, no LLM. Every other question keeps the
law path exactly as before. form_not_misused (0 law questions caught) is measured on the 8 old golden sets."""

from __future__ import annotations

import re

FORM_WORDS = re.compile(r"(?i)(mẫu\s+số|biểu\s+mẫu|mẫu\s+đơn|tờ\s+khai|giấy\s+đề\s+nghị|văn\s+bản\s+đề\s+nghị|phiếu\s+thông\s+tin"
                        r"|theo\s+mẫu|mẫu\s+nào|dùng\s+mẫu|nộp\s+mẫu)")
# "hộ gia đình/kinh doanh", "thay đổi/thế" are nouns/verbs, not "do it for me".
FILL = re.compile(r"(?i)\b(điền|soạn|viết|lập|làm)\s+(giúp|hộ(?!\s+(?:gia|kinh|tịch|khẩu))|dùm|giùm|thay(?!\s+(?:đổi|thế)))\b"
                  # reversed order: "giúp tôi soạn đơn", "nhờ bạn viết hộ"
                  r"|\b(?:giúp|hộ|dùm|giùm|nhờ)\s+(?:tôi|mình|em|bạn)\s+(?:điền|soạn|viết|lập)\b")
ANNEX = re.compile(r"(?i)\bphụ\s+lục\b")
# Natural ways to ask for a form without "mẫu số"/"mẫu đơn" ("mẫu đề nghị…", "làm đơn…", "đơn đề nghị…"); Phase 8 only.
FORM_INTENT = re.compile(r"(?i)(mẫu\s+(?:đề\s+nghị|giấy|phiếu|báo\s+cáo|thông\s+báo|quyết\s+định|văn\s+bản|hợp\s+đồng)"
                         # no complaint/lawsuit forms in the data: "làm đơn khiếu nại" asks about the law (QV35)
                         r"|(?:làm|viết|lập)\s+(?:đơn|tờ\s+khai|giấy\s+đề\s+nghị)\b(?!\s+(?:khiếu|khởi|tố\s+cáo|kiện))"
                         r"|đơn\s+đề\s+nghị)")
# "Viết đơn giúp tôi": the helper word may follow the document name, but only as "for me" (a person or the end of the
# request comes next), so "đơn xin hộ trợ" (a typo of "hỗ trợ") and "hợp đồng giúp việc" are not requests to fill.
FILL_LATE = re.compile(r"(?i)\b(?:điền|soạn|viết|lập|làm)\s+(?:đơn|tờ\s+khai|hợp\s+đồng|mẫu|giấy|văn\s+bản)(?:\s+\S+){0,2}?"
                       r"\s+(?:giúp|hộ|dùm|giùm)(?=\s*(?:tôi|mình|em|anh|chị|bạn|với|nhé|nha|cho|$|[.,!?]))")
FORM_NO = re.compile(r"(?i)mẫu\s+số\s*:?\s*([0-9]{1,3}[a-zđ]?(?:-[A-ZĐ]{2,3}\b)?(?:\s*/\s*[A-Za-z0-9Đđ\-]+)?)")  # "23-DS"
DOC_NO = re.compile(r"\b(\d{1,4})\s*/\s*(\d{4})\b")


def is_form_question(question: str) -> bool:
    from forms.catalog import enabled
    if enabled() and is_document_request(question):
        return True
    return bool(FORM_WORDS.search(question or ""))


def is_document_request(question: str) -> bool:
    q = question or ""
    document = re.search(r"(?i)(hợp đồng|đơn\s+(?:xin|đề nghị)|phiếu\s+(?:đăng ký|dự tuyển|thông tin)|giấy phép|báo cáo|thông báo|văn bản|tờ khai)", q)
    request = re.search(r"(?i)(\bxem\b|\btải\b|\bin\b|nội dung\s+(?:của\s+)?mẫu|mẫu\s+(?:hợp đồng|đơn|phiếu|giấy|báo cáo)|(?:viết|chép)\s+(?:lại|nội dung)|(?:soạn|viết|điền)\s+giúp|(?:cần|muốn)\s+(?:một\s+)?(?:mẫu\s+)?(?:hợp đồng|đơn\s+(?:xin|đề nghị)|phiếu|văn bản|giấy))", q)
    # "Soạn giùm cái đơn": a request to fill/draft a document goes to the form branch, which refuses it.
    drafting = wants_filling(q) and re.search(r"(?i)\b(đơn|mẫu|tờ\s+khai|hợp\s+đồng|giấy|văn\s+bản)\b", q)
    return bool(document and request) or bool(FORM_INTENT.search(q)) or bool(drafting)


def wants_filling(question: str) -> bool:
    from forms.catalog import enabled
    if enabled() and re.search(r"(?i)(?:in|chép|viết)\s+(?:lại\s+)?nội dung\s+(?:của\s+)?mẫu", question or ""):
        return False
    return bool(FILL.search(question or "")) or (enabled() and bool(FILL_LATE.search(question or "")))


def asks_annex(question: str) -> bool:
    """A question about an appendix itself (not a form whose number names it, like "Mẫu số 09/PLIII")."""
    return bool(ANNEX.search(question or "")) and not FORM_NO.search(question or "")


def form_number(question: str) -> str | None:
    match = FORM_NO.search(question or "")
    return re.sub(r"\s+", "", match.group(1)) if match else None


def doc_prefixes(question: str) -> list[str]:
    """"145/2020" -> "145/2020/": matched against doc_number ("145/2020/NĐ-CP")."""
    return [f"{n}/{y}/" for n, y in DOC_NO.findall(question or "")]
