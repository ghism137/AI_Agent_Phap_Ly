"""Minimum overtime-pay formulas: BLLĐ Điều 98 Khoản 1 (day) and Khoản 3 with NĐ 145/2020 Điều 57 Khoản 1 (night)."""

from __future__ import annotations

from decimal import Decimal
from typing import Any

from rules.lao_dong._common import basis, decimal, money, result
from rules.lao_dong.severance import DECREE, DECREE_SOURCE

RULE_ID = "lao_dong.overtime.minimum_pay"
RULE_VERSION = "2026.1"
NIGHT_RULE_ID = "lao_dong.overtime.night_minimum_pay"
NIGHT_RULE_VERSION = "2026.1"
MULTIPLIERS = {"weekday": Decimal("1.5"), "weekly_rest": Decimal("2"), "public_holiday": Decimal("3")}
NIGHT_EXTRA = Decimal("0.3")  # BLLĐ Điều 98 Khoản 2; NĐ 145 Điều 57 Khoản 1 "mức ít nhất 30%"
NIGHT_OVERTIME_EXTRA = Decimal("0.2")  # BLLĐ Điều 98 Khoản 3: 20% of the daytime wage of that day
# NĐ 145 Điều 57 Khoản 1 điểm b: daytime hourly wage of that day, as a share of the normal hourly wage.
DAYTIME_RATE = {"weekly_rest": Decimal("2"), "public_holiday": Decimal("3")}
WEEKDAY_DAYTIME_RATE = {False: Decimal("1"), True: Decimal("1.5")}  # b1: did the worker do daytime overtime that day?


def calculate(hourly_wage: Any, hours: Any, day_type: str, *, night: bool) -> dict[str, Any]:
    """Calculate the statutory minimum overtime payment, excluding holiday daily pay."""
    if day_type not in MULTIPLIERS:
        raise ValueError(f"day_type must be one of: {', '.join(MULTIPLIERS)}.")
    if night:  # the formula differs and needs one more fact (NĐ 145 Điều 57)
        raise ValueError("Night overtime is calculated by calculate_night.")
    hourly = decimal(hourly_wage, "hourly_wage")
    overtime_hours = decimal(hours, "hours")
    multiplier = MULTIPLIERS[day_type]
    return result(
        RULE_ID, RULE_VERSION,
        {"amount": money(hourly * overtime_hours * multiplier), "currency": "VND", "multiplier": str(multiplier)},
        [basis("Điều 98", "Khoản 1"), basis("Điều 98"), basis("Điều 98")],  # same 3 entries as before night moved out
    )


def night_multiplier(day_type: str, day_overtime: bool | None) -> tuple[Decimal, Decimal]:
    """(total multiplier, daytime rate used for the 20%) per NĐ 145 Điều 57 Khoản 1."""
    if day_type not in MULTIPLIERS:
        raise ValueError(f"day_type must be one of: {', '.join(MULTIPLIERS)}.")
    if day_type == "weekday":
        if not isinstance(day_overtime, bool):
            raise ValueError("day_overtime (yes/no) is required for weekday night overtime.")
        daytime = WEEKDAY_DAYTIME_RATE[day_overtime]
    else:
        daytime = DAYTIME_RATE[day_type]
    return MULTIPLIERS[day_type] + NIGHT_EXTRA + NIGHT_OVERTIME_EXTRA * daytime, daytime


def calculate_night(hourly_wage: Any, hours: Any, day_type: str, *, day_overtime: bool | None) -> dict[str, Any]:
    """Minimum night overtime pay = hourly wage × (day multiplier + 30% + 20% × daytime rate) × night overtime hours."""
    multiplier, daytime = night_multiplier(day_type, day_overtime)
    hourly = decimal(hourly_wage, "hourly_wage")
    overtime_hours = decimal(hours, "hours")
    return result(
        NIGHT_RULE_ID, NIGHT_RULE_VERSION,
        {"amount": money(hourly * overtime_hours * multiplier), "currency": "VND", "multiplier": str(multiplier),
         "day_multiplier": str(MULTIPLIERS[day_type]), "night_extra": str(NIGHT_EXTRA),
         "daytime_rate": str(daytime), "night_overtime_extra": str(NIGHT_OVERTIME_EXTRA)},
        [basis("Điều 98", "Khoản 1"), basis("Điều 98", "Khoản 2"), basis("Điều 98", "Khoản 3"),
         basis("Điều 57", "Khoản 1", document=DECREE, source=DECREE_SOURCE)],
    )
