"""Shared base of the termination-benefit tools (severance BLLĐ Điều 46, job loss Điều 47).

The amount is computed "if eligible": eligibility itself is not decided here (decision D4).
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

from legal_tools.base import LegalTool, Param
from legal_tools.citations import labour
from legal_tools.formatting import money, number

# Labels are the opening words of each clause of BLLĐ Điều 34 (verbatim in DATA/Lao_Dong/luat/VBPLHN2026.docx).
TERMINATION_REASONS = {
    "khoan_1": "Hết hạn hợp đồng lao động",
    "khoan_2": "Đã hoàn thành công việc theo hợp đồng lao động",
    "khoan_3": "Hai bên thỏa thuận chấm dứt hợp đồng lao động",
    "khoan_4": "Người lao động bị kết án phạt tù (không được hưởng án treo), tử hình hoặc bị cấm làm công việc ghi trong hợp đồng",
    "khoan_5": "Người lao động là người nước ngoài bị trục xuất",
    "khoan_6": "Người lao động chết; bị Tòa án tuyên bố mất năng lực hành vi dân sự, mất tích hoặc đã chết",
    "khoan_7": "Người sử dụng lao động là cá nhân chết/mất tích/mất năng lực hành vi; hoặc không phải cá nhân mà chấm dứt hoạt động",
    "khoan_8": "Người lao động bị xử lý kỷ luật sa thải",
    "khoan_9": "Người lao động đơn phương chấm dứt hợp đồng lao động theo Điều 35",
    "khoan_10": "Người sử dụng lao động đơn phương chấm dứt hợp đồng lao động theo Điều 36",
    "khoan_11": "Người sử dụng lao động cho người lao động thôi việc theo Điều 42 và Điều 43",
    "khoan_12": "Giấy phép lao động của người nước ngoài hết hiệu lực",
    "khoan_13": "Thử việc không đạt yêu cầu hoặc một bên hủy bỏ thỏa thuận thử việc",
}

AVERAGE_SALARY = ("Tiền lương bình quân của 06 tháng liền kề theo hợp đồng lao động trước khi bạn thôi việc/mất việc "
                  "là bao nhiêu (VND)?")
BENEFIT_PARAMS = {
    "actual_worked_months": Param("count", min=0, unit="tháng",
                                  ask="Tổng thời gian bạn đã làm việc thực tế cho người sử dụng lao động là bao nhiêu tháng?"),
    "unemployment_insurance_months": Param("count", min=0, unit="tháng",
                                           ask="Trong thời gian đó, bạn đã tham gia bảo hiểm thất nghiệp bao nhiêu tháng?"),
    "previously_compensated_months": Param("count", min=0, unit="tháng",
                                           ask="Có bao nhiêu tháng làm việc đã được người sử dụng lao động chi trả trợ cấp "
                                               "thôi việc, trợ cấp mất việc làm trước đây? (Chưa từng nhận thì trả lời 0.)"),
    "average_salary": Param("money", unit="VND", ask=AVERAGE_SALARY,
                            hint="only the average of the 6 consecutive months before leaving; a plain 'salary' is not it"),
    "termination_reason": Param("choice", choices=TERMINATION_REASONS, fact_only=True,
                                ask="Hợp đồng lao động của bạn chấm dứt vì lý do nào? Chọn một trường hợp: "
                                    + "; ".join(f"({k.split('_')[1]}) {v}" for k, v in TERMINATION_REASONS.items()) + "."),
}
NOT_DECIDED = "Chưa xác định người lao động có đủ điều kiện hưởng hay không."


class TerminationBenefit(LegalTool):
    """Subclasses set article, label, formula and rule; the rest is shared."""

    params = BENEFIT_PARAMS
    article: str  # "Điều 46"
    label: str  # "trợ cấp thôi việc"
    formula: str  # how benefit years turn into an amount, shown in the answer
    rule: Callable[..., dict[str, Any]]

    def inputs(self, facts: dict) -> dict[str, Any]:
        return {**super().inputs(facts), "eligible": True}  # amount "if eligible" (D4)

    def compute(self, inputs: dict[str, Any]) -> dict[str, Any]:
        output = self.rule(**inputs)
        output["result"]["eligible"] = None if output["result"]["eligible"] else False  # None = not decided
        return output

    def annotate(self, facts: dict, output: dict) -> tuple[list[dict], list[str]]:
        return [labour(self.article, "Khoản 1")], [NOT_DECIDED]  # the answer names Khoản 1 as the eligibility clause

    def extra_lines(self) -> list[str]:
        return []

    def render(self, inputs: dict[str, Any], result: dict[str, Any]) -> tuple[list[str], dict[str, str]]:
        d = {"amount": money(result["amount"]), "years": number(result["benefit_years"]),
             "salary": money(inputs["average_salary"]), "min_months": "2", "min_worked_months": "12"}
        if result["eligible"] is False:
            return [f"Thời gian làm việc thực tế chưa đủ {d['min_worked_months']} tháng, nên không thuộc trường hợp "
                    f"được {self.label} theo {self.article} Bộ luật Lao động."], d
        return [f"Nếu bạn đủ điều kiện hưởng {self.label} theo {self.article} Bộ luật Lao động, số tiền là {d['amount']} "
                f"đồng (thời gian tính trợ cấp {d['years']} năm {self.formula.format(**d)}; tiền lương bình quân "
                f"{d['salary']} đồng).",
                "Hệ thống chưa xác định bạn có đủ điều kiện hưởng hay không; điều kiện được nêu tại "
                f"{self.article} Khoản 1 Bộ luật Lao động."] + self.extra_lines(), d
