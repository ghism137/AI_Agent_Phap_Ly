"""TOOLS_V2 offline tests: tool object model, night overtime (NĐ 145 Điều 57), night work (Điều 56), probation wage
(BLLĐ Điều 26), regional minimum wage (NĐ 293/2025); switch off = the 7 tools of `before-tools-oop`. No LLM."""

import os
import sys
import unittest
from decimal import Decimal
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from legal_tools.base import LegalTool, Param
from legal_tools.render import render_outcome
from legal_tools.runner import run_tool
from legal_tools.specs import V1, V2, tool_specs
from rules.lao_dong import minimum_wage, night_work, overtime, probation
from validator.checks import validate_tool

ON, OFF = {"TOOLS_V2": "1"}, {"TOOLS_V2": "0"}
OLD_TOOLS = ["lao_dong.overtime", "lao_dong.leave", "lao_dong.insurance", "lao_dong.severance", "lao_dong.job_loss",
             "dan_su.late_payment", "dan_su.deposit"]


def facts(**pairs):
    return {k: {"text": v[0], "choice": v[1]} if isinstance(v, tuple) else {"text": v, "choice": None}
            for k, v in pairs.items()}


def answer(tool, f, question):
    """Run, render and validate like rag/pipeline.py does."""
    o = run_tool(tool, f, [question])
    text = render_outcome(o)
    call = o.get("tool_call") or {"name": o["tool"], "inputs": o.get("facts", {}), "output": None, "display": {}}
    checked = validate_tool({"status": o["status"], "answer": text, "tool_call": call}, [question], tool_specs())
    return o, text, checked


class ObjectModelTests(unittest.TestCase):
    def test_registry_names_and_types(self):
        for registry in (V1, V2):
            for name, tool in registry.items():
                self.assertIsInstance(tool, LegalTool)
                self.assertEqual(name, tool.name)
                for p in tool.params.values():
                    self.assertIn(p.kind, ("money", "count", "rate", "choice", "flag", "config"))
                    if p.required_if:
                        self.assertIn(p.required_if[0], tool.params)
        self.assertEqual(list(V1), OLD_TOOLS)
        self.assertEqual(list(V2)[:7], OLD_TOOLS)

    def test_param_view_keeps_zero_minimum_and_drops_unset_fields(self):
        self.assertEqual(Param("count", ask="?", min=0).as_dict(), {"kind": "count", "ask": "?", "min": 0})

    def test_switch_off_is_the_old_tool_set_with_night_declined(self):
        with patch.dict(os.environ, OFF):
            self.assertEqual(list(tool_specs()), OLD_TOOLS)
            o = run_tool("lao_dong.overtime", facts(night=("làm ban đêm", "yes")), ["tôi làm ban đêm"])
        self.assertEqual(o["reason"], "night_overtime")


class NightOvertimeTests(unittest.TestCase):
    def test_multipliers_follow_decree_145_article_57(self):
        cases = {("weekday", False): "2.0", ("weekday", True): "2.10", ("weekly_rest", None): "2.7",
                 ("public_holiday", None): "3.9"}
        for (day, before), expected in cases.items():
            self.assertEqual(overtime.night_multiplier(day, before)[0], Decimal(expected), day)

    def test_old_formula_entry_refuses_night_and_weekday_needs_the_daytime_fact(self):
        with self.assertRaises(ValueError):
            overtime.calculate(hourly_wage=1, hours=1, day_type="weekday", night=True)
        with self.assertRaises(ValueError):
            overtime.calculate_night(hourly_wage=1, hours=1, day_type="weekday", day_overtime=None)

    def test_weekday_night_asks_whether_there_was_daytime_overtime(self):
        q = "Lương giờ 50.000 đồng, tôi làm thêm 4 giờ ban đêm vào ngày thường."
        f = facts(hourly_wage="50.000 đồng", hours="4 giờ", day_type=("ngày thường", "weekday"), night=("ban đêm", "yes"))
        with patch.dict(os.environ, ON):
            asked = run_tool("lao_dong.overtime", f, [q])
            self.assertEqual(asked["missing"], ["day_overtime"])
            q2 = q + " Ban ngày tôi có làm thêm giờ."
            o, text, checked = answer("lao_dong.overtime", {**f, **facts(day_overtime=("có làm thêm giờ", "yes"))}, q2)
        self.assertEqual(o["tool_call"]["output"]["result"]["amount"], "420000")  # 50.000 × 4 × 2,1
        self.assertIn("420.000 đồng", text)
        self.assertIn("Điều 57", text)
        self.assertTrue(checked["validation"]["ok"], checked["validation"])

    def test_weekly_rest_night_needs_no_daytime_fact(self):
        q = "Lương giờ 50.000 đồng, làm thêm 2 giờ ban đêm vào ngày nghỉ hằng tuần."
        f = facts(hourly_wage="50.000 đồng", hours="2 giờ", day_type=("ngày nghỉ hằng tuần", "weekly_rest"),
                  night=("ban đêm", "yes"))
        with patch.dict(os.environ, ON):
            o, text, checked = answer("lao_dong.overtime", f, q)
        self.assertEqual(o["tool_call"]["output"]["result"]["amount"], "270000")  # 50.000 × 2 × 2,7
        self.assertTrue(checked["validation"]["ok"], checked["validation"])

    def test_day_overtime_is_unchanged_when_on(self):
        q = "Lương giờ 100.000 đồng, tôi làm thêm 2 giờ vào ngày thường, không làm ban đêm."
        f = facts(hourly_wage="100.000 đồng", hours="2 giờ", day_type=("ngày thường", "weekday"),
                  night=("không làm ban đêm", "no"))
        with patch.dict(os.environ, OFF):
            off = render_outcome(run_tool("lao_dong.overtime", f, [q]))
        with patch.dict(os.environ, ON):
            on = render_outcome(run_tool("lao_dong.overtime", f, [q]))
        self.assertEqual(on, off)


class NewToolTests(unittest.TestCase):
    def test_rules(self):
        self.assertEqual(night_work.calculate(hourly_wage="100000", night_hours=8)["result"]["amount"], "1040000")
        self.assertEqual(probation.calculate(job_wage="10000000")["result"]["minimum"], "8500000")
        low = minimum_wage.calculate(region="vung_1", pay_form="monthly", wage="5000000")["result"]
        self.assertEqual((low["below_minimum"], low["shortfall"]), (True, "310000"))
        ok = minimum_wage.calculate(region="vung_4", pay_form="hourly", wage="20000")["result"]
        self.assertEqual((ok["below_minimum"], ok["minimum"]), (False, "17800"))

    def test_new_tools_answer_and_pass_the_validator(self):
        cases = (
            ("lao_dong.night_work", "Lương giờ 100.000 đồng, tôi làm ca đêm 8 giờ.",
             facts(hourly_wage="100.000 đồng", night_hours="8 giờ"), "1.040.000 đồng"),
            ("lao_dong.probation", "Lương chính thức 10 triệu thì thử việc tối thiểu bao nhiêu?",
             facts(job_wage="10 triệu"), "8.500.000 đồng"),
            ("lao_dong.minimum_wage", "Tôi làm ở vùng I, lương tháng 5 triệu có thấp hơn tối thiểu không?",
             facts(region=("vùng I", "vung_1"), pay_form=("lương tháng", "monthly"), wage="5 triệu"), "5.310.000"),
        )
        with patch.dict(os.environ, ON):
            for tool, q, f, shown in cases:
                o, text, checked = answer(tool, f, q)
                self.assertEqual(o["status"], "tool_result", tool)
                self.assertIn(shown, text)
                self.assertTrue(checked["validation"]["ok"], (tool, checked["validation"]))

    def test_unnamed_region_defaults_to_region_one_and_says_so(self):
        q = "Tôi làm ở Hà Nội, lương tháng 5 triệu."
        f = facts(region=("Hà Nội", "vung_2"), pay_form=("lương tháng", "monthly"), wage="5 triệu")  # a city is no region
        with patch.dict(os.environ, ON):
            o, text, checked = answer("lao_dong.minimum_wage", f, q)
        self.assertEqual(o["tool_call"]["inputs"]["region"], "vung_1")
        self.assertTrue(o["tool_call"]["output"]["result"]["region_assumed"])
        self.assertIn("mặc định Vùng I", text)
        self.assertIn("Vùng IV: 3.700.000", text)  # every region, so a user elsewhere can compare
        self.assertTrue(checked["validation"]["ok"], checked["validation"])

    def test_named_region_is_used_and_not_called_assumed(self):
        q = "Công ty ở vùng III, lương tháng 4 triệu."
        f = facts(region=("vùng III", "vung_3"), pay_form=("lương tháng", "monthly"), wage="4 triệu")
        with patch.dict(os.environ, ON):
            o, text, _ = answer("lao_dong.minimum_wage", f, q)
        self.assertEqual(o["tool_call"]["output"]["result"]["minimum"], "4140000")
        self.assertNotIn("mặc định", text)


if __name__ == "__main__":
    unittest.main()
