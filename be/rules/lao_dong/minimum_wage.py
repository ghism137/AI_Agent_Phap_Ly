"""Regional minimum wage check: NĐ 293/2025/NĐ-CP Điều 3 (table), Điều 4 (how it applies); in force from 01/01/2026."""

from __future__ import annotations

from decimal import Decimal
from typing import Any

from rules.lao_dong._common import basis, decimal, money, result

RULE_ID = "lao_dong.minimum_wage.regional_check"
RULE_VERSION = "2026.1"
DECREE = "Nghị định 293/2025/NĐ-CP"
DECREE_SOURCE = "DATA/Lao_Dong/nghi_dinh/293_2025_ND-CP_665866.docx"
# Điều 3 Khoản 1, verbatim from the source table: (đồng/tháng, đồng/giờ).
MINIMUMS = {"vung_1": (Decimal("5310000"), Decimal("25500")), "vung_2": (Decimal("4730000"), Decimal("22700")),
            "vung_3": (Decimal("4140000"), Decimal("20000")), "vung_4": (Decimal("3700000"), Decimal("17800"))}
PAY_FORMS = {"monthly": 0, "hourly": 1}  # Điều 4 Khoản 1, 2; other pay forms (Khoản 3) are converted, not compared here


def calculate(region: str, pay_form: str, wage: Any) -> dict[str, Any]:
    """Compare the wage with the regional minimum for its pay form; the shortfall is 0 when the wage is not below."""
    if region not in MINIMUMS:
        raise ValueError(f"region must be one of: {', '.join(MINIMUMS)}.")
    if pay_form not in PAY_FORMS:
        raise ValueError(f"pay_form must be one of: {', '.join(PAY_FORMS)}.")
    amount = decimal(wage, "wage")
    minimum = MINIMUMS[region][PAY_FORMS[pay_form]]
    table = {code: money(values[PAY_FORMS[pay_form]]) for code, values in MINIMUMS.items()}
    return result(RULE_ID, RULE_VERSION,
                  {"minimum": money(minimum), "below_minimum": amount < minimum,
                   "shortfall": money(max(minimum - amount, Decimal("0"))), "currency": "VND", "pay_form": pay_form,
                   "region_minimums": table},
                  [basis("Điều 3", "Khoản 1", document=DECREE, source=DECREE_SOURCE),
                   basis("Điều 4", "Khoản 1" if pay_form == "monthly" else "Khoản 2", document=DECREE, source=DECREE_SOURCE)])
