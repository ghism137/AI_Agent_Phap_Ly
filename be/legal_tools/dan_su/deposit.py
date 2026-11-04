"""Cash deposit settlement tool (BLDS Điều 328)."""

from __future__ import annotations

from typing import Any

from legal_tools.base import NEGATION_EVIDENCE, LegalTool, Param
from legal_tools.citations import civil
from legal_tools.formatting import money
from rules.dan_su.deposit import calculate


class Deposit(LegalTool):
    name = "dan_su.deposit"
    description = "Xử lý tiền đặt cọc bằng tiền (BLDS Điều 328)."
    params = {
        "deposit_amount": Param("money", unit="VND", ask="Số tiền đặt cọc là bao nhiêu (VND)?"),
        "outcome": Param("choice", choices={
            "performed": "hợp đồng đã được giao kết, thực hiện",
            "depositor_breached": "bên đặt cọc từ chối giao kết, thực hiện hợp đồng",
            "recipient_breached": "bên nhận đặt cọc từ chối giao kết, thực hiện hợp đồng"},
            ask="Hợp đồng đã được giao kết, thực hiện; hay bên đặt cọc từ chối; hay bên nhận đặt cọc từ chối giao kết, thực hiện hợp đồng?"),
        "custom_agreement": Param("flag", fact_only=True, evidence=NEGATION_EVIDENCE,
                                  ask="Hai bên có thỏa thuận riêng về xử lý tiền cọc không?"),
    }

    def decline(self, facts: dict) -> dict | None:
        if facts.get("custom_agreement") is True:
            return self.declined("custom_agreement", "Hai bên có thỏa thuận riêng về xử lý tiền cọc, nên kết quả theo thỏa "
                                 "thuận đó; hệ thống không tính theo mức luật định.", [civil("Điều 328", "Khoản 2")], facts)
        return None

    def compute(self, inputs: dict[str, Any]) -> dict[str, Any]:
        return calculate(**inputs)

    def render(self, inputs: dict[str, Any], result: dict[str, Any]) -> tuple[list[str], dict[str, str]]:
        d = {"depositor": money(result["amount_due_to_depositor"]), "recipient": money(result["amount_due_to_recipient"])}
        return [f"Bên đặt cọc nhận: {d['depositor']} đồng; bên nhận đặt cọc được hưởng: {d['recipient']} đồng."], d
