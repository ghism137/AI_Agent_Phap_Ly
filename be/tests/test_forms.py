"""Offline checks for Part I (blank forms): parsing rules (FORM-MAP, approved 2026-10-21)."""

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from forms.parse import parse

FORM = "\n".join([
    "Mẫu số 09/PLIII",
    "TÊN DOANH NGHIỆP (1)",
    "BÁO CÁO TÌNH HÌNH HOẠT ĐỘNG CHO THUÊ LẠI LAO ĐỘNG",
    "1. Địa chỉ trụ sở (2):",
    "2. Loại hình (3): Doanh nghiệp nhà nước (1)",  # (1) twice in the body: not paired
    "(1) | (2) | (3) | (4)",                        # column numbers, not boxes
    "3. Số điện thoại (5):",
    "ĐẠI DIỆN DOANH NGHIỆP (Chữ ký, dấu)",
    "- Như trên;",                                  # after the signature but not a numbered note: dropped
    "(1) Tên doanh nghiệp thực hiện báo cáo.",
    "(2) Ghi đầy đủ địa chỉ nơi đặt trụ sở",
    "chính của doanh nghiệp.",                      # wraps onto the next line
    "(3) Đánh dấu X vào ô tương ứng.",
    "(5), (6) Ghi rõ số nhà, đường phố.",            # one note for two marks: general, so (5) is ambiguous
])


class FormParseTests(unittest.TestCase):
    def test_strict_pairing_column_rows_and_signature_block(self):
        p = parse({"content": FORM, "is_fragment": False})
        self.assertEqual(p["form_no"], "09/PLIII")
        self.assertEqual(p["title"], "BÁO CÁO TÌNH HÌNH HOẠT ĐỘNG CHO THUÊ LẠI LAO ĐỘNG")
        self.assertEqual([(g["mark"], g["note"]) for g in p["guided"]],
                         [("2", "Ghi đầy đủ địa chỉ nơi đặt trụ sở chính của doanh nghiệp."), ("3", "Đánh dấu X vào ô tương ứng.")])
        self.assertEqual(p["ambiguous"], ["1", "5"])       # a note exists but the mark repeats / the note is shared
        self.assertEqual(p["unguided"], [])
        self.assertEqual(p["general_notes"], ["(1) Tên doanh nghiệp thực hiện báo cáo.", "(5), (6) Ghi rõ số nhà, đường phố."])
        self.assertEqual(p["sections"][:2], ["1. Địa chỉ trụ sở (2):", "2. Loại hình (3): Doanh nghiệp nhà nước (1)"])

    def test_number_in_a_table_cell_mid_form_notes_and_grouped_notes(self):
        text = "\n".join(["Tỉnh/thành phố: ....", "Xã/phường: | Mẫu số 03", "PHIẾU THÔNG TIN VỀ NGƯỜI LAO ĐỘNG",
                          "4. Số CCCD(1) 5. Nơi ở(2):", "Ghi chú:", "- (1), (2) Ghi rõ theo giấy tờ tùy thân.",
                          "BẢNG KÊ CHI TIẾT KHÁC", "6. Nghề nghiệp(3):"])
        p = parse({"content": text, "is_fragment": True})
        self.assertEqual(p["form_no"], "03")              # flattened header table, Thông tư 11/2022
        self.assertEqual(p["ambiguous"], ["1", "2"])      # one note for two marks: not paired, not "no guidance"
        self.assertEqual([u["mark"] for u in p["unguided"]], ["3"])  # the note block ended at the upper-case line
        self.assertTrue(p["fragment"])



class FormKeyTests(unittest.TestCase):
    def test_key_collision_allows_parts_and_identical_copies_only(self):
        from forms.index import key_collisions
        row = lambda prov, text, h: {"doc_number": "145/2020/NĐ-CP", "provision_id": prov, "content_hash": h,
                                     "content": f"Mẫu số 09/PLIII\n{text}", "is_fragment": False}
        parts = [row("p1", "phần 1", "h1"), row("p1", "phần 2", "h2")]          # one provision split in two
        copy = [row("p2", "phần 1", "h1"), row("p2", "phần 2", "h2")]           # the same parts from another source
        self.assertEqual(key_collisions(parts + copy), {})
        toc = [row("p3", "Thông báo về việc …", "h9")]                        # a list-of-forms line under the same key
        self.assertEqual(list(key_collisions(parts + toc)), ["145/2020/NĐ-CP#09/PLIII"])


class ExclusionTests(unittest.TestCase):
    """Decision A + B2 (owner, 2026-10-21) against the real data file (offline, no index)."""

    def test_exactly_the_14_list_fragments_are_excluded_and_no_real_form(self):
        from forms.index import EXCLUDED, SPLIT_BY_SOURCE, form_key, indexable, key_collisions, load_rows, to_points
        rows = load_rows()
        ids = {r["chunk_id"] for r in rows}
        self.assertEqual(len(EXCLUDED), 14)
        self.assertTrue(EXCLUDED <= ids)                                  # every excluded id exists
        keys = lambda rs: {form_key(r["doc_number"], parse(r)["form_no"]) for r in rs}
        kept = indexable(rows)
        self.assertEqual(len(kept), 198)
        self.assertEqual(keys(kept), keys(rows))                          # no form disappears: each key keeps its real form
        for r in rows:
            if r["chunk_id"] in EXCLUDED:
                self.assertLess(len(r["content"]), 800)                   # short list fragments only
        self.assertEqual(key_collisions(kept), {})
        split = [p for p in to_points(kept) if p["form_key"].split("@")[0] in SPLIT_BY_SOURCE]
        self.assertEqual(len({p["form_key"] for p in split}), 2)          # B2: two sources, two keys
        self.assertTrue(all(p["is_fragment"] for p in split))             # both warn as fragments



def _fake_index(texts):
    """FormIndex built in memory from {form_key: content}: no Qdrant, no models."""
    from forms.lookup import FormIndex
    index = FormIndex.__new__(FormIndex)
    index.forms = {}
    for key, text in texts.items():
        doc, no = key.split("#")
        payload = {"part": 1, "content": text, "is_fragment": False, "form_no": no, "title": parse({"content": text})["title"],
                   "doc_number": doc, "doc_type": "nghi_dinh", "content_hash": key, "source_refs": [{"source_id": "src:x"}]}
        index.forms[key] = FormIndex._form(key, {"p": [payload]})
    index.search = lambda query, limit=3: []
    return index


class FormNodeTests(unittest.TestCase):
    def setUp(self):
        sys.path.insert(0, str(Path(__file__).resolve().parent))
        from test_agent import FakeLLM, RAG, pipeline
        self.FakeLLM, self.RAG, self.pipeline = FakeLLM, RAG, pipeline
        self.index = _fake_index({"145/2020/NĐ-CP#09/PLIII": FORM, "88/2020/NĐ-CP#03": FORM.replace("09/PLIII", "03"),
                                  "61/2020/NĐ-CP#03": FORM.replace("09/PLIII", "03")})

    def run_q(self, question, enabled, forms):
        from unittest.mock import patch
        from agent.graph import AgentRunner
        llm = self.FakeLLM(rag=[self.RAG])
        rag = self.pipeline(llm)
        if forms is not None:
            rag.forms = forms
        with patch.dict("os.environ", {"FORMS_ENABLED": enabled, "FORMS_PHASE8": "0"}):
            out = AgentRunner(rag).answer(question)
        return out, llm, rag

    def test_switch_off_never_calls_the_form_node(self):
        from unittest.mock import Mock
        import json
        trap = Mock(side_effect=AssertionError("form index used while FORMS_ENABLED=0"))
        trap.by_number = trap.search = trap
        questions = [c["question"] for c in json.load(open(Path(__file__).resolve().parents[1] / "eval/golden.json",
                                                             encoding="utf-8"))["cases"][:8]]
        questions += ["Mẫu số 09/PLIII Nghị định 145/2020/NĐ-CP gồm những mục nào?", "Điền giúp tôi tờ khai này."]
        for q in questions:
            with self.subTest(q):
                off, _, _ = self.run_q(q, "0", trap)
                before, _, _ = self.run_q(q, "0", None)        # as before Part I: no form index at all
                self.assertNotIn("form_lookup", [s["node"] for s in off["steps"]])
                for key in ("status", "answer"):
                    self.assertEqual(off[key], before[key], key)
                self.assertEqual([s["node"] for s in off["steps"]], [s["node"] for s in before["steps"]])

    def test_switch_on_answers_forms_by_code_and_keeps_the_law_path(self):
        out, llm, rag = self.run_q("Mẫu số 09/PLIII Nghị định 145/2020/NĐ-CP gồm những mục nào?", "1", self.index)
        self.assertEqual(out["status"], "form_form")
        self.assertEqual([s["node"] for s in out["steps"]][-1], "form_lookup")
        self.assertIn('(2) "1. Địa chỉ trụ sở (2):": "Ghi đầy đủ địa chỉ nơi đặt trụ sở chính của doanh nghiệp."', out["answer"])
        self.assertIn("3. Ô mẫu không có hướng dẫn:\n- Không có.", out["answer"])  # (5) has a shared note: general, not "none"
        self.assertIn('- "(5), (6) Ghi rõ số nhà, đường phố."', out["answer"])
        self.assertIn("Mẫu chỉ để tham khảo", out["answer"])
        self.assertEqual(llm.calls.count("rag"), 0)
        rag.retriever.search.assert_not_called()
        amb, _, _ = self.run_q("Mẫu số 03 gồm những gì?", "1", self.index)
        self.assertEqual(amb["status"], "form_ambiguous")
        self.assertIn("Nghị định 88/2020/NĐ-CP", amb["answer"])
        refused, _, _ = self.run_q("Điền giúp tôi Mẫu số 03 Nghị định 88/2020/NĐ-CP.", "1", self.index)
        self.assertEqual(refused["status"], "form_refused")
        self.assertIn("thông tin cá nhân", refused["answer"])
        missing, _, _ = self.run_q("Mẫu số 99 Nghị định 145/2020/NĐ-CP gồm những gì?", "1", self.index)
        self.assertTrue(missing["answer"].startswith("Không tìm thấy Mẫu số 99 của văn bản 145/2020"))
        self.assertIn("retrieve", [s["node"] for s in missing["steps"]])  # then the law path as before
        law, _, _ = self.run_q("Điều kiện là gì?", "1", self.index)
        self.assertNotIn("form_lookup", [s["node"] for s in law["steps"]])

    def test_validator_quotes_must_come_from_the_form(self):
        from validator.checks import validate_form
        good = '- (2) "1. Địa chỉ trụ sở (2):": "Ghi đầy đủ địa chỉ nơi đặt trụ sở chính của doanh nghiệp." Mẫu số 09/PLIII'
        self.assertEqual(validate_form({"answer": good, "status": "form_form"}, [FORM], ["Nghị định 145/2020/NĐ-CP"])["status"],
                         "form_form")  # form number and "(n)" marks are not unsourced numbers
        bad = '- (2) "Ghi địa chỉ thường trú của giám đốc."'
        self.assertEqual(validate_form({"answer": bad, "status": "form_form"}, [FORM], [])["status"], "validation_failed")


if __name__ == "__main__":
    unittest.main()
