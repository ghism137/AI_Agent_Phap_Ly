"""Offline checks for the tool router and the pipeline's tool path (mock LLM, no network)."""

import sys
import unittest
from pathlib import Path
from unittest.mock import Mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from rag.pipeline import RagPipeline
from router.tool_router import response_schema, route_tool

Q = "Lương giờ của tôi là 100.000 đồng, tôi làm thêm 2 giờ vào ngày thường, không làm ban đêm. Tiền làm thêm là bao nhiêu?"
GOOD = {"tool": "lao_dong.overtime", "facts": {
    "hourly_wage": {"text": "100.000 đồng"}, "hours": {"text": "2 giờ"},
    "day_type": {"text": "ngày thường", "choice": "weekday"}, "night": {"text": "không làm ban đêm", "choice": "no"}}}
RAG_REPLY = {"sufficient": True, "answer": "Theo Điều 2.", "evidence": [{"chunk_id": "c1", "quote": "Nội dung"}]}
CHUNK = {"chunk_id": "c1", "content": "Nội dung điều luật", "vector_score": 0.8, "rerank_score": 0.9,
         "metadata": {"doc_name": "Luật A", "article": "Điều 2", "source_file": "a.docx"}}


def pipeline(*replies, intent="legal_question"):
    router, retriever, llm = Mock(), Mock(), Mock()
    router.route.return_value = {"intent": intent, "domain": None, "confidence": 0.9}
    retriever.search.return_value = ([CHUNK], [CHUNK])
    llm.generate.side_effect = list(replies)
    return RagPipeline(router, retriever, llm, tool_router=route_tool), llm


class ToolRouterTests(unittest.TestCase):
    def test_schema_is_strict_and_lists_every_tool_plus_none(self):
        schema = response_schema()
        self.assertFalse(schema["additionalProperties"])
        self.assertEqual(len(schema["properties"]["tool"]["enum"]), 8)
        self.assertIn("none", schema["properties"]["tool"]["enum"])
        night = schema["properties"]["facts"]["properties"]["night"]
        self.assertEqual(night["properties"]["choice"]["enum"], ["yes", "no", None])

    def test_lowest_reasoning_effort_and_one_call_when_valid(self):
        llm = Mock()
        llm.generate.return_value = GOOD
        route = route_tool(Q, [Q], llm)
        self.assertEqual((route["tool"], route["attempts"], route["problems"]), ("lao_dong.overtime", 1, []))
        self.assertEqual(llm.generate.call_args.kwargs["reasoning_effort"], "none")

    def test_prompt_sends_general_rule_questions_to_rag(self):
        from router.tool_router import SYSTEM_INSTRUCTION
        for phrase in ("được tính thế nào", "xử lý ra sao", "ít nhất bằng bao nhiêu phần trăm", "có được trợ cấp không"):
            self.assertIn(phrase, SYSTEM_INSTRUCTION)

    def test_invented_value_is_retried_once_then_asked(self):
        bad = {"tool": "lao_dong.overtime", "facts": {"hourly_wage": {"text": "120.000 đồng"}}}
        llm = Mock()
        llm.generate.side_effect = [bad, bad]
        route = route_tool(Q, [Q], llm)
        self.assertEqual((route["attempts"], route["problems"]), (2, ["hourly_wage: ungrounded"]))
        self.assertIn("Lần trước có lỗi", llm.generate.call_args.args[0])

    def test_invalid_output_twice_means_no_tool(self):
        llm = Mock()
        llm.generate.side_effect = [None, {"tool": "lao_dong.unknown"}]
        self.assertIsNone(route_tool(Q, [Q], llm)["tool"])


class PipelineToolPathTests(unittest.TestCase):
    def test_calculation_is_answered_by_the_rule(self):
        rag, llm = pipeline(GOOD)
        result = rag.answer(Q)
        self.assertEqual(result["status"], "tool_result")
        self.assertEqual(result["tool_call"]["output"]["result"]["amount"], "300000")
        self.assertIn("300.000 đồng", result["answer"])
        self.assertEqual(llm.generate.call_count, 1)  # no RAG generation for a computed answer
        rag.retriever.search.assert_not_called()  # nor the slow retrieval/rerank

    def test_missing_facts_ask_back_with_the_chosen_tool(self):
        rag, _ = pipeline({"tool": "lao_dong.overtime", "facts": {}})
        result = rag.answer("Tính tiền làm thêm giờ cho tôi.")
        self.assertEqual((result["status"], result["tool_call"]["name"]), ("need_more_info", "lao_dong.overtime"))
        self.assertEqual(result["missing"], ["hourly_wage", "hours", "day_type", "night"])

    def test_pure_lookup_and_no_matching_tool_go_to_rag(self):
        for question in ("Điều kiện có hiệu lực của hợp đồng dân sự là gì?", "Tính thuế thu nhập cá nhân của tôi."):
            rag, llm = pipeline({"tool": "none", "facts": {}}, RAG_REPLY)
            result = rag.answer(question)
            self.assertEqual(result["status"], "answered", question)
            self.assertNotIn("tool_call", result)
            self.assertIsNone(result["tool_route"]["tool"])
            rag.retriever.search.assert_called_once()
            self.assertEqual(rag.router.route.call_count, 1)  # routed once, reused for retrieval

    def test_answer_to_an_ask_back_uses_facts_from_earlier_user_turns(self):
        history = [{"role": "user", "content": "Tính tiền làm thêm giờ, lương giờ của tôi là 100.000 đồng."},
                   {"role": "assistant", "content": "Bạn làm thêm bao nhiêu giờ, vào ngày nào, có ban đêm không?"}]
        rag, _ = pipeline({"standalone": False, "rewritten": "Lương giờ 100.000 đồng, làm thêm 2 giờ ngày thường, "
                                                             "không làm ban đêm, tiền làm thêm là bao nhiêu?"}, GOOD)
        result = rag.answer("2 giờ ngày thường, không làm ban đêm", history=history)
        self.assertEqual(result["status"], "tool_result")


if __name__ == "__main__":
    unittest.main()
