"""Phase QU offline tests: query understanding (terms, references, missing topics, intent cascade, retriever wrapper,
graph switch). No Qdrant, no models, no LLM."""

import os
import sys
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from query.intent import IntentClassifier, checked_normalization
from query.refs import direct_refs
from query.retriever import UnderstandingRetriever, checked_variants, rrf
from query.scope import out_of_scope
from query.terms import expand, legal_terms

ARTICLES = {"VBPLHN2026": {"35", "36", "113"}, "91_2015_QH13_296215": {"328"}}
ON = {"QU_ENABLED": "1", "QU_MULTIQUERY": "0"}


def chunk(cid, article="Điều 1"):
    return {"chunk_id": cid, "score": 0.5, "vector_score": 0.5, "rerank_score": None, "content": f"nội dung {cid}",
            "metadata": {"doc_name": "VBPLHN2026", "article": article}}


class TermsRefsScopeTests(unittest.TestCase):
    def test_everyday_words_get_legal_terms_once(self):
        self.assertEqual(legal_terms("Tôi được nghỉ phép năm mấy ngày?"), ["nghỉ hằng năm"])
        self.assertEqual(legal_terms("Nghỉ hằng năm bao nhiêu ngày?"), [])                    # already legal wording
        self.assertEqual(legal_terms("Thủ tục khởi kiện thế nào?"), [])                        # "kiện" inside "khởi kiện"
        self.assertEqual(expand("tăng ca ngày lễ"), "tăng ca ngày lễ (thuật ngữ: làm thêm giờ)")
        self.assertEqual(expand("Điều kiện là gì?"), "Điều kiện là gì?")                      # not "kiện" = sue
        self.assertEqual(legal_terms("Tôi muốn kiện công ty"), ["khởi kiện"])

    def test_direct_reference_needs_one_document_and_existing_articles(self):
        self.assertEqual(direct_refs("Điều 35 Bộ luật Lao động quy định gì?", ARTICLES), [("VBPLHN2026", "35")])
        self.assertEqual(direct_refs("Điều 35 và Điều 36 Bộ luật Lao động khác nhau thế nào?", ARTICLES),
                         [("VBPLHN2026", "35"), ("VBPLHN2026", "36")])
        self.assertEqual(direct_refs("Điều 35 quy định gì?", ARTICLES), [])                    # no document named
        self.assertEqual(direct_refs("Điều 999 Bộ luật Lao động?", ARTICLES), [])              # missing: D32 answers it
        self.assertEqual(direct_refs("Điều 35 Bộ luật Lao động và Điều 328 Bộ luật Dân sự", ARTICLES), [])  # two docs
        self.assertEqual(direct_refs("Điều 35 Bộ luật Lao động", None), [])

    def test_missing_topic_is_narrow(self):
        self.assertEqual(out_of_scope("Điều kiện hưởng trợ cấp thất nghiệp là gì?")["id"], "unemployment_benefit")
        self.assertEqual(out_of_scope("Thủ tục nhận bảo hiểm thất nghiệp thế nào?")["id"], "unemployment_benefit")
        self.assertIsNone(out_of_scope("Doanh nghiệp trốn đóng bảo hiểm thất nghiệp bị phạt bao nhiêu?"))  # NĐ 283/2026
        self.assertIsNone(out_of_scope("Trợ cấp mất việc làm tính thế nào?"))
        self.assertNotRegex(out_of_scope("trợ cấp thất nghiệp")["answer"], r"\d")              # nothing to validate


class IntentTests(unittest.TestCase):
    def classifier(self, margin, llm=None):
        clf = IntentClassifier(embedder=None, llm=llm)
        clf.margin = lambda q: margin
        return clf

    def test_cascade_keywords_embedding_then_llm(self):
        self.assertEqual(self.classifier(-1).classify("Mẫu số 01 gồm những gì?")["by"], "keywords")
        self.assertEqual(self.classifier(0.3).classify("phiếu đăng kí dự tuyển")["form"], True)
        self.assertEqual(self.classifier(-0.2).classify("Thời hạn kháng cáo?")["by"], "embedding")
        llm = Mock()
        llm.generate.return_value = {"form_request": True, "normalized": "Xin cái đơn để hưởng chế độ bệnh nghề nghiệp"}
        out = self.classifier(0.1, llm).classify("Xin cái đơn để hưởng chế độ bệnh nghề nghiệp")
        self.assertEqual((out["form"], out["by"], out["normalized"]), (True, "llm", None))       # unchanged text: None
        llm.generate.side_effect = RuntimeError("down")
        self.assertEqual(self.classifier(0.1, llm).classify("Xin cái đơn")["by"], "llm_error")

    def test_spelling_fix_is_kept_only_when_close_and_without_new_numbers(self):
        self.assertEqual(checked_normalization("viết đơn xin hộ trợ thất nghiệp", "viết đơn xin hỗ trợ thất nghiệp"),
                         "viết đơn xin hỗ trợ thất nghiệp")
        self.assertIsNone(checked_normalization("mẫu đơn", "mẫu đơn số 10"))                     # a new number
        self.assertIsNone(checked_normalization("xin mẫu", "Bạn cần mẫu đề nghị hưởng trợ cấp thất nghiệp"))  # rewritten


class RetrieverTests(unittest.TestCase):
    def wrapper(self, llm=None):
        base = Mock()
        base.search.return_value = (["t20"], ["t5"])
        base.reranker.score = lambda q, texts: [float(len(t)) for t in texts]
        return UnderstandingRetriever(base, Mock(), ARTICLES, llm=llm), base

    def test_switch_off_passes_the_query_through(self):
        r, base = self.wrapper()
        with patch.dict(os.environ, {"QU_ENABLED": "0"}):
            self.assertEqual(r.search("tăng ca ngày lễ", domain="lao_dong"), (["t20"], ["t5"]))
        base.search.assert_called_once_with("tăng ca ngày lễ", domain="lao_dong")

    def test_terms_are_appended_and_articles_fetched_directly(self):
        r, base = self.wrapper()
        with patch.dict(os.environ, ON):
            r.search("tăng ca ngày lễ")
            base.search.assert_called_once_with("tăng ca ngày lễ (thuật ngữ: làm thêm giờ)")
            with patch("query.retriever.fetch_articles", return_value=[chunk("a"), chunk("b")]) as fetch:
                top_20, top_5 = r.search("Điều 35 Bộ luật Lao động quy định gì?")
        fetch.assert_called_once()
        self.assertEqual((r.last_route, [c["chunk_id"] for c in top_5]), ("direct", ["a", "b"]))  # ≤ 5: no rerank
        self.assertEqual(base.search.call_count, 1)

    def test_multi_query_fuses_and_reranks_once(self):
        llm = Mock()
        llm.generate.return_value = {"queries": ["đơn phương chấm dứt hợp đồng lao động", "bồi thường 99 triệu"]}
        r, base = self.wrapper(llm)
        base.retriever.search.side_effect = [[chunk("a"), chunk("b")], [chunk("b"), chunk("c")]]
        with patch.dict(os.environ, {**ON, "QU_MULTIQUERY": "1"}):
            top_20, top_5 = r.search("bị đuổi việc có được bồi thường không")
        self.assertEqual(base.retriever.search.call_count, 2)                     # the variant with "99" was dropped
        self.assertEqual([c["chunk_id"] for c in top_20], ["b", "a", "c"])       # b is in both lists
        self.assertEqual(r.last_route, "multi")
        llm.generate.side_effect = RuntimeError("down")
        with patch.dict(os.environ, {**ON, "QU_MULTIQUERY": "1"}):
            r.search("bị đuổi việc")
        self.assertEqual(r.last_route, "multi_fallback")

    def test_variant_and_fusion_helpers(self):
        self.assertEqual(checked_variants("Điều 35 nói gì", ["Điều 36 nói gì", "nghĩa vụ báo trước", "Điều 35 nói gì"]),
                         ["nghĩa vụ báo trước"])
        self.assertEqual([c["chunk_id"] for c in rrf([[chunk("x"), chunk("y")], [chunk("y")]])], ["y", "x"])


class GraphTests(unittest.TestCase):
    def run_q(self, question, env, rag=()):
        from test_agent import FakeLLM, pipeline
        from agent.graph import AgentRunner
        llm = FakeLLM(rag=list(rag))
        p = pipeline(llm)
        p.router.embedder = None  # keyword step only, no model
        with patch.dict(os.environ, env):
            return AgentRunner(p).answer(question), llm

    def test_switch_off_keeps_the_old_trace(self):
        from test_agent import RAG
        out, _ = self.run_q("Điều kiện là gì?", {"QU_ENABLED": "0"}, [RAG])
        self.assertNotIn("understand", [s["node"] for s in out["steps"]])

    def test_missing_topic_is_answered_by_code_without_lookup(self):
        out, llm = self.run_q("Điều kiện hưởng trợ cấp thất nghiệp là gì?", {**ON, "FORMS_ENABLED": "1"})
        self.assertEqual([s["node"] for s in out["steps"]], ["rewrite", "route", "understand"])
        self.assertIn("chưa có Luật Việc làm", out["answer"])
        self.assertEqual(llm.calls, [])

    def test_law_question_keeps_its_path_with_an_understand_step(self):
        from test_agent import RAG
        out, _ = self.run_q("Điều kiện là gì?", ON, [RAG])
        nodes = [s["node"] for s in out["steps"]]
        self.assertEqual(nodes[:4], ["rewrite", "route", "understand", "split"])
        self.assertEqual(out["status"], "answered")


if __name__ == "__main__":
    unittest.main()
