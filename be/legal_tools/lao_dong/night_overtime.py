"""Overtime tool that also computes night overtime (BLLĐ Điều 98 Khoản 3, NĐ 145/2020 Điều 57 Khoản 1); TOOLS_V2=1.

Same tool name and day-time behaviour as Overtime; night is computed instead of declined, with one more fact.
"""

from __future__ import annotations

from decimal import Decimal
from typing import Any

from legal_tools.base import Param
from legal_tools.formatting import number
from legal_tools.lao_dong.overtime import Overtime
from rules.lao_dong.overtime import calculate, calculate_night


def pct(value: str) -> str:
    """'1.5' -> '150'."""
    return number(str(Decimal(value) * 100))


class NightAwareOvertime(Overtime):
    params = {
        **Overtime.params,
        "night": Param("flag", ask="Giờ làm thêm có vào ban đêm (từ 22 giờ đến 06 giờ sáng hôm sau) không?"),
        # NĐ 145 Điều 57 Khoản 1 điểm b1: only for night overtime on a normal working day.
        "day_overtime": Param("flag", ask="Ban ngày hôm đó, trước khi làm thêm vào ban đêm, bạn có làm thêm giờ không?"),
    }

    def asked_params(self, facts: dict) -> list[str]:
        names = super().asked_params(facts)
        needs_day = facts.get("night") is True and facts.get("day_type") in (None, "weekday")
        return names if needs_day else [n for n in names if n != "day_overtime"]

    def decline(self, facts: dict) -> dict | None:
        return None

    def compute(self, inputs: dict[str, Any]) -> dict[str, Any]:
        args = {k: inputs[k] for k in ("hourly_wage", "hours", "day_type")}
        if inputs["night"]:
            day = inputs.get("day_overtime") if inputs["day_type"] == "weekday" else None
            return calculate_night(**args, day_overtime=day)
        return calculate(**args, night=False)

    def render(self, inputs: dict[str, Any], result: dict[str, Any]) -> tuple[list[str], dict[str, str]]:
        if not inputs["night"]:
            return super().render(inputs, result)
        lines, d = super().render(inputs, result)
        d.update({"day_pct": pct(result["day_multiplier"]), "night_pct": pct(result["night_extra"]),
                  "extra_pct": pct(result["night_overtime_extra"]), "daytime_pct": pct(result["daytime_rate"])})
        lines[0] = (f"Tiền lương làm thêm giờ vào ban đêm tối thiểu: {d['amount']} đồng ({d['hours']} giờ × {d['wage']} "
                    f"đồng/giờ × hệ số {d['multiplier']}; hệ số = {d['day_pct']}% + {d['night_pct']}% + "
                    f"{d['extra_pct']}% × {d['daytime_pct']}%).")
        lines.insert(1, f"Trong đó: {d['day_pct']}% là mức làm thêm giờ, {d['night_pct']}% là phần trả thêm khi làm việc "
                        f"ban đêm, và {d['extra_pct']}% tính trên tiền lương giờ ban ngày của ngày đó "
                        f"(bằng {d['daytime_pct']}% tiền lương giờ của ngày làm việc bình thường).")
        return lines, d
