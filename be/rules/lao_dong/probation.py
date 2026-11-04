"""Minimum probation wage: BLLĐ Điều 26 (ít nhất 85% mức lương của công việc đó)."""

from __future__ import annotations

from decimal import Decimal
from typing import Any

from rules.lao_dong._common import basis, decimal, money, result

RULE_ID = "lao_dong.probation.minimum_wage"
RULE_VERSION = "2026.1"
MIN_SHARE = Decimal("0.85")


def calculate(job_wage: Any) -> dict[str, Any]:
    """Lowest lawful probation wage for a job paying job_wage."""
    wage = decimal(job_wage, "job_wage")
    return result(RULE_ID, RULE_VERSION,
                  {"minimum": money(wage * MIN_SHARE), "currency": "VND", "share": str(MIN_SHARE)},
                  [basis("Điều 26")])
