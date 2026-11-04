"""Night work pay within normal hours (not overtime): BLLĐ Điều 98 Khoản 2, NĐ 145/2020 Điều 56 Khoản 1."""

from __future__ import annotations

from decimal import Decimal
from typing import Any

from rules.lao_dong._common import basis, decimal, money, result
from rules.lao_dong.severance import DECREE, DECREE_SOURCE

RULE_ID = "lao_dong.night_work.minimum_pay"
RULE_VERSION = "2026.1"
NIGHT_EXTRA = Decimal("0.3")  # "ít nhất bằng 30%"


def calculate(hourly_wage: Any, night_hours: Any) -> dict[str, Any]:
    """Minimum pay for night hours = (hourly wage + hourly wage × 30%) × night hours; also the 30% part alone."""
    hourly = decimal(hourly_wage, "hourly_wage")
    hours = decimal(night_hours, "night_hours")
    return result(
        RULE_ID, RULE_VERSION,
        {"amount": money(hourly * (1 + NIGHT_EXTRA) * hours), "extra_amount": money(hourly * NIGHT_EXTRA * hours),
         "currency": "VND", "multiplier": str(1 + NIGHT_EXTRA)},
        [basis("Điều 98", "Khoản 2"), basis("Điều 106"),
         basis("Điều 56", "Khoản 1", document=DECREE, source=DECREE_SOURCE)],
    )
