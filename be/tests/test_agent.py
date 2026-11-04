"""Offline checks for the LangGraph agent (fake LLM answering by schema, mock retriever; no services)."""

import sys
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import agent.graph as agent_graph
import agent.nodes as agent_nodes
from agent import planner
from agent.graph import AgentRunner
from rag.pipeline import RagPipeline
from rag.prompt import RESPONSE_SCHEMA
from router.tool_router import route_tool

Q = "Lương giờ của tôi là 100.000 đồng, tôi làm thêm 2 giờ vào ngày thường, không làm ban đêm. Tiền làm thêm là bao nhiêu?"
GOOD = {"tool": "lao_dong.overtime", "facts": {
    "hourly_wage": {"text": "100.000 đồng"}, "hours": {"text": "2 giờ"},
    "day_type": {"text": "ngày thường", "choice": "weekday"}, "night": {"text": "không làm ban đêm", "choice": "no"}}}
NONE = {"tool": "none", "facts": {}}
CHUNK = {"chunk_id": "c1", "content": "Nội dung điều luật thử nghiệm.", "vector_score": 0.8, "rerank_score": 0.9,
         "metadata": {"doc_name": "Luật A", "article": "Điều 2", "source_file": "a.docx"}}
RAG = {"sufficient": True, "answer": "Theo Điều 2.", "evidence": [{"chunk_id": "c1", "quote": "Nội dung điều luật"}]}
BLOCKED = {**RAG, "answer": "Theo Điều 2, thời hạn là 230 ngày."}  # 230 is in no source: the validator blocks it
UNGROUNDED = {**RAG, "evidence": [{"chunk_id": "c1", "quote": "câu không có trong điều luật"}]}
NIGHT_Q = Q.replace("không làm ban đêm", "có làm ban đêm")
MORE = " Mỗi năm được làm thêm tối đa bao nhiêu giờ?"  # a second ask: the planner runs
NIGHT = {**GOOD, "facts": {**GOOD["facts"], "night": {"text": "có làm ban đêm", "choice": "yes"}}}


class FakeLLM:
    """Answers by the schema it is asked for; records the order of call kinds."""

    def __init__(self, tool=(), plan=(), rag=(), fail_tool=False):
        self.queues = {"tool": list(tool), "plan": list(plan), "rag": list(rag)}
        self.fail_tool, self.calls = fail_tool, []

    def generate(self, prompt, *, system_instruction, schema, reasoning_effort=None):
        kind = "rag" if schema is RESPONSE_SCHEMA else "plan" if schema is planner.SCHEMA else \
            "rewrite" if "standalone" in schema.get("properties", {}) else "tool"
        self.calls.append(kind)
        if kind == "rewrite":  # phase 1 follow-up rewrite: keep the user's message as it is
            return {"standalone": True, "rewritten": ""}
        if kind == "tool" and self.fail_tool:
            raise RuntimeError("down")
        return self.queues[kind].pop(0) if self.queues[kind] else {"steps": []} if kind == "plan" else NONE


def pipeline(llm, intent="legal_question"):
    router, retriever = Mock(), Mock()
    router.route.return_value = {"intent": intent, "domain": None, "confidence": 0.9}
    retriever.search.return_value = ([CHUNK], [CHUNK])
    return RagPipeline(router, retriever, llm, tool_router=route_tool)


class AgentTests(unittest.TestCase):
    @patch.dict("os.environ", {"QU_ENABLED": "0"})  # the trace of the old graph; QU's step is tested in test_query
    def test_single_lookup_matches_the_old_pipeline(self):
        old = pipeline(FakeLLM(rag=[RAG])).answer("Điều kiện là gì?")
        new = AgentRunner(pipeline(FakeLLM(rag=[RAG]))).answer("Điều kiện là gì?")
        for key in ("status", "answer", "citations"):
            self.assertEqual(new[key], old[key], key)
        self.assertEqual([s["node"] for s in new["steps"]], ["rewrite", "route", "split", "tool", "plan", "retrieve", "check",
                                                              "final_check"])

    def test_calculation_answers_from_the_rule_without_retrieval(self):
        rag = pipeline(FakeLLM(tool=[GOOD]))
        out = AgentRunner(rag).answer(Q)
        self.assertEqual((out["status"], out["tool_call"]["output"]["result"]["amount"]), ("tool_result", "300000"))
        rag.retriever.search.assert_not_called()

    def test_missing_facts_interrupt_then_resume_on_the_same_thread(self):
        llm = FakeLLM(tool=[{"tool": "lao_dong.overtime", "facts": {}}, GOOD])
        runner = AgentRunner(pipeline(llm))
        first = runner.answer("Tính tiền làm thêm giờ cho tôi.", thread_id="t1")
        self.assertEqual((first["status"], first["waiting_for_user"]), ("need_more_info", True))
        self.assertEqual(first["missing"], ["hourly_wage", "hours", "day_type", "night"])
        second = runner.answer("Lương giờ 100.000 đồng, làm 2 giờ ngày thường, không làm ban đêm.", thread_id="t1")
        self.assertEqual((second["status"], second["waiting_for_user"]), ("tool_result", False))
        self.assertIn("ask_user", [s["node"] for s in second["steps"]])
        third = runner.answer("Điều kiện là gì?", thread_id="t1")  # a new question: nothing carried over
        self.assertNotIn("ask_user", [s["node"] for s in third["steps"]])

    def test_multi_step_joins_the_rule_and_each_grounded_lookup(self):
        plan = {"steps": [{"action": "retrieve", "query": "Tiền làm thêm là bao nhiêu?"},
                          {"action": "retrieve", "query": "Mỗi năm làm thêm tối đa bao nhiêu giờ?"},
                          {"action": "tool", "query": None}, {"action": "answer", "query": None}]}
        rag = pipeline(FakeLLM(tool=[GOOD], plan=[plan], rag=[RAG]))
        out = AgentRunner(rag).answer(Q + MORE)
        self.assertEqual(out["status"], "tool_result")
        self.assertIn("300.000 đồng", out["answer"])
        self.assertIn('"Nội dung điều luật"', out["answer"])
        self.assertEqual(len(out["citations"]), 1)
        steps = {s["node"]: s["detail"] for s in out["steps"]}
        self.assertIn("dropped tool", steps["split"])
        self.assertEqual(steps["plan"], "1 lookup(s)")  # the rule took the first ask; only the second is looked up
        self.assertEqual(rag.retriever.search.call_args[0][0], "Mỗi năm làm thêm tối đa bao nhiêu giờ?")

    def test_each_ask_goes_to_the_tool_selector_and_resume_reroutes_only_the_tool_ask(self):
        asks = {"steps": [{"action": "retrieve", "query": "Thời hiệu khởi kiện là bao lâu?"},
                          {"action": "retrieve", "query": "Tiền làm thêm là bao nhiêu?"}]}
        llm = FakeLLM(tool=[NONE, GOOD], plan=[asks], rag=[RAG])  # ask 1: no tool; ask 2: the overtime rule
        rag = pipeline(llm)
        out = AgentRunner(rag).answer(Q + MORE)
        self.assertEqual((out["status"], out["tool_call"]["name"]), ("tool_result", "lao_dong.overtime"))
        self.assertEqual(rag.retriever.search.call_args[0][0], "Thời hiệu khởi kiện là bao lâu?")
        llm = FakeLLM(tool=[{"tool": "lao_dong.overtime", "facts": {}}, GOOD], plan=[asks], rag=[RAG])
        runner = AgentRunner(pipeline(llm))
        first = runner.answer("Tính tiền làm thêm giờ cho tôi, và thời hiệu khởi kiện là bao lâu?", thread_id="t2")
        self.assertEqual(first["status"], "need_more_info")
        second = runner.answer("Lương giờ 100.000 đồng, làm 2 giờ ngày thường, không làm ban đêm.", thread_id="t2")
        self.assertEqual(second["status"], "tool_result")
        self.assertEqual(llm.calls.count("tool"), 2)  # first ask asked back, resume re-routed it only

    def test_blocked_parts_never_reach_the_answer(self):
        def plan(n):
            return {"steps": [{"action": "retrieve", "query": f"ý {i}"} for i in range(n)]}
        cases = {  # D01: declined rule + one blocked lookup; D05: a blocked and a grounded lookup next to the rule
            "D01": (NIGHT_Q + MORE, FakeLLM(tool=[NIGHT], plan=[plan(2)], rag=[BLOCKED])),
            "D05": (NIGHT_Q + MORE, FakeLLM(tool=[NIGHT], plan=[plan(3)], rag=[BLOCKED, RAG])),
            "no tool, all blocked": ("Điều kiện là gì và thủ tục ra sao?", FakeLLM(plan=[plan(2)], rag=[BLOCKED, UNGROUNDED, BLOCKED])),
        }
        outs = {name: AgentRunner(pipeline(llm)).answer(question) for name, (question, llm) in cases.items()}
        for name, out in outs.items():
            with self.subTest(name):
                self.assertNotIn("230", out["answer"])
                self.assertNotIn("Chưa đủ căn cứ trong dữ liệu đã truy xuất", out["answer"])
                self.assertNotIn("con số", out["answer"])
                self.assertLessEqual(out["answer"].count(agent_nodes.PART_MISSING), 1)
                nodes = [s["node"] for s in out["steps"]]  # only D43's self-checked clarify may follow final_check
                self.assertEqual(nodes[nodes.index("final_check") + 1:], ["clarify"] if name == "no tool, all blocked" else [])
        self.assertIn("Để tìm đúng căn cứ", outs["no tool, all blocked"]["answer"])
        self.assertEqual(outs["D01"]["status"], "tool_declined")
        self.assertIn(agent_nodes.PART_MISSING, outs["D01"]["answer"])
        self.assertIn('"Nội dung điều luật"', outs["D05"]["answer"])  # the one grounded lookup is kept

    def test_final_check_blocks_unchecked_numbers_in_the_joined_text(self):
        from rag.reflection import EVIDENCE_HEADER
        from validator.checks import validate_final
        joined = {"answer": "Theo Điều 2, mức phạt là 7 triệu đồng." + EVIDENCE_HEADER + '\n\n"Nội dung điều luật"',
                  "citations": [{"chunk_id": "c1", "article": "Điều 2"}], "status": "answered"}
        sources = {"c1": {"content": CHUNK["content"], "doc_name": "Luật A", "doc_title": "Luật A"}}
        out = validate_final(joined, sources, ["Điều kiện là gì?"], {}, EVIDENCE_HEADER)
        self.assertEqual(out["status"], "validation_failed")
        self.assertNotIn("7", out["answer"])
        self.assertIn('"Nội dung điều luật"', out["answer"])  # verbatim quotes of valid citations stay (option c)
        ok = validate_final({**joined, "answer": joined["answer"].replace("7 triệu", "mức")}, sources, [], {}, EVIDENCE_HEADER)
        self.assertEqual(ok["status"], "answered")

    def test_question_naming_a_missing_article_is_answered_by_code(self):
        rag = pipeline(FakeLLM(rag=[RAG]))
        rag.articles = {"VBPLHN2026": {str(n) for n in range(1, 221)}}
        out = AgentRunner(rag).answer("Theo Điều 999 Bộ luật Lao động thì người lao động được gì?")
        self.assertEqual(out["status"], "insufficient_context")
        self.assertIn("không có Điều 999 của Bộ luật Lao động 2019", out["answer"])
        self.assertIn("từ Điều 1 đến Điều 220", out["answer"])
        self.assertEqual([s["node"] for s in out["steps"]], ["rewrite", "route", "reference_check"])
        rag.retriever.search.assert_not_called()
        self.assertEqual(AgentRunner(rag).answer("Điều 112 Bộ luật Lao động quy định gì?")["status"], "answered")

    def test_tool_error_falls_back_to_lookup(self):
        out = AgentRunner(pipeline(FakeLLM(rag=[RAG], fail_tool=True))).answer("Điều kiện là gì?")
        self.assertEqual(out["status"], "answered")

    def test_timeout_and_step_limit_stop_cleanly(self):
        with patch.object(agent_graph, "TIMEOUT_S", -1):
            out = AgentRunner(pipeline(FakeLLM(rag=[RAG]))).answer("Điều kiện là gì?")
        self.assertIn("quá thời gian", out["answer"])
        with patch.object(agent_graph, "RECURSION_LIMIT", 3):
            out = AgentRunner(pipeline(FakeLLM(rag=[RAG]))).answer("Điều kiện là gì?")
        self.assertEqual(out["status"], "step_limit")

    def test_api_same_response_shape_with_and_without_the_graph(self):
        from api.main import ChatRequest, chat
        for runner in (pipeline(FakeLLM(rag=[RAG])), AgentRunner(pipeline(FakeLLM(rag=[RAG])))):
            with patch("api.main.get_pipeline", return_value=runner):
                out = chat(ChatRequest(message="Điều kiện là gì?", thread_id="conv-1"))
            self.assertEqual(set(out), {"answer", "sources", "status", "steps", "thread_id", "waiting_for_user",
                                        "tool", "missing_fields", "decline_reason", "model", "form"})
            self.assertEqual(out["status"], "answered")
        self.assertEqual(out["thread_id"], "conv-1")  # the graph runner keeps the conversation id
        self.assertTrue(out["steps"])

    def test_sse_streams_steps_then_the_same_body_as_chat(self):
        import json
        from fastapi.testclient import TestClient
        from api.main import ChatRequest, app, chat

        def events(text):
            blocks = [b.split("\n") for b in text.strip().split("\n\n") if b.startswith("event:")]
            return [(lines[0][7:], json.loads(lines[1][6:])) for lines in blocks]
        body = {"message": "Tính tiền làm thêm giờ cho tôi.", "thread_id": "s1"}
        streamed = {}
        for name, make in (("graph", lambda: AgentRunner(pipeline(FakeLLM(tool=[{"tool": "lao_dong.overtime", "facts": {}}])))),
                           ("pipeline", lambda: pipeline(FakeLLM(tool=[{"tool": "lao_dong.overtime", "facts": {}}])))):
            with patch("api.main.get_pipeline", return_value=make()):
                got = streamed[name] = events(TestClient(app).post("/api/chat/stream", json=body).text)
            with patch("api.main.get_pipeline", return_value=make()):
                plain = chat(ChatRequest(**body))
            self.assertEqual(got[-1][0], "done")
            for key in ("answer", "status", "missing_fields", "waiting_for_user"):
                self.assertEqual(got[-1][1][key], plain[key], (name, key))
        steps = [d for k, d in streamed["graph"] if k == "step"]
        self.assertIn({"phase": "start", "node": "tool", "detail": ""}, steps)
        self.assertIn("end", {s["phase"] for s in steps})
        self.assertEqual([k for k, _ in streamed["pipeline"]], ["done"])  # USE_GRAPH=0: nothing to stream
        fields = plain["missing_fields"]  # ask-back form: question text and choices from legal_tools.specs
        self.assertEqual([f["name"] for f in fields], ["hourly_wage", "hours", "day_type", "night"])
        self.assertEqual(fields[2]["choices"][0], {"value": "weekday", "label": "ngày thường"})
        self.assertEqual([c["label"] for c in fields[3]["choices"]], ["Có", "Không"])
        from api.main import _tool_view  # rule table: choice codes and flags shown in the user's words
        view = _tool_view({"name": "lao_dong.overtime", "inputs": {"day_type": "public_holiday", "night": False}})
        self.assertEqual([i["value"] for i in view["inputs"]], ["ngày nghỉ lễ, tết, ngày nghỉ có hưởng lương", "Không"])
        broken = Mock()
        broken.stream.side_effect = RuntimeError("LLM down")
        with patch("api.main.get_pipeline", return_value=broken):
            got = events(TestClient(app).post("/api/chat/stream", json=body).text)
        self.assertEqual(got, [("error", {"status": 502, "message": "LLM down"})])

    def test_model_choice_uses_the_fallback_only_when_asked(self):
        from fastapi.testclient import TestClient
        from api.main import ChatRequest, app, chat
        main, fallback = FakeLLM(rag=[RAG]), FakeLLM(rag=[RAG])
        main.model, fallback.model = "gpt-5.6-sol", "openai/gpt-oss-20b"
        runner = AgentRunner(pipeline(main))
        with patch("api.main.get_pipeline", return_value=runner), patch.dict("api.main._state", {"groq": fallback}):
            used = [chat(ChatRequest(message="Điều kiện là gì?", model=m))["model"] for m in ("groq", "sol")]
            self.assertEqual(used, ["openai/gpt-oss-20b", "gpt-5.6-sol"])
            self.assertTrue(fallback.calls and main.calls)  # each answer came from the model that was picked
            self.assertIs(runner.llm, main)
            self.assertEqual(TestClient(app).post("/api/chat", json={"message": "x", "model": "gpt-4"}).status_code, 422)

    def test_multistep_eval_resumes_with_the_graph_and_with_history(self):
        import json
        from eval.run_eval import EVAL_DIR
        from eval.run_multistep import run_case
        cases = json.loads((EVAL_DIR / "golden_multistep.json").read_text(encoding="utf-8"))["cases"]
        self.assertTrue(all({"id", "question", "turns", "expect", "basis"} <= set(c) for c in cases))
        case = {"id": "X", "question": "Tính tiền làm thêm giờ cho tôi.", "turns": [Q],
                "expect": {"ask_back": True, "tool": "lao_dong.overtime", "status": "tool_result", "articles_all": ["Điều 98"]}}
        for runner in (AgentRunner(pipeline(FakeLLM(tool=[{"tool": "lao_dong.overtime", "facts": {}}, GOOD]))),
                       pipeline(FakeLLM(tool=[{"tool": "lao_dong.overtime", "facts": {}}, GOOD]))):
            rec = run_case(runner, case)
            self.assertEqual(rec["statuses"], ["need_more_info", "tool_result"])
            self.assertTrue(all(rec["checks"].values()), rec["checks"])

    def test_planner_runs_only_for_questions_with_several_asks(self):
        for q in ("Tôi làm thêm 2 giờ, lương giờ 50.000 đồng. Tôi được trả bao nhiêu, và mỗi năm được làm thêm tối đa bao nhiêu giờ?",
                  "Phải báo trước bao lâu, và khi nghỉ có được trợ cấp thôi việc không?",
                  "Đặt cọc là gì và tiền cọc được xử lý thế nào?", "Tôi nghỉ việc sau 6 năm, tôi được những gì?"):
            self.assertTrue(planner.needs_plan(q), q)
        for q in ("Tính tiền làm thêm giờ cho tôi với.", "Quyền và nghĩa vụ của người lao động là gì?",
                  "Người lao động và người sử dụng lao động thỏa thuận lương thử việc thế nào?", NIGHT_Q):
            self.assertFalse(planner.needs_plan(q), q)
        llm = FakeLLM(tool=[NIGHT])  # declined rule, one ask: no planner call and no lookup (as the pipeline)
        out = AgentRunner(pipeline(llm)).answer(NIGHT_Q)
        self.assertEqual((out["status"], llm.calls.count("plan"), llm.calls.count("rag")), ("tool_declined", 0, 0))

    def test_chitchat_and_planner_validation(self):
        self.assertEqual(AgentRunner(pipeline(FakeLLM(), intent="chitchat")).answer("Chào bạn")["status"], "chitchat")
        steps, notes = planner.validate_plan({"steps": [{"action": "retrieve", "query": "a"}] * 2 +
                                              [{"action": "retrieve", "query": f"q{i}"} for i in range(5)]}, "Q", False)
        self.assertEqual(len(steps), 3)  # duplicates removed, capped at 3 lookups
        self.assertEqual(planner.validate_plan(None, "Q", False)[0], [{"action": "retrieve", "query": "Q"}])
        self.assertEqual(planner.validate_plan(None, "Q", True)[0], [])  # the rule already answered


if __name__ == "__main__":
    unittest.main()
