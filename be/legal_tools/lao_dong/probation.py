"""Minimum probation wage tool (BLLĐ Điều 26); TOOLS_V2=1."""

from __future__ import annotations

from typing import Any

from legal_tools.base import LegalTool, Param
from legal_tools.formatting import money
from rules.lao_dong.probation import calculate


class Probation(LegalTool):
    name = "lao_dong.probation"
    description = "Tiền lương thử việc tối thiểu, ít nhất 85% mức lương của công việc đó (BLLĐ Điều 26)."
    params = {
        "job_wage": Param("money", unit="VND",
                          ask="Mức lương của công việc bạn đang thử việc (lương khi làm chính thức) là bao nhiêu (VND)?"),
    }

    def compute(self, inputs: dict[str, Any]) -> dict[str, Any]:
        return calculate(**inputs)

    def render(self, inputs: dict[str, Any], result: dict[str, Any]) -> tuple[list[str], dict[str, str]]:
        d = {"minimum": money(result["minimum"]), "wage": money(inputs["job_wage"]), "pct": "85"}
        return [f"Tiền lương thử việc tối thiểu: {d['minimum']} đồng ({d['pct']}% × {d['wage']} đồng); hai bên có thể "
                "thỏa thuận mức cao hơn."], d
