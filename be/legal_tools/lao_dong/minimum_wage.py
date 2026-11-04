"""Regional minimum wage check tool (NĐ 293/2025/NĐ-CP Điều 3, 4); TOOLS_V2=1.

Region not stated: Vùng I is assumed (owner's decision, 31/10) and said so; Vùng I has the highest minimum, so "not
below" holds for every region, while "below" may not, hence the four-region table in every answer.
"""

from __future__ import annotations

from typing import Any

from legal_tools.base import LegalTool, Param
from legal_tools.formatting import money
from rules.lao_dong.minimum_wage import calculate

REGIONS = {"vung_1": "Vùng I", "vung_2": "Vùng II", "vung_3": "Vùng III", "vung_4": "Vùng IV"}
DEFAULT_REGION = "vung_1"
PAY_FORMS = {"monthly": "trả lương theo tháng", "hourly": "trả lương theo giờ"}
UNITS = {"monthly": "đồng/tháng", "hourly": "đồng/giờ"}


class MinimumWage(LegalTool):
    name = "lao_dong.minimum_wage"
    description = "So sánh mức lương với mức lương tối thiểu vùng (Nghị định 293/2025/NĐ-CP, từ 01/01/2026)."
    params = {
        # The user must name the region: a city name is not enough (one city spans several regions, Phụ lục).
        "region": Param("choice", choices=REGIONS, evidence={
            "vung_1": (r"vùng (i|1)\b(?!i)", None), "vung_2": (r"vùng (ii|2)\b(?!i)", None),
            "vung_3": (r"vùng (iii|3)\b", None), "vung_4": (r"vùng (iv|4)\b", None)},
            ask="Nơi người sử dụng lao động của bạn hoạt động thuộc vùng nào (Vùng I, II, III hay IV theo Phụ lục "
                "Nghị định 293/2025/NĐ-CP)? Không nêu thì mặc định Vùng I."),
        "pay_form": Param("choice", choices=PAY_FORMS, ask="Bạn được trả lương theo tháng hay theo giờ?"),
        "wage": Param("money", unit="VND",
                      ask="Mức lương theo công việc hoặc chức danh của bạn là bao nhiêu (VND/tháng hoặc VND/giờ)?"),
    }

    def asked_params(self, facts: dict) -> list[str]:
        return [n for n in super().asked_params(facts) if n != "region"]  # missing region -> DEFAULT_REGION

    def inputs(self, facts: dict) -> dict[str, Any]:
        return {"region": DEFAULT_REGION, **super().inputs(facts)}

    def compute(self, inputs: dict[str, Any]) -> dict[str, Any]:
        return calculate(**inputs)

    def call(self, facts: dict) -> dict:
        call = super().call(facts)
        call["output"]["result"]["region_assumed"] = "region" not in facts  # the user never named a region
        return call

    def annotate(self, facts: dict, output: dict) -> tuple[list[dict], list[str]]:
        return [], ["Mức lương tối thiểu so với mức lương theo công việc hoặc chức danh khi làm đủ thời giờ làm việc bình "
                    "thường và hoàn thành định mức lao động hoặc công việc đã thỏa thuận (Điều 4); vùng xác định theo nơi "
                    "người sử dụng lao động hoạt động (Điều 3 Khoản 3), danh mục địa bàn tại Phụ lục."]

    def render(self, inputs: dict[str, Any], result: dict[str, Any]) -> tuple[list[str], dict[str, str]]:
        unit, region = UNITS[inputs["pay_form"]], REGIONS[inputs["region"]]
        table = {REGIONS[code]: value for code, value in result["region_minimums"].items()}
        d = {"wage": money(inputs["wage"]), "minimum": money(result["minimum"]), "shortfall": money(result["shortfall"]),
             **{name: money(value) for name, value in table.items()}}
        lines = [f"Bạn chưa nêu vùng nên hệ thống mặc định {region}."] if result.get("region_assumed") else []
        if result["below_minimum"]:
            lines.append(f"Mức lương {d['wage']} {unit} thấp hơn mức lương tối thiểu {region} là {d['minimum']} {unit} "
                         f"(thấp hơn {d['shortfall']} {unit}).")
        else:
            lines.append(f"Mức lương {d['wage']} {unit} không thấp hơn mức lương tối thiểu {region} là {d['minimum']} {unit}.")
        lines.append(f"Mức lương tối thiểu theo vùng ({unit}): " + "; ".join(f"{n}: {d[n]}" for n in table)
                     + ". Nếu nơi làm việc thuộc vùng khác, hãy cho biết vùng để so lại.")
        return lines, d
