"""How a contract wage turns into "one month of wage" and "the wage of a period" (BLLĐ Điều 40, 41).

The Labour Code says "tiền lương theo hợp đồng lao động trong những ngày ..." without a day-wage formula, so the user
picks the option that matches how they are paid; each option states its formula (decision D41). Pure arithmetic.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from decimal import Decimal

CALENDAR_MONTH_DAYS = Decimal("30")


@dataclass(frozen=True)
class Period:
    """One stretch of time counted in each unit an option may need (unused units stay None)."""

    calendar_days: Decimal | None = None
    workdays: Decimal | None = None
    shifts: Decimal | None = None

    def need(self, unit: str) -> Decimal:
        value = getattr(self, unit)
        if value is None:
            raise ValueError(f"This wage option needs the period in {unit}.")
        return value


class WageBasis(ABC):
    """One way of paying wages; subclasses give the month's wage and the wage of a period."""

    code: str
    period_units: tuple[str, ...]  # what a Period must carry for this option

    @abstractmethod
    def month(self) -> Decimal:
        """One month of wage under the contract (the unit of "nửa tháng", "02 tháng tiền lương")."""

    @abstractmethod
    def period(self, p: Period) -> Decimal:
        """Wage under the contract for the days/shifts of p."""


@dataclass(frozen=True)
class MonthlyByWorkdays(WageBasis):
    """Fixed monthly wage, paid by workdays: monthly ÷ standard workdays × workdays in the period."""

    monthly: Decimal
    standard_days: Decimal
    code = "monthly_workdays"
    period_units = ("workdays",)

    def month(self) -> Decimal:
        return self.monthly

    def period(self, p: Period) -> Decimal:
        return self.monthly * p.need("workdays") / self.standard_days  # multiply first: exact when it divides


@dataclass(frozen=True)
class MonthlyByCalendar(WageBasis):
    """Fixed monthly wage, by calendar days: monthly ÷ 30 × calendar days in the period."""

    monthly: Decimal
    code = "monthly_calendar"
    period_units = ("calendar_days",)

    def month(self) -> Decimal:
        return self.monthly

    def period(self, p: Period) -> Decimal:
        return self.monthly * p.need("calendar_days") / CALENDAR_MONTH_DAYS


@dataclass(frozen=True)
class ByShift(WageBasis):
    """Scheduled shifts: month = shift wage × shifts per month; period = shift wage × scheduled shifts in it."""

    shift_wage: Decimal
    shifts_per_month: Decimal
    code = "shift"
    period_units = ("shifts",)

    def month(self) -> Decimal:
        return self.shift_wage * self.shifts_per_month

    def period(self, p: Period) -> Decimal:
        return self.shift_wage * p.need("shifts")


@dataclass(frozen=True)
class BasePlusShift(WageBasis):
    """Fixed base plus shift pay: month = base + shift wage × shifts per month;
    period = base ÷ standard workdays × workdays + shift wage × shifts in it."""

    base: Decimal
    standard_days: Decimal
    shift_wage: Decimal
    shifts_per_month: Decimal
    code = "base_plus_shift"
    period_units = ("workdays", "shifts")

    def month(self) -> Decimal:
        return self.base + self.shift_wage * self.shifts_per_month

    def period(self, p: Period) -> Decimal:
        return self.base * p.need("workdays") / self.standard_days + self.shift_wage * p.need("shifts")
