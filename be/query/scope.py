"""Q4 — topics known to be missing from the law data: answered at once by code, with the reason and a form hint,
instead of a ~110 s lookup that ends in "chưa đủ căn cứ". Keep the list narrow: each entry was checked against
be/ingestion_output.json (docs/query_understanding_plan.md §2)."""

from __future__ import annotations

import re

# Checked 23/10/2026: no Luật Việc làm / unemployment-insurance decree in the law data; NĐ 283/2026 (33 chunks) covers
# only penalties about unemployment-insurance contributions, so penalty questions keep the normal lookup.
TOPICS = (
    {"id": "unemployment_benefit",
     "match": r"trợ cấp thất nghiệp|hưởng (?:bảo hiểm |chế độ )?thất nghiệp|(?:điều kiện|thủ tục|hồ sơ|mức|thời gian|cách)"
              r"(?:\s+\S+){0,4}\s+(?:bảo hiểm )?thất nghiệp",
     "unless": r"phạt|vi phạm|trốn đóng|chậm đóng|xử lý",
     "note": ("Lưu ý: dữ liệu pháp luật của hệ thống chưa có Luật Việc làm, nên chưa trả lời được điều kiện hưởng, hồ sơ "
              "kèm theo hay thời hạn nộp; hãy hỏi tổ chức dịch vụ việc làm nơi bạn nộp."),
     "answer": ("Dữ liệu pháp luật của hệ thống chưa có Luật Việc làm và các văn bản hướng dẫn về bảo hiểm thất nghiệp, "
                "nên hệ thống chưa trả lời được điều kiện, thủ tục, hồ sơ hay mức hưởng trợ cấp thất nghiệp. Dữ liệu chỉ "
                "có quy định xử phạt vi phạm về đóng bảo hiểm thất nghiệp. Bạn có thể xem mẫu đề nghị hưởng trợ cấp "
                "thất nghiệp bằng cách hỏi: “Mẫu đề nghị hưởng trợ cấp thất nghiệp”. Hãy liên hệ trung tâm dịch vụ việc "
                "làm hoặc cơ quan bảo hiểm xã hội để được hướng dẫn chính thức.")},
)


def out_of_scope(question: str) -> dict | None:
    """The missing topic a one-ask question is about, or None."""
    q = (question or "").lower()
    for topic in TOPICS:
        if re.search(topic["match"], q) and not re.search(topic["unless"], q):
            return topic
    return None
