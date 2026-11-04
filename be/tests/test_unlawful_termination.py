"""Unlawful termination tool (BLLĐ Điều 40, 41) with user-chosen wage options (D41); TOOLS_V2=1. No LLM."""

import os
import sys
import unittest
from decimal import Decimal
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from legal_tools.render import render_outcome
from legal_tools.runner import run_tool
from legal_tools.specs import tool_specs
from rules.lao_dong.unlawful_termination import notice_shortfall
from rules.lao_dong.wage_basis import BasePlusShift, ByShift, MonthlyByCalendar, MonthlyByWorkdays, Period
from validator.checks import validate_tool

TOOL = "lao_dong.unlawful_termination"
WORKER_Q = "Tôi nghỉ ngang, hợp đồng không xác định thời hạn, báo trước 15 ngày, lương tháng 9 triệu."


def facts(**pairs):
    return {k: {"text": v[0], "choice": v[1]} if isinstance(v, tuple) else {"text": v, "choice": None}
            for k, v in pairs.items()}


WORKER = facts(side=("nghỉ ngang", "worker"), contract_type=("hợp đồng không xác định thời hạn", "indefinite"),
               notice_given_days="báo trước 15 ngày", monthly_wage="9 triệu")


def run(f, q):
    with patch.dict(os.environ, {"TOOLS_V2": "1"}):
        o = run_tool(TOOL, f, [q])
        text = render_outcome(o)
        call = o.get("tool_call") or {"name": o["tool"], "inputs": o.get("facts", {}), "output": None,
                                      "display": o.get("display", {})}
        checked = validate_tool({"status": o["status"], "answer": text, "tool_call": call}, [q], tool_specs())
    return o, text, checked["validation"]


class WageOptionTests(unittest.TestCase):
    def test_each_option_month_and_period(self):
        p = Period(calendar_days=Decimal(30), workdays=Decimal(26), shifts=Decimal(20))
        cases = ((MonthlyByWorkdays(Decimal(9_000_000), Decimal(26)), 9_000_000, 9_000_000),
                 (MonthlyByCalendar(Decimal(9_000_000)), 9_000_000, 9_000_000),
                 (ByShift(Decimal(300_000), Decimal(26)), 7_800_000, 6_000_000),
                 (BasePlusShift(Decimal(5_200_000), Decimal(26), Decimal(100_000), Decimal(26)), 7_800_000, 7_200_000))
        for basis, month, period in cases:
            self.assertEqual((basis.month(), basis.period(p)), (Decimal(month), Decimal(period)), basis.code)

    def test_a_period_without_the_needed_unit_is_an_error(self):
        with self.assertRaises(ValueError):
            ByShift(Decimal(1), Decimal(1)).period(Period(calendar_days=Decimal(3)))

    def test_notice_periods_of_articles_35_and_36(self):
        self.assertEqual(notice_shortfall("indefinite", 15), (45, "calendar_days", 30))
        self.assertEqual(notice_shortfall("fixed_12_36", 40), (30, "calendar_days", 0))
        self.assertEqual(notice_shortfall("fixed_under_12", 1), (3, "workdays", 2))


class AskRoundTests(unittest.TestCase):
    def test_nothing_known_asks_the_start_facts_and_lists_every_formula(self):
        o, text, verdict = run(facts(side=("nghỉ ngang", "worker")), "Tôi nghỉ ngang thì phải đền bao nhiêu?")
        self.assertEqual(o["missing"], ["contract_type", "notice_given_days", "pay_basis"])
        self.assertEqual(text.count("÷"), 3)  # the four options' formulas are in the question
        self.assertTrue(verdict["ok"], verdict)

    def test_known_notice_is_explained_before_asking_the_option(self):
        o, text, verdict = run(WORKER, WORKER_Q)
        self.assertEqual(o["missing"], ["pay_basis"])
        self.assertIn("tối thiểu là 45 ngày; đã báo trước 15 ngày nên còn thiếu 30 ngày", text)
        self.assertTrue(verdict["ok"], verdict)

    def test_workdays_option_then_asks_workdays_inside_the_missing_days(self):
        f = {**WORKER, **facts(pay_basis=("ngày công", "monthly_workdays"), standard_days="26 ngày công")}
        o, _, _ = run(f, WORKER_Q + " Tính theo ngày công, 26 ngày công.")
        self.assertEqual(o["missing"], ["notice_workdays"])

    def test_more_workdays_than_missing_days_is_asked_again(self):
        q = WORKER_Q + " Tính theo ngày công, 26 ngày công, có 40 ngày làm việc."
        f = {**WORKER, **facts(pay_basis=("ngày công", "monthly_workdays"), standard_days="26 ngày công",
                               notice_workdays="40 ngày làm việc")}
        o, _, _ = run(f, q)
        self.assertEqual((o["missing"], o["problems"]), (["notice_workdays"], {"notice_workdays": "out_of_range"}))

    def test_short_contract_counts_workdays_itself(self):
        q = "Tôi nghỉ ngang, hợp đồng 6 tháng, báo trước 1 ngày, lương tháng 9 triệu, ngày công, 26 ngày công."
        f = facts(side=("nghỉ ngang", "worker"), contract_type=("hợp đồng 6 tháng", "fixed_under_12"),
                  notice_given_days="báo trước 1 ngày", monthly_wage="9 triệu",
                  pay_basis=("ngày công", "monthly_workdays"), standard_days="26 ngày công")
        o, text, verdict = run(f, q)
        self.assertEqual(o["tool_call"]["output"]["result"]["total"], "5192307.692307692307692307692")
        self.assertIn("9.000.000 đồng ÷ 26 ngày công × 2 ngày làm việc", text)
        self.assertTrue(verdict["ok"], verdict)


class ResultTests(unittest.TestCase):
    def test_worker_calendar_option(self):
        q = WORKER_Q + " Tính theo ngày lịch chia 30."
        o, text, verdict = run({**WORKER, **facts(pay_basis=("ngày lịch chia 30", "monthly_calendar"))}, q)
        self.assertEqual(o["tool_call"]["output"]["result"]["total"], "13500000")  # 4,5tr + 9tr ÷ 30 × 30
        self.assertIn("13.500.000 đồng", text)
        self.assertTrue(verdict["ok"], verdict)

    def test_employer_shift_option(self):
        q = ("Công ty đuổi việc tôi trái luật không báo trước, hợp đồng 24 tháng, làm theo ca, 300 nghìn một ca, 26 ca một "
             "tháng; trong 30 ngày đó có 26 ca; tôi đã nghỉ 52 ca.")
        f = facts(side=("Công ty đuổi việc tôi trái luật", "employer"), contract_type=("hợp đồng 24 tháng", "fixed_12_36"),
                  notice_given_days="không báo trước", pay_basis=("làm theo ca", "shift"), shift_wage="300 nghìn một ca",
                  shifts_per_month="26 ca một tháng", notice_shifts="có 26 ca", off_shifts="nghỉ 52 ca")
        o, text, verdict = run(f, q)
        r = o["tool_call"]["output"]["result"]
        self.assertEqual((r["off_pay"], r["two_months"], r["notice_pay"], r["total"]),
                         ("15600000", "15600000", "7800000", "39000000"))
        self.assertIn("ít nhất 15.600.000 đồng (Khoản 3 Điều 41)", text)
        self.assertTrue(verdict["ok"], verdict)

    def test_base_plus_shift_option(self):
        q = ("Công ty cho tôi nghỉ trái luật, báo trước 30 ngày, hợp đồng không xác định thời hạn, lương cứng 5,2 triệu, "
             "26 ngày công, 100 nghìn một ca, 26 ca một tháng, thiếu 15 ngày có 13 ngày làm việc và 13 ca, đã nghỉ 26 ngày "
             "làm việc, 26 ca.")
        f = facts(side=("cho tôi nghỉ trái luật", "employer"), contract_type=("không xác định thời hạn", "indefinite"),
                  notice_given_days="báo trước 30 ngày", pay_basis=("lương cứng", "base_plus_shift"),
                  base_wage="lương cứng 5,2 triệu", standard_days="26 ngày công", shift_wage="100 nghìn một ca",
                  shifts_per_month="26 ca một tháng", notice_workdays="13 ngày làm việc", notice_shifts="13 ca",
                  off_workdays="26 ngày làm việc", off_shifts="26 ca")
        o, _, verdict = run(f, q)
        r = o["tool_call"]["output"]["result"]
        self.assertEqual((r["month_wage"], r["notice_pay"], r["off_pay"], r["total"]),
                         ("7800000", "3900000", "7800000", "27300000"))
        self.assertTrue(verdict["ok"], verdict)

    def test_declines(self):
        o, _, _ = run({**WORKER, **facts(contract_type=("nghề đặc thù", "special"))}, WORKER_Q + " nghề đặc thù")
        self.assertEqual(o["reason"], "special_notice_period")
        o, _, _ = run({**WORKER, **facts(notice_given_days="báo trước 45 ngày")}, WORKER_Q + " báo trước 45 ngày")
        self.assertEqual(o["reason"], "notice_sufficient")


if __name__ == "__main__":
    unittest.main()
