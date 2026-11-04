"""Annual leave days tool (BLLĐ Điều 113, 114)."""

from __future__ import annotations

from decimal import Decimal
from typing import Any

from legal_tools.base import LegalTool, Param
from legal_tools.citations import decree, labour
from legal_tools.formatting import number
from rules.lao_dong.leave import calculate


class Leave(LegalTool):
    name = "lao_dong.leave"
    description = "Số ngày nghỉ hằng năm (BLLĐ Điều 113, 114)."
    params = {
        "worked_months": Param("count", min=0, exclusive_min=True, max=12, unit="tháng",
                               ask="Trong năm, bạn đã làm việc bao nhiêu tháng cho người sử dụng lao động này (tối đa 12)?"),
        "category": Param("choice", choices={
            "normal": "công việc trong điều kiện bình thường",
            "hazardous": "người lao động chưa thành niên, người khuyết tật, hoặc nghề, công việc nặng nhọc, độc hại, nguy hiểm",
            "especially_hazardous": "nghề, công việc đặc biệt nặng nhọc, độc hại, nguy hiểm"},
            ask="Bạn làm công việc trong điều kiện bình thường; là người chưa thành niên, người khuyết tật hoặc làm "
                "nghề nặng nhọc, độc hại, nguy hiểm; hay làm nghề đặc biệt nặng nhọc, độc hại, nguy hiểm?"),
        "years_with_employer": Param("count", min=0, unit="năm",
                                     ask="Bạn đã làm việc cho người sử dụng lao động này tổng cộng bao nhiêu năm?"),
    }

    def decline(self, facts: dict) -> dict | None:
        months, years = facts.get("worked_months"), facts.get("years_with_employer")
        if isinstance(months, Decimal) and isinstance(years, Decimal) and months < 12 and years >= 5:
            return self.declined("leave_proration_with_seniority", "Hệ thống chưa hỗ trợ tính số ngày nghỉ hằng năm khi "
                                 "làm việc chưa đủ 12 tháng và có ngày nghỉ tăng thêm theo thâm niên.",
                                 [decree("Điều 66", "Khoản 1"), labour("Điều 113", "Khoản 2"), labour("Điều 114")], facts)
        return None

    def compute(self, inputs: dict[str, Any]) -> dict[str, Any]:
        return calculate(**inputs)

    def render(self, inputs: dict[str, Any], result: dict[str, Any]) -> tuple[list[str], dict[str, str]]:
        d = {"days": number(result["days"])}
        return [f"Số ngày nghỉ hằng năm: {d['days']} ngày làm việc (chưa làm tròn)."], d
