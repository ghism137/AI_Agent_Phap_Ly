"""Insurance contribution tool: always declined until an approved rate table exists (phase 2b)."""

from __future__ import annotations

from typing import Any

from legal_tools.base import LegalTool, Param
from legal_tools.citations import labour


class Insurance(LegalTool):
    name = "lao_dong.insurance"
    description = "Tiền đóng bảo hiểm xã hội, y tế, thất nghiệp theo mức đóng."
    in_menu = False  # always declined
    params = {
        "contribution_base": Param("money", unit="VND", ask="Tiền lương làm căn cứ đóng bảo hiểm là bao nhiêu (VND)?"),
        # Rates come from an approved table (phase 2b), never from the user or the LLM.
        "employee_rate": Param("config"), "employer_rate": Param("config"),
    }

    def decline(self, facts: dict) -> dict | None:
        return self.declined("no_rate_table", "Chưa có bảng tỷ lệ đóng bảo hiểm đã được duyệt, nên hệ thống chưa tính "
                             "tiền đóng bảo hiểm.", [labour("Điều 168", "Khoản 1")], facts)

    def compute(self, inputs: dict[str, Any]) -> dict[str, Any]:
        raise RuntimeError("No approved insurance rate table; decline() answers every case.")

    def render(self, inputs: dict[str, Any], result: dict[str, Any]) -> tuple[list[str], dict[str, str]]:
        raise RuntimeError("No approved insurance rate table; decline() answers every case.")
