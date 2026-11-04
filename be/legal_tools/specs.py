"""Registry of the legal tools: one LegalTool object per tool (legal_tools/base.py).

tool_specs() is the plain-dict view of the same objects, read by the tool selector, the validator and the API.
TOOLS_V2=1 (read on every question, default 0) computes night overtime and adds night work, probation wage,
regional minimum wage and unlawful-termination amounts; 0 keeps the 7 tools of tag `before-tools-oop` exactly.
"""

from __future__ import annotations

import os

from legal_tools.base import LegalTool
from legal_tools.dan_su.deposit import Deposit
from legal_tools.dan_su.late_payment import LatePayment
from legal_tools.lao_dong.insurance import Insurance
from legal_tools.lao_dong.job_loss import JobLoss
from legal_tools.lao_dong.leave import Leave
from legal_tools.lao_dong.minimum_wage import MinimumWage
from legal_tools.lao_dong.night_overtime import NightAwareOvertime
from legal_tools.lao_dong.night_work import NightWork
from legal_tools.lao_dong.overtime import Overtime
from legal_tools.lao_dong.probation import Probation
from legal_tools.lao_dong.severance import Severance
from legal_tools.lao_dong.unlawful_termination import UnlawfulTermination

# Order matters: it is the order of the selector's tool list and enum.
_SHARED = (Leave(), Insurance(), Severance(), JobLoss(), LatePayment(), Deposit())
V1: dict[str, LegalTool] = {t.name: t for t in (Overtime(), *_SHARED)}
V2: dict[str, LegalTool] = {t.name: t for t in (NightAwareOvertime(), *_SHARED, NightWork(), Probation(), MinimumWage(),
                                                   UnlawfulTermination())}


def tools_v2_enabled() -> bool:
    return os.getenv("TOOLS_V2", "0") == "1"


def active_tools() -> dict[str, LegalTool]:
    return V2 if tools_v2_enabled() else V1


def tool_specs() -> dict[str, dict]:
    return {name: tool.spec for name, tool in active_tools().items()}


def asked_params(tool: str, facts: dict) -> list[str]:
    """Parameters the user must supply, in schema order; conditional ones only when their condition holds."""
    return active_tools()[tool].asked_params(facts)
