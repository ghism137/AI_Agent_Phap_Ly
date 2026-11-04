"""Late-payment interest tool (BLDS Điều 357, 466, 468)."""

from __future__ import annotations

from decimal import Decimal
from typing import Any

from legal_tools.base import NEGATION_EVIDENCE, LegalTool, Param
from legal_tools.citations import civil
from legal_tools.formatting import money, number, percent
from rules.dan_su.late_payment import MAX_ANNUAL_RATE, calculate


class LatePayment(LegalTool):
    name = "dan_su.late_payment"
    description = "Tiền lãi do chậm trả tiền (BLDS Điều 357, 466, 468)."
    params = {
        "principal": Param("money", unit="VND", ask="Số tiền chậm trả là bao nhiêu (VND)?"),
        "overdue_days": Param("count", min=0, exclusive_min=True, unit="ngày", ask="Bên có nghĩa vụ đã chậm trả bao nhiêu ngày?"),
        "debt_type": Param("choice", fact_only=True, choices={
            "interest_bearing_loan": "khoản vay có thỏa thuận lãi",
            "interest_free_loan": "khoản vay không có lãi",
            "not_a_loan": "nghĩa vụ trả tiền khác, không phải khoản vay"},
            # "cho vay" or "lãi chậm trả" alone says nothing about loan interest (seen on C02/M03)
            evidence={"interest_bearing_loan": (r"(?<!không )(có lãi|lấy lãi|tính lãi)|lãi suất (vay |cho vay )?\d"
                                                r"|\d\s*%", "chậm trả"),
                      "interest_free_loan": (r"không (có |lấy |tính )?lãi\b(?! suất)", None)},
            ask="Đây có phải khoản vay không, và khoản vay có thỏa thuận lãi không?"),
        "rate_agreed": Param("flag", fact_only=True, evidence=NEGATION_EVIDENCE,
                             ask="Hai bên có thỏa thuận lãi suất cho việc chậm trả không?"),
        "annual_rate": Param("rate", unit="%/năm", required_if=("rate_agreed", True),
                             ask="Lãi suất chậm trả hai bên đã thỏa thuận là bao nhiêu %/năm?"),
    }

    def decline(self, facts: dict) -> dict | None:
        if facts.get("debt_type") == "interest_bearing_loan":
            return self.declined("interest_bearing_loan", "Hệ thống chưa hỗ trợ tính lãi khi chậm trả khoản vay có lãi.",
                                 [civil("Điều 466", "Khoản 5")], facts)
        rate = facts.get("annual_rate")
        if isinstance(rate, Decimal) and rate > MAX_ANNUAL_RATE:
            return self.declined("rate_above_cap", f"Lãi suất thỏa thuận {percent(rate)}%/năm vượt mức trần "
                                 f"{percent(MAX_ANNUAL_RATE)}%/năm; phần vượt quá không có hiệu lực, nên hệ thống không tính.",
                                 [civil("Điều 468", "Khoản 1"), civil("Điều 357", "Khoản 2")], facts,
                                 {"rate_percent": percent(rate), "cap_percent": percent(MAX_ANNUAL_RATE)})
        return None

    def compute(self, inputs: dict[str, Any]) -> dict[str, Any]:
        return calculate(**inputs)

    def annotate(self, facts: dict, output: dict) -> tuple[list[dict], list[str]]:
        bases, notes = [], ["Quy ước tính: một năm có 365 ngày (luật không quy định số ngày của năm)."]
        if not facts.get("rate_agreed"):
            notes.append("Không có thỏa thuận lãi suất: áp dụng 50% mức lãi suất giới hạn 20%/năm.")
            bases.append(civil("Điều 468", "Khoản 2"))
        if facts.get("debt_type") == "interest_free_loan":
            bases.insert(0, civil("Điều 466", "Khoản 4"))
        return bases, notes

    def render(self, inputs: dict[str, Any], result: dict[str, Any]) -> tuple[list[str], dict[str, str]]:
        d = {"interest": money(result["interest_amount"]), "total": money(result["total_amount"]),
             "rate": number(str(Decimal(result["annual_rate"]) * 100)), "days": number(inputs["overdue_days"])}
        return [f"Tiền lãi chậm trả: {d['interest']} đồng (làm tròn đến đồng), lãi suất {d['rate']}%/năm trong "
                f"{d['days']} ngày; tổng số tiền phải trả: {d['total']} đồng."], d
