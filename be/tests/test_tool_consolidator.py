"""TOOL_CONSOLIDATE offline tests (D42): two-step selector, per-tool schema, memory across ask-back rounds, conflicts,
QU hints; off = the old single-call selector. Mock LLM, no network."""

import os
import sys
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from legal_tools.render import render_outcome
from legal_tools.runner import run_tool
from legal_tools.specs import tool_specs
from rag.pipeline import RagPipeline
from router.tool_consolidator import consolidate, extract_schema
from validator.checks import validate_tool

ON = {"TOOL_CONSOLIDATE": "1", "TOOLS_V2": "1"}
T = "lao_dong.unlawful_termination"
MSGS = ["Em làm công ty được 2 năm rồi, hợp đồng ký 3 năm.", "Lương em 9 triệu, mỗi tháng 26 công.",
        "Giờ em nghỉ luôn không báo thì phải đền bao nhiêu?"]


def llm(*replies):
    m = Mock()
    m.generate.side_effect = list(replies)
    return m


def fact(text=None, choice=None, conflict=None):
    return {"text": text, "choice": choice, "conflict": conflict}


SCATTERED = {"facts": {"side": fact("nghỉ luôn không báo", "worker"), "contract_type": fact("hợp đồng ký 3 năm", "fixed_12_36"),
                       "notice_given_days": fact("không báo"), "monthly_wage": fact("9 triệu"),
                       "standard_days": fact("26 công")}}


class ConsolidatorTests(unittest.TestCase):
    def test_two_steps_and_only_the_chosen_tools_facts(self):
        with patch.dict(os.environ, ON):
            m = llm({"tool": T}, SCATTERED)
            route = consolidate(MSGS[2], MSGS, m, hints=["đơn phương chấm dứt hợp đồng lao động"])
            schema = extract_schema(T)["properties"]["facts"]["properties"]
        self.assertEqual((route["tool"], route["problems"], m.generate.call_count), (T, [], 2))
        self.assertNotIn("hourly_wage", schema)  # another tool's fact is not offered
        self.assertIn("conflict", schema["monthly_wage"]["properties"])
        self.assertIn("đơn phương chấm dứt hợp đồng lao động", m.generate.call_args_list[0].args[0])
        self.assertTrue(all(c.kwargs["reasoning_effort"] == "none" for c in m.generate.call_args_list))

    def test_scattered_messages_reach_the_tool_and_only_the_wage_option_is_asked(self):
        with patch.dict(os.environ, ON):
            route = consolidate(MSGS[2], MSGS, llm({"tool": T}, SCATTERED))
            o = run_tool(T, route["facts"], MSGS)
        self.assertEqual(o["missing"], ["pay_basis"])
        self.assertEqual(o["facts"]["contract_type"], "fixed_12_36")

    def test_none_is_one_call(self):
        with patch.dict(os.environ, ON):
            m = llm({"tool": "none"})
            route = consolidate("Đặt cọc là gì?", ["Đặt cọc là gì?"], m)
        self.assertEqual((route["tool"], m.generate.call_count), (None, 1))

    def test_confirmed_facts_survive_a_round_that_misses_them(self):
        answer = "Tính theo ngày lịch."
        texts = [*MSGS, answer]
        known = {"tool": T, "facts": SCATTERED["facts"]}
        with patch.dict(os.environ, ON):
            m = llm({"tool": T}, {"facts": {"pay_basis": fact("ngày lịch", "monthly_calendar")}})
            route = consolidate(MSGS[2], texts, m, known=known)
            o = run_tool(T, route["facts"], texts)
        self.assertIn(f"Công cụ đang dùng ở lượt trước: {T}", m.generate.call_args_list[0].args[0])
        self.assertIn("Dữ kiện đã xác nhận ở lượt trước", m.generate.call_args_list[1].args[0])
        self.assertEqual(o["status"], "tool_result")
        self.assertEqual(o["tool_call"]["output"]["result"]["total"], "13500000")  # 4,5tr + 9tr ÷ 30 × 30

    def test_conflicting_values_are_asked_back_with_both_phrases(self):
        texts = [*MSGS, "À lương thực nhận của em là 10 triệu."]
        facts = {**SCATTERED["facts"], "monthly_wage": fact(None, None, ["9 triệu", "10 triệu"]),
                 "pay_basis": fact("ngày lịch", "monthly_calendar")}
        texts[-1] += " Tính theo ngày lịch."
        with patch.dict(os.environ, ON):
            o = run_tool(T, facts, texts)
            text = render_outcome(o)
            call = {"name": o["tool"], "inputs": o.get("facts", {}), "output": None, "display": o.get("display", {})}
            verdict = validate_tool({"status": o["status"], "answer": text, "tool_call": call}, texts, tool_specs())
        self.assertEqual((o["missing"], o["problems"]), (["monthly_wage"], {"monthly_wage": "conflict"}))
        self.assertIn('"9 triệu" / "10 triệu"', text)
        self.assertTrue(verdict["validation"]["ok"], verdict["validation"])

    def test_a_conflict_needs_two_grounded_different_values(self):
        for conflict in (["9 triệu", "9.000.000 đồng"], ["9 triệu", "12 triệu"]):  # same value; one not in the messages
            facts = {**SCATTERED["facts"], "monthly_wage": fact("9 triệu", None, conflict)}
            with patch.dict(os.environ, ON):
                o = run_tool(T, facts, MSGS + ["tức là 9.000.000 đồng"])
            self.assertNotIn("monthly_wage", o.get("problems", {}), conflict)

    def test_switch_off_uses_the_injected_single_call_router(self):
        router = Mock(return_value={"tool": None, "facts": {}, "problems": [], "attempts": 1, "error": None,
                                    "latency_s": 0})
        p = RagPipeline(Mock(), Mock(), Mock(), tool_router=router)
        with patch.dict(os.environ, {"TOOL_CONSOLIDATE": "0"}), patch("rag.pipeline.consolidate") as two_step:
            self.assertIsNone(p.answer_with_tool("q", "q", [], {}, known={"tool": T}, hints=["x"]))
        router.assert_called_once()
        two_step.assert_not_called()

    def test_switch_on_bypasses_the_injected_router(self):
        router = Mock()
        p = RagPipeline(Mock(), Mock(), llm({"tool": "none"}), tool_router=router)
        with patch.dict(os.environ, ON):
            self.assertIsNone(p.answer_with_tool("Đặt cọc là gì?", "Đặt cọc là gì?", [], {}))
        router.assert_not_called()


class AgentWiringTests(unittest.TestCase):
    def test_resume_passes_last_reading_and_qu_terms(self):
        from agent.nodes import Nodes
        p = Mock()
        p.answer_with_tool.return_value = None
        route = {"tool": T, "facts": SCATTERED["facts"]}
        state = {"query": "q", "route": {}, "question": "q", "rewrite": {}, "asks": ["q"], "tool_ask": "q",
                 "tool_result": {"tool_route": route}, "user_answers": ["Tính theo ngày lịch."],
                 "understanding": {"terms": ["đơn phương chấm dứt hợp đồng lao động"]}}
        Nodes(p).tool(state)
        kwargs = p.answer_with_tool.call_args.kwargs
        self.assertEqual((kwargs["known"], kwargs["hints"]), (route, ["đơn phương chấm dứt hợp đồng lao động"]))
        Nodes(p).tool({**state, "tool_ask": None, "understanding": None})  # first round: nothing to remember
        self.assertEqual((p.answer_with_tool.call_args.kwargs["known"], p.answer_with_tool.call_args.kwargs["hints"]),
                         (None, None))


if __name__ == "__main__":
    unittest.main()
