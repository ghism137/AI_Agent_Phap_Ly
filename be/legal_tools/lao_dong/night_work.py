"""Night work pay tool, normal hours only (BLLĐ Điều 98 Khoản 2, Điều 106; NĐ 145/2020 Điều 56); TOOLS_V2=1."""

from __future__ import annotations

from typing import Any

from legal_tools.base import LegalTool, Param
from legal_tools.formatting import money, number
from legal_tools.lao_dong.overtime import Overtime
from rules.lao_dong.night_work import calculate


class NightWork(LegalTool):
    name = "lao_dong.night_work"
    description = ("Tiền lương làm việc vào ban đêm trong giờ làm việc bình thường, không phải làm thêm giờ "
                   "(BLLĐ Điều 98 Khoản 2).")
    params = {
        "hourly_wage": Overtime.params["hourly_wage"],
        "night_hours": Param("count", min=0, exclusive_min=True, unit="giờ",
                             ask="Bạn làm việc vào ban đêm (từ 22 giờ đến 06 giờ sáng hôm sau) bao nhiêu giờ, "
                                 "không tính giờ làm thêm?"),
    }

    def compute(self, inputs: dict[str, Any]) -> dict[str, Any]:
        return calculate(**inputs)

    def render(self, inputs: dict[str, Any], result: dict[str, Any]) -> tuple[list[str], dict[str, str]]:
        d = {"amount": money(result["amount"]), "extra": money(result["extra_amount"]), "hours": number(inputs["night_hours"]),
             "wage": money(inputs["hourly_wage"]), "pct": "130", "extra_pct": "30"}
        return [f"Tiền lương làm việc vào ban đêm tối thiểu: {d['amount']} đồng ({d['hours']} giờ × {d['wage']} đồng/giờ × "
                f"{d['pct']}%), trong đó phần trả thêm do làm việc ban đêm ({d['extra_pct']}%) là {d['extra']} đồng.",
                "Nếu đó là giờ làm thêm vào ban đêm thì áp dụng cách tính tiền lương làm thêm giờ vào ban đêm, khác cách "
                "tính trên."], d
