"""Job-loss allowance tool (BLLĐ Điều 47)."""

from __future__ import annotations

from legal_tools.lao_dong._benefit import TerminationBenefit
from rules.lao_dong.job_loss import calculate


class JobLoss(TerminationBenefit):
    name = "lao_dong.job_loss"
    description = "Trợ cấp mất việc làm (BLLĐ Điều 47)."
    article, label = "Điều 47", "trợ cấp mất việc làm"
    formula = "× một tháng lương, ít nhất bằng {min_months} tháng lương"
    rule = staticmethod(calculate)
