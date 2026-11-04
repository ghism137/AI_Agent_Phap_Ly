"""Offline checks for the Legal Validator: what it must block and what it must let through (no services)."""

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from legal_tools.render import render_outcome
from legal_tools.runner import run_tool
from legal_tools.specs import tool_specs
from rag.reflection import EVIDENCE_HEADER
from validator.checks import check, doc_mentions, unknown_articles, validate_rag, validate_tool
from validator.numbers import references

ART35 = ("Điều 35. Quyền đơn phương chấm dứt hợp đồng lao động của người lao động\n1. Người lao động có quyền đơn phương "
         "chấm dứt hợp đồng lao động nhưng phải báo trước cho người sử dụng lao động như sau:\na) Ít nhất 45 ngày nếu làm "
         "việc theo hợp đồng lao động không xác định thời hạn;\n2.[3] Người lao động có quyền đơn phương chấm dứt hợp đồng "
         "lao động không cần báo trước")
SOURCES = {"c1": {"content": ART35, "doc_name": "VBPLHN2026", "doc_title": "Bộ luật Lao động 2019", "status": "in_force"}}
CITATION = {"chunk_id": "c1", "doc_name": "VBPLHN2026", "doc_title": "Bộ luật Lao động 2019", "article": "Điều 35",
            "clause": None, "point": None, "quote": "Ít nhất 45 ngày"}


def rag(explanation, question="Báo trước bao nhiêu ngày?", sources=SOURCES):
    result = {"status": "answered", "citations": [CITATION],
              "answer": explanation + EVIDENCE_HEADER + '\n\n"Ít nhất 45 ngày"\nCăn cứ: Bộ luật Lao động 2019 — Điều 35'}
    return validate_rag(result, sources, [question], EVIDENCE_HEADER)


class BlocksTests(unittest.TestCase):
    def test_numbers_without_a_source_are_blocked_without_rewriting_the_answer(self):
        for text in ("Phải báo trước 120 ngày.", "Ví dụ lương 10 triệu thì thử việc được 8,5 triệu."):  # L04, FU01
            out = rag(text)
            self.assertEqual(out["status"], "validation_failed", text)
            self.assertIn(text, out["pre_validation_answer"])
            self.assertNotIn(text, out["answer"])  # not shown, and never edited into something else
            self.assertIn('"Ít nhất 45 ngày"', out["answer"])  # valid citations are kept
            self.assertEqual(out["citations"], [CITATION])

    def test_invented_document_names_and_articles_are_blocked(self):
        for text in ("Theo Nghị định 52/2026/NĐ-CP, phải báo trước 45 ngày.", "Theo Bộ luật Lao động năm 2026, 45 ngày.",
                     "Theo Điều 999, phải báo trước 45 ngày."):
            self.assertEqual(rag(text)["status"], "validation_failed", text)


class AllowsTests(unittest.TestCase):
    def test_grounded_answers_pass(self):
        for text in ("Theo Điều 35 Bộ luật Lao động 2019, phải báo trước ít nhất 45 ngày.",
                     "Bộ luật Lao động năm 2019 quy định: (1) báo trước 45 ngày; (2) khoản 2 cho phép không báo trước.",
                     "Theo BLLĐ, người lao động làm việc 12 tháng (1 năm) ...",
                     "Với lương 15.000.000 đồng như bạn nêu, thời hạn báo trước vẫn là 45 ngày."):
            out = rag(text, question="Tôi làm 12 tháng, lương 15 triệu, báo trước bao nhiêu ngày?")
            self.assertEqual(out["status"], "answered", (text, out.get("validation")))
            self.assertTrue(out["validation"]["ok"])

    def test_sentence_end_is_not_part_of_a_document_name(self):
        self.assertEqual(doc_mentions("thuộc khoản 2 Điều 12 Bộ luật Hình sự. - Người dưới 14 tuổi"), [])
        self.assertEqual(doc_mentions("Theo Nghị định 145/2020/NĐ-CP thì"), ["Nghị định 145/2020/NĐ-CP"])

    def test_amount_is_not_a_clause_and_listed_articles_match_the_source(self):
        # FU13: "khoản 20% tiền lương" is an amount; V10: the answer lists "các điều: 123, 134" like the cited chunk.
        self.assertTrue(check("cộng thêm 20% tiền lương giờ ban ngày", ["cộng thêm 20% tiền lương"])["ok"])
        self.assertFalse(check("cộng thêm khoản 25% tiền lương", ["cộng thêm 20% tiền lương"])["ok"])
        self.assertTrue(check("thuộc các điều: 123, 134 của Bộ luật", ["tại một trong các điều 123, 134"])["ok"])
        self.assertFalse(check("theo Điều 999", ["các điều 123, 134"])["ok"])

    def test_reference_lists_and_ranges_but_never_as_quantities(self):
        fu03 = "2.[6] Người từ đủ 14 tuổi đến dưới 16 tuổi phải chịu trách nhiệm hình sự về tội phạm quy định tại " \
               "một trong các điều 123, 134, 168, 173, 178 và 304 của Bộ luật này."
        self.assertTrue(check("trong danh sách này có Điều 173 về tội trộm cắp tài sản", [fu03])["ok"])
        self.assertTrue(check("Điều 13 và Điều 14", ["quy định tại Điều 12, 13 và 14"])["ok"])
        self.assertTrue(check("theo Điều 6", ["áp dụng từ Điều 5 đến Điều 8"])["ok"])
        self.assertTrue(check("Khoản 2", ["khoản 1 và khoản 2 Điều này"])["ok"])
        self.assertFalse(check("theo Điều 9", ["áp dụng từ Điều 5 đến Điều 8"])["ok"])
        self.assertFalse(check("theo Điều 174", [fu03])["ok"])
        # an article number never backs a quantity, in a single reference or inside a list
        self.assertFalse(check("báo trước 30 ngày", ["Điều 30. Quyền của người lao động"])["ok"])
        self.assertFalse(check("phạt tù 173 tháng", [fu03])["ok"])
        self.assertTrue(check("báo trước 30 ngày theo Điều 35", ["Điều 35. ... ít nhất 30 ngày"])["ok"])
        self.assertEqual(references("Điều 12, 30 ngày"), {("điều", "12")})  # a unit ends the list

    def test_question_naming_a_missing_article(self):
        articles = {"VBPLHN2026": {str(n) for n in range(1, 221)}, "91_2015_QH13_296215": {str(n) for n in range(1, 690)},
                    "145_2020_ND-CP_459400": {str(n) for n in range(1, 120)}}
        self.assertEqual(unknown_articles("Theo Điều 999 Bộ luật Lao động thì người lao động được gì?", articles),
                         [("999", ["VBPLHN2026"])])
        self.assertEqual(unknown_articles("Điều 300 Bộ luật Lao động quy định gì?", articles),  # BLDS has 300, BLLĐ not
                         [("300", ["VBPLHN2026"])])
        self.assertEqual(unknown_articles("Điều 999 quy định gì?", articles), [("999", [])])  # no document named
        for ok in ("Điều 112 Bộ luật Lao động quy định gì?", "Điều 300 quy định gì?", "Điều 46 Nghị định 145/2020/NĐ-CP",
                   "Tôi làm thêm 30 ngày", "Người lao động được nghỉ Tết mấy ngày?"):
            self.assertEqual(unknown_articles(ok, articles), [], ok)
        self.assertEqual(unknown_articles("Điều 999 Bộ luật Lao động", None), [])  # no article list: nothing checked

    def test_letters_outside_the_latin_script_fail(self):
        fu03 = "Vì vậy, cần xác định конкрет thể hành vi trộm cắp thuộc trường hợp nào."  # seen in FU03 (graph on)
        verdict = check(fu03, [fu03])
        self.assertEqual([p["type"] for p in verdict["problems"]], ["script"])
        self.assertFalse(check("trách nhiệm 責任", ["trách nhiệm"])["ok"])
        self.assertTrue(check("Người lao động được hưởng đầy đủ quyền lợi; đ, Đ, ư, ơ.", [])["ok"])

    def test_spelled_and_equivalent_numbers(self):
        self.assertTrue(check("mười hai tháng", ["12 tháng"])["ok"])
        self.assertTrue(check("1 năm", ["12 tháng"])["ok"])
        self.assertFalse(check("13 tháng", ["12 tháng"])["ok"])

    def test_non_in_force_source_is_a_warning_only(self):
        sources = {"c1": {**SOURCES["c1"], "status": "expired"}}
        out = rag("Phải báo trước ít nhất 45 ngày.", sources=sources)
        self.assertEqual(out["status"], "answered")
        self.assertEqual(len(out["validation"]["warnings"]), 1)


class ToolBranchTests(unittest.TestCase):
    def facts(self, **pairs):
        return {k: {"text": v[0], "choice": v[1]} if isinstance(v, tuple) else {"text": v, "choice": None}
                for k, v in pairs.items()}

    def outcome_result(self, tool, facts, question):
        o = run_tool(tool, facts, [question])
        call = o.get("tool_call") or {"name": o["tool"], "inputs": o.get("facts", {}), "output": None,
                                      "display": o.get("display", {}), "legal_bases": o.get("legal_bases", [])}
        return validate_tool({"status": o["status"], "answer": render_outcome(o), "tool_call": call}, [question], tool_specs())

    def test_code_written_tool_answers_pass(self):
        q = ("Cho vay 10.000.000 đồng không lấy lãi, trễ 30 ngày, không thỏa thuận lãi suất chậm trả. "
             "Có thỏa thuận lãi suất chậm trả 30%/năm.")
        common = self.facts(principal="10.000.000 đồng", overdue_days="30 ngày", debt_type=("không lấy lãi", "interest_free_loan"))
        for extra in (self.facts(rate_agreed=("không thỏa thuận lãi suất chậm trả", "no")),  # notes: quy ước 365 ngày
                      self.facts(rate_agreed=("thỏa thuận lãi suất chậm trả 30%/năm", "yes"), annual_rate="30%/năm")):
            out = self.outcome_result("dan_su.late_payment", {**common, **extra}, q)
            self.assertTrue(out["validation"]["ok"], out["validation"])
        out = self.outcome_result("lao_dong.overtime", {}, "Tính tiền làm thêm giờ cho tôi.")  # ask-back text
        self.assertTrue(out["validation"]["ok"], out["validation"])

    def test_a_number_the_code_did_not_produce_is_blocked(self):
        result = {"status": "tool_result", "answer": "Tiền làm thêm: 999.000 đồng.", "tool_call": {"name": "x", "display": {}}}
        self.assertEqual(validate_tool(result, ["q"], tool_specs())["status"], "validation_failed")


if __name__ == "__main__":
    unittest.main()
