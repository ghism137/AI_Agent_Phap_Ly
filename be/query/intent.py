"""Q3 — is the user asking for a blank form? A cascade so the cheap, fixed steps decide most questions:
1. keywords (forms.detect, unchanged) -> 2. BGE-M3 similarity to example requests -> 3. the LLM only in the grey zone.
The LLM also returns the question with spelling fixed; code keeps it only if it stays close to the user's words."""

from __future__ import annotations

import difflib
import re
from typing import Any

import numpy as np

from forms.detect import is_form_question

FORM_EXAMPLES = (
    "Cho tôi mẫu đơn đề nghị hưởng trợ cấp", "Tôi cần mẫu báo cáo tình hình sử dụng lao động",
    "Có mẫu hợp đồng lao động giúp việc gia đình không", "Xin mẫu giấy đề nghị vay vốn",
    "Tôi muốn xem tờ khai theo mẫu", "Làm đơn đề nghị hỗ trợ theo mẫu nào", "Mẫu phiếu đăng ký dự tuyển lao động",
    "Văn bản đề nghị cấp giấy phép viết theo mẫu nào", "Tải mẫu thông báo về việc sử dụng lao động",
    "Biểu mẫu báo cáo về tai nạn lao động", "Ô số 2 trong mẫu đơn ghi như thế nào", "Hướng dẫn điền tờ khai",
    "Giấy xác nhận theo mẫu của nghị định", "Tôi cần đơn xin hỗ trợ kinh phí", "Phiếu thông tin gồm những mục gì",
)
LAW_EXAMPLES = (
    "Người lao động được nghỉ hằng năm bao nhiêu ngày", "Điều kiện hưởng trợ cấp thôi việc là gì",
    "Thời hạn kháng cáo bản án là bao lâu", "Nộp đơn khởi kiện ở tòa án nào", "Hồ sơ khởi kiện gồm những giấy tờ gì",
    "Doanh nghiệp không đóng bảo hiểm bị phạt thế nào", "Hợp đồng lao động phải có những nội dung gì",
    "Tính tiền làm thêm giờ cho tôi", "Đặt cọc bị bên kia từ chối thì xử lý thế nào", "Tội trộm cắp tài sản bị phạt tù",
    "Người nước ngoài cần điều kiện gì để được cấp giấy phép lao động", "Thời hạn tạm giam tối đa bao nhiêu ngày",
    "Thủ tục đăng ký tàu biển", "Công ty chậm trả lương thì người lao động được làm gì",
)
# Margin = best form-example similarity - best law-example similarity. Set on the dev set (eval/golden_query_variants)
# and the 139 old law questions, never on golden_forms_heldout (23/10: law max 0.148 = QV39, form min 0.006 = QV12;
# 6 of 139 old law questions fall in [0, 0.16) and go to the LLM). shortcut: fixed thresholds; recalibrate with data.
HIGH, LOW = 0.16, 0.0

SYSTEM = """Bạn phân loại câu hỏi gửi tới trợ lý pháp luật. KHÔNG trả lời câu hỏi.
- "form_request": true nếu người dùng muốn tìm, xem, tải hoặc hỏi cách điền một BIỂU MẪU / mẫu đơn / tờ khai / phiếu /
  giấy đề nghị / mẫu báo cáo; false nếu hỏi quy định pháp luật (điều kiện, thời hạn, mức phạt, quyền, thủ tục...).
- "normalized": chép lại câu hỏi, chỉ sửa lỗi chính tả và dấu tiếng Việt; giữ nguyên từ ngữ, thứ tự và con số; KHÔNG
  thêm, bớt hay diễn giải."""
SCHEMA = {"type": "object", "additionalProperties": False, "required": ["form_request", "normalized"],
          "properties": {"form_request": {"type": "boolean"}, "normalized": {"type": "string"}}}


class IntentClassifier:
    def __init__(self, embedder: Any, llm: Any = None) -> None:
        self.embedder, self.llm = embedder, llm
        self._form = self._law = None

    def _vectors(self, texts: Any) -> np.ndarray:
        v = np.asarray(self.embedder.encode(list(texts)), dtype=float)
        return v / np.linalg.norm(v, axis=1, keepdims=True)

    def margin(self, question: str) -> float:
        if self._form is None:
            self._form, self._law = self._vectors(FORM_EXAMPLES), self._vectors(LAW_EXAMPLES)
        q = self._vectors([question])[0]
        return float((self._form @ q).max() - (self._law @ q).max())

    def classify(self, question: str) -> dict:
        """{form, by: keywords|embedding|llm|llm_error, margin, normalized (None when unchanged or rejected)}."""
        if is_form_question(question):
            return {"form": True, "by": "keywords", "margin": None, "normalized": None}
        m = self.margin(question)
        if m >= HIGH or m <= LOW or self.llm is None:
            return {"form": m >= HIGH, "by": "embedding", "margin": round(m, 3), "normalized": None}
        try:
            raw = self.llm.generate(question, system_instruction=SYSTEM, schema=SCHEMA, reasoning_effort="none")
            form, normalized = bool(raw["form_request"]), str(raw["normalized"]).strip()
        except (RuntimeError, ValueError, TypeError, KeyError) as exc:  # LLM down: the margin's side decides
            return {"form": m > (HIGH + LOW) / 2, "by": "llm_error", "margin": round(m, 3), "normalized": None,
                    "error": type(exc).__name__}
        return {"form": form, "by": "llm", "margin": round(m, 3), "normalized": checked_normalization(question, normalized)}


def checked_normalization(question: str, normalized: str) -> str | None:
    """Keep the LLM's spelling fix only if it adds no number and stays close to the user's words."""
    if not normalized or normalized == question:
        return None
    if sorted(re.findall(r"\d+", normalized)) != sorted(re.findall(r"\d+", question)):
        return None
    ratio = difflib.SequenceMatcher(None, question.lower(), normalized.lower()).ratio()
    return normalized if ratio >= 0.8 else None
