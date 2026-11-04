"""Severance allowance tool (BLLĐ Điều 46)."""

from __future__ import annotations

from legal_tools.citations import labour
from legal_tools.lao_dong._benefit import TerminationBenefit
from rules.lao_dong.severance import calculate


class Severance(TerminationBenefit):
    name = "lao_dong.severance"
    description = "Trợ cấp thôi việc (BLLĐ Điều 46)."
    article, label, formula = "Điều 46", "trợ cấp thôi việc", "× một nửa tháng lương"
    rule = staticmethod(calculate)

    def annotate(self, facts: dict, output: dict) -> tuple[list[dict], list[str]]:
        bases, notes = super().annotate(facts, output)  # lawful vs unlawful termination changes entitlement
        return bases + [labour("Điều 40", "Khoản 1"), labour("Điều 41", "Khoản 2")], notes

    def extra_lines(self) -> list[str]:
        return ["Kết quả chỉ áp dụng nếu hợp đồng chấm dứt thuộc các trường hợp được hưởng, tùy việc chấm dứt hợp đồng là "
                "hợp pháp hay trái luật: người lao động đơn phương chấm dứt trái pháp luật thì không được trợ cấp thôi việc "
                "(Điều 40 Khoản 1); người sử dụng lao động đơn phương chấm dứt trái pháp luật mà người lao động không muốn "
                "tiếp tục làm việc thì vẫn được trợ cấp thôi việc theo Điều 46, ngoài các khoản khác (Điều 41 Khoản 2)."]
