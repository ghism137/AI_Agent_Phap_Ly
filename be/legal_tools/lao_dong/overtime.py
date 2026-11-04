"""Overtime pay tool (BLLĐ Điều 98 Khoản 1), time-based wages."""

from __future__ import annotations

from typing import Any

from legal_tools.base import LegalTool, Param
from legal_tools.citations import decree, labour
from legal_tools.formatting import money, number
from rules.lao_dong.overtime import calculate


class Overtime(LegalTool):
    name = "lao_dong.overtime"
    description = "Tiền lương làm thêm giờ tối thiểu (BLLĐ Điều 98), lương theo thời gian."
    params = {
        "hourly_wage": Param("money", unit="VND/giờ",
                             ask="Tiền lương giờ thực trả của công việc đang làm vào ngày làm việc bình thường là bao nhiêu (VND/giờ)?"),
        "hours": Param("count", min=0, exclusive_min=True, unit="giờ", ask="Bạn đã làm thêm bao nhiêu giờ?"),
        "day_type": Param("choice", choices={"weekday": "ngày thường", "weekly_rest": "ngày nghỉ hằng tuần",
                                             "public_holiday": "ngày nghỉ lễ, tết, ngày nghỉ có hưởng lương"},
                          ask="Bạn làm thêm vào ngày thường, ngày nghỉ hằng tuần hay ngày nghỉ lễ, tết, ngày nghỉ có hưởng lương?"),
        "night": Param("flag", ask="Giờ làm thêm có vào ban đêm không?"),
    }

    def decline(self, facts: dict) -> dict | None:
        if facts.get("night") is True:
            return self.declined("night_overtime", "Hệ thống chưa hỗ trợ tính tiền lương làm thêm giờ vào ban đêm.",
                                 [labour("Điều 98", "Khoản 2"), labour("Điều 98", "Khoản 3"), decree("Điều 57", "Khoản 1")],
                                 facts)
        return None

    def compute(self, inputs: dict[str, Any]) -> dict[str, Any]:
        return calculate(**inputs)

    def render(self, inputs: dict[str, Any], result: dict[str, Any]) -> tuple[list[str], dict[str, str]]:
        d = {"amount": money(result["amount"]), "hours": number(inputs["hours"]),
             "wage": money(inputs["hourly_wage"]), "multiplier": number(result["multiplier"])}
        lines = [f"Tiền lương làm thêm giờ tối thiểu: {d['amount']} đồng "
                 f"({d['hours']} giờ × {d['wage']} đồng/giờ × hệ số {d['multiplier']})."]
        if inputs["day_type"] == "public_holiday":
            lines.append("Khoản này chưa kể tiền lương ngày lễ, tết, ngày nghỉ có hưởng lương đối với người lao động "
                         "hưởng lương ngày.")
        return lines, d
