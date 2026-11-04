"""Money owed after an unlawful unilateral termination: BLLĐ Điều 40 (by the worker), Điều 41 (by the employer).

Notice periods: Điều 35 Khoản 1 (worker), Điều 36 Khoản 2 (employer). Whether the termination is unlawful is not
decided here; the caller states it. Wage arithmetic comes from rules/lao_dong/wage_basis.py.
"""

from __future__ import annotations

from decimal import Decimal
from typing import Any

from rules.lao_dong._common import basis, decimal, money, result
from rules.lao_dong.wage_basis import Period, WageBasis

RULE_ID = "lao_dong.unlawful_termination.compensation"
RULE_VERSION = "2026.1"
# contract type -> (minimum notice, unit); identical in Điều 35 Khoản 1 a–c and Điều 36 Khoản 2 a–c.
NOTICE = {"indefinite": (Decimal("45"), "calendar_days"), "fixed_12_36": (Decimal("30"), "calendar_days"),
          "fixed_under_12": (Decimal("3"), "workdays")}
NOTICE_CLAUSE = {"worker": ("Điều 35", "Khoản 1"), "employer": ("Điều 36", "Khoản 2")}


def notice_shortfall(contract_type: str, notice_given_days: Any) -> tuple[Decimal, str, Decimal]:
    """(required notice, its unit, days missing); "special" jobs follow a Government decree and are not covered."""
    if contract_type not in NOTICE:
        raise ValueError(f"contract_type must be one of: {', '.join(NOTICE)}.")
    required, unit = NOTICE[contract_type]
    given = decimal(notice_given_days, "notice_given_days")
    return required, unit, max(required - given, Decimal("0"))


def calculate(side: str, contract_type: str, notice_given_days: Any, wage: WageBasis, notice_period: Period,
              off_period: Period | None = None) -> dict[str, Any]:
    """Minimum amounts. worker (Điều 40 Khoản 2): half a month + wage of the days not notified.
    employer (Điều 41 Khoản 1): wage of the days not allowed to work + 2 months + wage of the days not notified."""
    if side not in NOTICE_CLAUSE:
        raise ValueError(f"side must be one of: {', '.join(NOTICE_CLAUSE)}.")
    required, unit, missing = notice_shortfall(contract_type, notice_given_days)
    month = wage.month()
    notice_pay = wage.period(notice_period) if missing else Decimal("0")
    values: dict[str, Any] = {"currency": "VND", "wage_option": wage.code, "month_wage": money(month),
                              "notice_required": str(required), "notice_unit": unit, "notice_missing": str(missing),
                              "notice_pay": money(notice_pay)}
    article, clause = NOTICE_CLAUSE[side]
    bases = [basis(article, clause)]
    if side == "worker":
        half = month / 2
        values.update({"half_month": money(half), "total": money(half + notice_pay)})
        bases.insert(0, basis("Điều 40", "Khoản 2"))
    else:
        if off_period is None:
            raise ValueError("off_period is required when the employer terminated unlawfully.")
        off_pay, two_months = wage.period(off_period), month * 2
        values.update({"off_pay": money(off_pay), "two_months": money(two_months),
                       "total": money(off_pay + two_months + notice_pay)})
        bases.insert(0, basis("Điều 41", "Khoản 1"))
    return result(RULE_ID, RULE_VERSION, values, bases)
