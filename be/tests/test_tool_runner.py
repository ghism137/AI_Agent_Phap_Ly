"""Offline checks for fact parsing, scope guards and answer text of the legal tools (no LLM)."""

import sys
import unittest
from decimal import Decimal
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from legal_tools.render import render_outcome
from legal_tools.parsing import parse_fact, parse_quantity, parse_rate
from legal_tools.runner import run_tool


def facts(**pairs):
    """name=(text, choice) or name=text."""
    return {k: {"text": v[0], "choice": v[1]} if isinstance(v, tuple) else {"text": v, "choice": None}
            for k, v in pairs.items()}


OVERTIME_Q = "Lương giờ của tôi là 100.000 đồng, tôi làm thêm 2 giờ vào ngày thường, không làm ban đêm."
OVERTIME = facts(hourly_wage="100.000 đồng", hours="2 giờ", day_type=("ngày thường", "weekday"),
                 night=("không làm ban đêm", "no"))


class ParseTests(unittest.TestCase):
    def test_vietnamese_numbers(self):
        for text, value in (("10.000.000 đồng", 10_000_000), ("15 triệu", 15_000_000), ("1,5 triệu", 1_500_000),
                            ("2 giờ", 2), ("1.5 tỷ", 1_500_000_000), ("100k", 100_000)):
            self.assertEqual(parse_quantity(text), Decimal(value), text)
        self.assertEqual(parse_quantity("1,500"), "ambiguous")
        self.assertEqual(parse_quantity("6 tháng, 15 triệu"), "ambiguous")

    def test_rate_is_normalised_by_code(self):
        self.assertEqual(parse_rate("15%"), Decimal("0.15"))
        self.assertEqual(parse_rate("15"), Decimal("0.15"))
        self.assertEqual(parse_rate("15 %/năm"), Decimal("0.15"))
        self.assertEqual(parse_rate("0.15"), "ambiguous")
        self.assertEqual(parse_rate("1,5%/tháng"), "ambiguous")

    def test_units_and_ranges(self):
        months = {"kind": "count", "min": 0, "unit": "tháng"}
        self.assertEqual(parse_fact(months, {"text": "6 năm"}, ["làm 6 năm"]), Decimal(72))
        self.assertEqual(parse_fact(months, {"text": "chưa từng nhận"}, ["tôi chưa từng nhận"]), Decimal(0))
        days = {"kind": "count", "min": 0, "exclusive_min": True, "unit": "ngày"}
        self.assertEqual(parse_fact(days, {"text": "2 tháng"}, ["chậm 2 tháng"]), "unit")
        hours = {"kind": "count", "min": 0, "exclusive_min": True, "unit": "giờ"}
        self.assertEqual(parse_fact(hours, {"text": "0 giờ"}, ["0 giờ"]), "out_of_range")

    def test_values_must_come_from_the_users_words(self):
        money = {"kind": "money", "unit": "VND"}
        self.assertEqual(parse_fact(money, {"text": "20 triệu"}, ["tôi đặt cọc 15 triệu"]), "ungrounded")
        self.assertEqual(parse_fact(money, {"text": "15  Triệu"}, ["tôi đặt cọc 15 triệu"]), Decimal(15_000_000))


class RunToolTests(unittest.TestCase):
    def test_complete_overtime_is_computed_by_the_rule(self):
        outcome = run_tool("lao_dong.overtime", OVERTIME, [OVERTIME_Q])
        self.assertEqual(outcome["status"], "tool_result")
        call = outcome["tool_call"]
        self.assertEqual(call["output"]["result"]["amount"], "300000")
        self.assertEqual(call["inputs"], {"hourly_wage": "100000", "hours": "2", "day_type": "weekday", "night": False})
        text = render_outcome(outcome)
        self.assertIn("300.000 đồng", text)
        self.assertEqual(text.count("Điều 98"), 1)

    def test_missing_facts_are_asked_together_once(self):
        outcome = run_tool("lao_dong.overtime", {}, ["Tính tiền làm thêm giờ cho tôi."])
        self.assertEqual(outcome["status"], "need_more_info")
        self.assertEqual(outcome["missing"], ["hourly_wage", "hours", "day_type", "night"])
        partial = run_tool("lao_dong.overtime", facts(hours="3 giờ"), ["tôi làm thêm 3 giờ"])
        self.assertNotIn("hours", partial["missing"])  # not asked again
        self.assertEqual(render_outcome(partial).count("?"), 3)

    def test_night_overtime_is_declined_with_its_bases(self):
        night = {**OVERTIME, "night": {"text": "làm ban đêm", "choice": "yes"}}
        outcome = run_tool("lao_dong.overtime", night, ["tôi làm ban đêm"])
        self.assertEqual((outcome["status"], outcome["reason"]), ("tool_declined", "night_overtime"))
        text = render_outcome(outcome)
        self.assertIn("Điều 57", text)
        self.assertIn("Điều 98", text)

    def test_leave_needs_seniority_and_declines_unsupported_proration(self):
        q = "Tôi làm 6 tháng, điều kiện bình thường, đã làm cho công ty 5 năm."
        base = facts(worked_months="6 tháng", category=("điều kiện bình thường", "normal"))
        self.assertEqual(run_tool("lao_dong.leave", base, [q])["missing"], ["years_with_employer"])
        declined = run_tool("lao_dong.leave", {**base, **facts(years_with_employer="5 năm")}, [q])
        self.assertEqual(declined["reason"], "leave_proration_with_seniority")
        self.assertIn("Điều 66", render_outcome(declined))
        ok = run_tool("lao_dong.leave", {**base, **facts(years_with_employer="5 năm", worked_months="12 tháng")},
                      [q + " 12 tháng"])
        self.assertEqual(ok["tool_call"]["output"]["result"]["days"], "13")

    def test_late_payment_paths(self):
        q = ("Tôi cho vay 10.000.000 đồng không lấy lãi, bên vay chậm trả 30 ngày, "
             "hai bên không thỏa thuận lãi suất chậm trả. Thỏa thuận lãi suất chậm trả 25%. Có lãi 12%.")
        common = facts(principal="10.000.000 đồng", overdue_days="30 ngày",
                       rate_agreed=("không thỏa thuận lãi suất chậm trả", "no"))
        free = run_tool("dan_su.late_payment", {**common, **facts(debt_type=("không lấy lãi", "interest_free_loan"))}, [q])
        call = free["tool_call"]
        self.assertEqual(call["output"]["result"]["annual_rate"], "0.10")
        self.assertEqual([b["article"] for b in call["extra_bases"]], ["Điều 466", "Điều 468"])
        text = render_outcome(free)
        self.assertIn("82.192 đồng", text)
        self.assertIn("365 ngày", text)
        unknown = run_tool("dan_su.late_payment", common, [q])
        self.assertEqual(unknown["missing"], ["debt_type"])
        loan = run_tool("dan_su.late_payment", {**common, **facts(debt_type=("Có lãi 12%", "interest_bearing_loan"))}, [q])
        self.assertEqual(loan["reason"], "interest_bearing_loan")
        capped = run_tool("dan_su.late_payment", {**common, **facts(debt_type=("không lấy lãi", "interest_free_loan"),
                          rate_agreed=("Thỏa thuận lãi suất chậm trả 25%", "yes"), annual_rate="25%")}, [q])
        self.assertEqual(capped["reason"], "rate_above_cap")
        message = render_outcome(capped)
        self.assertIn("25%/năm", message)
        self.assertIn("20%/năm", message)
        self.assertNotIn("0.2", message)

    def test_deposit_with_its_own_agreement_is_not_computed(self):
        q = ("Tôi đặt cọc 50.000.000 đồng, bên nhận đặt cọc từ chối bán, hai bên có thỏa thuận phạt cọc riêng. "
             "Hoặc: không có thỏa thuận riêng.")
        f = facts(deposit_amount="50.000.000 đồng", outcome=("bên nhận đặt cọc từ chối bán", "recipient_breached"))
        self.assertEqual(run_tool("dan_su.deposit", f, [q])["missing"], ["custom_agreement"])
        agreed = run_tool("dan_su.deposit", {**f, **facts(custom_agreement=("có thỏa thuận phạt cọc riêng", "yes"))}, [q])
        self.assertEqual(agreed["reason"], "custom_agreement")
        none = run_tool("dan_su.deposit", {**f, **facts(custom_agreement=("không có thỏa thuận riêng", "no"))}, [q])
        self.assertEqual(none["tool_call"]["output"]["result"]["amount_due_to_depositor"], "100000000")

    def test_a_choice_needs_words_that_support_it(self):
        q = "Tôi cho vay 10.000.000 đồng, bên vay chậm trả 30 ngày, hai bên không thỏa thuận lãi suất chậm trả."
        common = facts(principal="10.000.000 đồng", overdue_days="30 ngày",
                       rate_agreed=("không thỏa thuận lãi suất chậm trả", "no"))
        for text, choice in (("cho vay 10.000.000 đồng", "interest_bearing_loan"),
                             ("không thỏa thuận lãi suất chậm trả", "interest_free_loan"),
                             ("không thỏa thuận lãi suất chậm trả", "interest_bearing_loan")):
            outcome = run_tool("dan_su.late_payment", {**common, **facts(debt_type=(text, choice))}, [q])
            self.assertEqual((outcome["status"], outcome["missing"]), ("need_more_info", ["debt_type"]), (text, choice))
        lie = run_tool("dan_su.late_payment", {**common, **facts(debt_type=("không thỏa thuận", "not_a_loan"),
                                                                    rate_agreed=("hai bên", "no"))}, [q])
        self.assertIn("rate_agreed", lie["missing"])

    def test_insurance_without_an_approved_rate_table(self):
        outcome = run_tool("lao_dong.insurance", facts(contribution_base="10 triệu"), ["lương đóng 10 triệu"])
        self.assertEqual(outcome["reason"], "no_rate_table")

    def test_severance_amount_is_conditional(self):
        q = ("Tôi làm việc 72 tháng, trong đó 24 tháng đã đóng bảo hiểm thất nghiệp, chưa từng nhận trợ cấp thôi việc, "
             "lương bình quân 6 tháng cuối là 15.000.000 đồng, hợp đồng hết hạn.")
        f = facts(actual_worked_months="72 tháng", unemployment_insurance_months="24 tháng",
                  previously_compensated_months="chưa từng nhận", average_salary="15.000.000 đồng",
                  termination_reason=("hợp đồng hết hạn", "khoan_1"))
        outcome = run_tool("lao_dong.severance", f, [q])
        result = outcome["tool_call"]["output"]["result"]
        self.assertEqual((result["amount"], result["eligible"]), ("30000000", None))
        text = render_outcome(outcome)
        self.assertIn("Nếu bạn đủ điều kiện", text)
        self.assertIn("hợp pháp hay trái luật", text)
        self.assertIn("Khoản 1 Điều 40", text)  # basis listed from the rule's law source, not written by the LLM
        self.assertIn("Khoản 2 Điều 41", text)
        self.assertEqual(result["amount"], "30000000")  # amount unchanged


if __name__ == "__main__":
    unittest.main()
