"""The wage options a user can pick for BLLĐ Điều 40/41 amounts: what each asks, its formula, and its WageBasis.

The law gives no day-wage formula, so every option states its own (D41); the ask-back lists them all, so a user who
does not know their entitlement can read the formulas before answering.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from decimal import Decimal

from legal_tools.base import Param
from legal_tools.formatting import money, number
from rules.lao_dong.wage_basis import BasePlusShift, ByShift, MonthlyByCalendar, MonthlyByWorkdays, WageBasis


@dataclass(frozen=True)
class WageOption:
    code: str
    label: str  # shown as the choice and in the ask-back, formula included
    params: tuple[str, ...]  # wage facts this option asks
    period_units: tuple[str, ...]  # how a period is counted (rules.lao_dong.wage_basis.Period fields)
    make: Callable[[dict[str, Decimal]], WageBasis]
    explain: Callable[[dict[str, str], dict[str, str]], str]  # (display values, period counts) -> formula with numbers


D = Decimal
OPTIONS = {o.code: o for o in (
    WageOption("monthly_workdays",
               "lương tháng cố định, tính theo ngày công: lương ngày = lương tháng ÷ số ngày công chuẩn của tháng; "
               "tiền một khoảng thời gian = lương ngày × số ngày làm việc theo lịch trong khoảng đó",
               ("monthly_wage", "standard_days"), ("workdays",),
               lambda f: MonthlyByWorkdays(D(f["monthly_wage"]), D(f["standard_days"])),
               lambda d, c: f"{d['monthly_wage']} đồng ÷ {d['standard_days']} ngày công × {c['workdays']} ngày làm việc"),
    WageOption("monthly_calendar",
               "lương tháng cố định, tính theo ngày lịch: tiền một khoảng thời gian = lương tháng ÷ 30 × số ngày lịch "
               "trong khoảng đó",
               ("monthly_wage",), ("calendar_days",),
               lambda f: MonthlyByCalendar(D(f["monthly_wage"])),
               lambda d, c: f"{d['monthly_wage']} đồng ÷ 30 × {c['calendar_days']} ngày"),
    WageOption("shift",
               "làm theo ca được xếp lịch: một tháng lương = tiền công một ca × số ca một tháng theo lịch; tiền một "
               "khoảng thời gian = tiền công một ca × số ca đã xếp lịch trong khoảng đó",
               ("shift_wage", "shifts_per_month"), ("shifts",),
               lambda f: ByShift(D(f["shift_wage"]), D(f["shifts_per_month"])),
               lambda d, c: f"{d['shift_wage']} đồng/ca × {c['shifts']} ca"),
    WageOption("base_plus_shift",
               "lương cứng cộng tiền công theo ca: một tháng lương = lương cứng + tiền công một ca × số ca một tháng; "
               "tiền một khoảng thời gian = lương cứng ÷ số ngày công chuẩn × số ngày làm việc + tiền công một ca × số ca "
               "trong khoảng đó",
               ("base_wage", "standard_days", "shift_wage", "shifts_per_month"), ("workdays", "shifts"),
               lambda f: BasePlusShift(D(f["base_wage"]), D(f["standard_days"]), D(f["shift_wage"]), D(f["shifts_per_month"])),
               lambda d, c: (f"{d['base_wage']} đồng ÷ {d['standard_days']} ngày công × {c['workdays']} ngày làm việc + "
                             f"{d['shift_wage']} đồng/ca × {c['shifts']} ca")),
)}

WAGE_PARAMS = {
    "pay_basis": Param("choice", choices={code: o.label for code, o in OPTIONS.items()},
                       ask="Tiền lương của bạn được tính theo cách nào? Chọn một cách (mỗi cách có sẵn công thức): "
                           + "; ".join(f"({i}) {o.label}" for i, o in enumerate(OPTIONS.values(), 1)) + "."),
    "monthly_wage": Param("money", unit="VND", ask="Tiền lương một tháng ghi trong hợp đồng lao động là bao nhiêu (VND)?"),
    "base_wage": Param("money", unit="VND", ask="Lương cứng một tháng ghi trong hợp đồng lao động là bao nhiêu (VND)?"),
    "standard_days": Param("count", min=0, exclusive_min=True, max=31, unit="ngày công",
                           ask="Một tháng bạn có bao nhiêu ngày công chuẩn?"),
    "shift_wage": Param("money", unit="VND/ca", ask="Tiền công một ca theo hợp đồng là bao nhiêu (VND)?"),
    "shifts_per_month": Param("count", min=0, exclusive_min=True, unit="ca",
                              ask="Theo lịch, một tháng bạn được xếp bao nhiêu ca?"),
}
# Period counts the user gives; calendar days of the notice shortfall are computed, never asked.
PERIOD_PARAMS = {
    "notice_workdays": Param("count", min=0, unit="ngày làm việc",
                             ask="Trong những ngày còn thiếu báo trước, theo lịch có bao nhiêu ngày làm việc?"),
    "notice_shifts": Param("count", min=0, unit="ca", ask="Trong những ngày còn thiếu báo trước, theo lịch có bao nhiêu ca?"),
    "off_calendar_days": Param("count", min=0, unit="ngày",
                               ask="Từ khi bị cho nghỉ trái luật, bạn đã không được làm việc bao nhiêu ngày (ngày lịch)?"),
    "off_workdays": Param("count", min=0, unit="ngày làm việc",
                          ask="Từ khi bị cho nghỉ trái luật, theo lịch bạn đã không được làm bao nhiêu ngày làm việc?"),
    "off_shifts": Param("count", min=0, unit="ca", ask="Từ khi bị cho nghỉ trái luật, theo lịch bạn đã không được làm bao nhiêu ca?"),
}
NOTICE_PARAM = {"workdays": "notice_workdays", "shifts": "notice_shifts"}  # calendar_days: computed
OFF_PARAM = {"calendar_days": "off_calendar_days", "workdays": "off_workdays", "shifts": "off_shifts"}


def shown(inputs: dict[str, str]) -> dict[str, str]:
    """Display values of the wage facts that are present (money with dots, counts with a decimal comma)."""
    out = {}
    for name, value in inputs.items():
        if name in WAGE_PARAMS and WAGE_PARAMS[name].kind == "money":
            out[name] = money(value)
        elif name in WAGE_PARAMS and WAGE_PARAMS[name].kind == "count":
            out[name] = number(value)
    return out
