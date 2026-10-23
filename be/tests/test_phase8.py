"""Phase 8 offline tests against the real catalog/raw fixtures; no external LLM or model load."""
import hashlib
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch
from zipfile import ZipFile
import xml.etree.ElementTree as ET

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from fastapi.testclient import TestClient
from forms import catalog, detect
from forms.build_catalog import build
from forms.docx_reader import W, plain_text, read_docx
from forms.documents import answer_document, raw_view
from forms.lookup import FormIndex
from forms.index import indexable, load_rows, to_points
from api.main import app


def real_index():
    from collections import defaultdict
    groups = defaultdict(lambda: defaultdict(list))
    from forms.extra import rows as extra_rows
    for point in to_points(indexable(load_rows()) + extra_rows()):  # what forms.index writes: v1 + added forms
        groups[point["form_key"]][point["provision_id"]].append(point)
    index = FormIndex.__new__(FormIndex)
    index.forms = {key: FormIndex._form(key, groups[key]) for key in groups}
    index.search = Mock(return_value=[])
    return index


class Phase8Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.index = real_index()

    def setUp(self):
        self.flags = patch.dict(os.environ, {"FORMS_ENABLED": "1", "FORMS_PHASE8": "1"})
        self.flags.start()
        self.addCleanup(self.flags.stop)

    def record(self, no="01/PLV", doc="145/2020/NĐ-CP"):
        return next(r for r in catalog.records() if r["form_no"] == no and r["doc_number"] == doc)

    def test_catalog_63_hash_verified_sources_and_reproducible(self):
        rebuilt = build()
        self.assertEqual(rebuilt["errors"], [])
        # 63 "Mẫu số" DOCX matched to source registry v1 + 9 added Word files matched by extra/sources.json (24/10)
        self.assertEqual(sum(r["mapping"] == "source_sha256_match" for r in rebuilt["items"]), 63)
        self.assertEqual(sum(r["mapping"] == "extra_sources_json" for r in rebuilt["items"]), 9)
        self.assertEqual(rebuilt["items"], list(catalog.records()))
        self.assertEqual(len({r["id"] for r in catalog.records()}), 72)
        for record in catalog.records():
            path, data = catalog.source_bytes(record)
            self.assertEqual(hashlib.sha256(data).hexdigest(), record["sha256"])
            view = raw_view(record)
            self.assertEqual(view["plain_text"], plain_text(view["blocks"]))
            with ZipFile(path) as archive:
                body = ET.fromstring(archive.read("word/document.xml")).find(W + "body")
            compact = "".join(view["plain_text"].split())
            for text in body.iter(W + "t"):
                self.assertIn("".join((text.text or "").split()), compact, path.name)

    def test_contract_all_articles_and_signature_are_kept(self):
        out = answer_document("Tôi muốn xem nội dung hợp đồng lao động giúp việc gia đình.", self.index)
        self.assertEqual(out["kind"], "document")
        view = out["form"]["items"][0]
        for n in range(1, 12):
            self.assertIn(f"Điều {n}.", view["plain_text"])
        self.assertIn("NGƯỜI LÀM CHỨNG", view["plain_text"])
        self.assertTrue(view["download_url"])
        self.index.search.assert_not_called()

    def test_named_form_and_recruitment_need_open_without_model(self):
        for question, number in [
            ("Cho tôi xem toàn bộ Mẫu số 01/PLV Nghị định 145/2020/NĐ-CP.", "01/PLV"),
            ("Cho tôi xem phiếu đăng ký dự tuyển lao động.", "01/PLII"),
            ("Viết lại nội dung mẫu hợp đồng giúp việc.", "01/PLV"),
            ("Tôi cần hợp đồng thuê người giúp việc.", "01/PLV"),
            ("Xem phiếu dự tuyển lao động.", "01/PLII"),
        ]:
            out = answer_document(question, self.index)
            self.assertEqual(out["kind"], "document", question)
            self.assertEqual(out["form"]["items"][0]["form_no"], number)

    def test_pdf_only_104_text_visible_without_fake_docx(self):
        out = answer_document("Xem nội dung Mẫu số 1 Nghị định 104/2022/NĐ-CP.", self.index)
        view = out["form"]["items"][0]
        self.assertEqual(view["origin"], "indexed_text")
        self.assertIsNone(view["download_url"])
        original = self.index.forms["104/2022/NĐ-CP#1"]["content"]
        self.assertEqual(view["plain_text"], original)
        self.assertGreater(len(original), 1000)

    def test_ambiguous_number_does_not_pick_arbitrary_document(self):
        out = answer_document("Xem Mẫu số 01.", self.index)
        self.assertEqual(out["kind"], "candidates")
        self.assertGreater(len({i["doc"] for i in out["form"]["items"]}), 1)

    def test_missing_template_is_not_replaced_and_reference_forms_are_labelled(self):
        out = answer_document("Cho tôi xem đơn xin chuyển công tác.", self.index)  # no such form in the data
        self.assertEqual(out["kind"], "not_found")
        self.assertEqual(out["form"]["items"], [])
        # 24/10: the resignation letter now exists, as a third-party template (LuatVietnam) labelled as such
        out = answer_document("Cho tôi xem đơn xin nghỉ việc.", self.index)
        self.assertEqual((out["kind"], out["form"]["items"][0]["key"]), ("document", "LuatVietnam#TK-01"))
        self.assertIn("không phải mẫu do cơ quan nhà nước ban hành", out["form"]["items"][0]["warnings"][0])
        self.assertIn("Mẫu tham khảo của bên thứ ba", out["answer"])
        self.assertNotIn("TK-01", out["answer"])  # our label, never shown as a form number

    def test_document_intent_and_law_questions_stay_separate(self):
        for question in ["Xem mẫu hợp đồng giúp việc", "Cho tôi xem phiếu đăng ký dự tuyển", "Cho tôi xem đơn xin nghỉ việc"]:
            self.assertTrue(detect.is_form_question(question))
        for question in ["Hợp đồng lao động có phải lập bằng văn bản không?", "Tôi nghỉ việc có được trợ cấp không?",
                         "Thời gian báo trước khi nghỉ việc là bao lâu?",
                         "Công ty muốn đơn phương chấm dứt hợp đồng với tôi thì phải báo trước bao lâu?",
                         "Hợp đồng lao động bắt buộc phải ghi những nội dung gì?"]:
            self.assertFalse(detect.is_form_question(question), question)
        self.assertTrue(detect.wants_filling("Điền giúp tôi mẫu hợp đồng theo thông tin của tôi"))
        self.assertFalse(detect.wants_filling("Viết nội dung mẫu hợp đồng giúp việc"))

    def test_natural_requests_for_unemployment_form(self):
        # Dense search is mocked to return nothing: the title match alone must find Nghị định 374/2025 Mẫu 10.
        for question in ["Làm đơn hưởng trợ cấp thất nghiệp thế nào?", "Mẫu đề nghị hưởng trợ cấp thất nghiệp",
                         "Tôi muốn nộp đơn đề nghị hưởng trợ cấp thất nghiệp"]:
            self.assertTrue(detect.is_form_question(question), question)
            out = answer_document(question, self.index)
            self.assertEqual(out["form"]["items"][0]["key"], "374/2025/NĐ-CP#10", question)
        self.assertTrue(detect.wants_filling("Viết đơn giúp tôi"))
        # "hộ trợ" is a typo of "hỗ trợ", not "viết hộ": a form request, not a refusal (seen in the UI, 23/10)
        self.assertTrue(detect.is_form_question("Tôi muốn viết đơn xin hộ trợ thất nghiệp"))
        self.assertFalse(detect.wants_filling("Tôi muốn viết đơn xin hộ trợ thất nghiệp"))
        for drafting in ["Viết hộ tôi đơn xin việc", "Soạn giùm cái đơn", "Điền giúp tôi mẫu này"]:
            self.assertTrue(detect.is_form_question(drafting) and detect.wants_filling(drafting), drafting)
        self.assertFalse(detect.wants_filling("Thủ tục lập hộ kinh doanh theo mẫu nào?"))
        # UI 24/10: "đang nghỉ việc" hit the resignation-letter guard; "giúp tôi soạn" (reversed) was not a draft request
        from forms.answer import answer_for
        out = answer_for("Tôi đang nghỉ việc, hãy giúp tôi soạn đơn xin trợ cấp thất nghiệp", self.index)
        self.assertEqual(out["kind"], "refused")
        self.assertEqual(out["form"]["items"][0]["key"], "374/2025/NĐ-CP#10")  # refused, but the form is shown
        self.assertIn("không soạn", out["answer"])
        self.assertFalse(detect.wants_filling("Làm thay đổi tờ khai thế nào?"))
        self.assertFalse(detect.wants_filling("Làm hợp đồng giúp việc gia đình theo mẫu nào?"))
        self.assertFalse(detect.is_form_question("Tôi bị đuổi việc thì nộp đơn ở đâu?"))
        self.assertEqual([r for r, s in catalog.search("đơn đề nghị hưởng trợ cấp") if s == 1.0], [])  # generic title

    def test_form_guide_lists_what_to_prepare(self):
        # option A (24/10): a clear request opens the form with its blanks, recipient and own notes, written by code
        from forms.answer import answer_for
        from forms.guide import fields
        from validator.checks import validate_form
        out = answer_for("Tôi cần được hỗ trợ về việc làm đơn xin trợ cấp thất nghiệp.", self.index)
        self.assertEqual((out["kind"], out["form"]["items"][0]["key"]), ("document", "374/2025/NĐ-CP#10"))
        for text in ("Gửi tới: Tổ chức Dịch vụ việc làm công", "- Số tháng đóng bảo hiểm thất nghiệp",
                     "- Ghi cụ thể tên của Tổ chức Dịch vụ việc làm công.", "chưa có Luật Việc làm", "Mẫu số 11"):
            self.assertIn(text, out["answer"])
        names = [i["doc"] for i in out["form"]["items"]]
        self.assertTrue(validate_form({"answer": out["answer"], "status": "x"}, out["contents"], names)["validation"]["ok"])
        self.assertEqual(fields("Tên tôi là: ...... Sinh ngày … / … / …\n…, ngày … tháng … năm …\nNgười đề nghị"),
                         ["Tên tôi là", "Sinh ngày"])  # the date line and the signature are not boxes
        from forms.answer import FRAGMENT  # condition 3 also for a list: a fragment among the forms -> warning first
        listed = answer_for("Mẫu số 02 Thông tư 11/2022/TT-BLĐTBXH về phiếu thông tin người tìm việc gồm những mục nào?",
                            self.index)
        self.assertTrue(listed["answer"].startswith(FRAGMENT), listed["answer"][:80])
        two = answer_for("Mẫu đề nghị không hưởng trợ cấp thất nghiệp", self.index)  # both titles fit: the longer wins
        self.assertEqual(two["form"]["items"][0]["key"], "374/2025/NĐ-CP#11")

    def test_switch_off_restores_detection_and_old_answer(self):
        with patch.dict(os.environ, {"FORMS_PHASE8": "0"}):
            self.assertFalse(detect.is_form_question("Xem mẫu hợp đồng giúp việc"))
            self.assertIsNone(answer_document("Mẫu số 01/PLV", self.index))
            from forms.answer import answer_for
            self.assertEqual(answer_for("Mẫu số 01/PLV Nghị định 145/2020", self.index)["kind"], "form")
            self.assertEqual(TestClient(app).get(f"/api/forms/{self.record()['id']}").status_code, 404)

    def test_api_raw_view_and_download_exact_bytes_no_models(self):
        client, record = TestClient(app), self.record()
        with patch("api.main.get_pipeline", side_effect=AssertionError("model must not load")):
            response = client.get(f"/api/forms/{record['id']}")
            self.assertEqual(response.status_code, 200)
            self.assertIn("Điều 11.", response.json()["plain_text"])
            download = client.get(f"/api/forms/{record['id']}/download")
        self.assertEqual(hashlib.sha256(download.content).hexdigest(), record["sha256"])
        self.assertIn("filename*=UTF-8''", download.headers["content-disposition"])
        self.assertEqual(client.get('/api/forms/not-a-record/download').status_code, 404)
        self.assertEqual(client.get('/api/forms/not-a-record').status_code, 404)

    def test_no_arbitrary_paths_missing_or_modified_sources(self):
        record = self.record()
        with self.assertRaises(ValueError):
            catalog.source_bytes({**record, "path": "../../be/.env"})
        with self.assertRaises(FileNotFoundError):
            catalog.source_bytes({**record, "path": "missing.docx"})
        with self.assertRaises(ValueError):
            catalog.source_bytes({**record, "sha256": "wrong"})
        with patch("forms.catalog.get_record", return_value={**record, "sha256": "wrong"}):
            self.assertEqual(TestClient(app).get(f"/api/forms/{record['id']}/download").status_code, 409)

    def test_graph_raw_and_missing_never_fall_back_to_law(self):
        sys.path.insert(0, str(Path(__file__).resolve().parent))
        from test_agent import pipeline, FakeLLM
        from agent.graph import AgentRunner
        for question, expected in [("Xem hợp đồng giúp việc", "form_document"),
                                   ("Xem đơn xin chuyển công tác", "form_not_found")]:
            llm = FakeLLM()
            p = pipeline(llm)
            p.forms = self.index
            result = AgentRunner(p).answer(question)
            self.assertEqual(result["status"], expected, result)
            self.assertEqual(llm.calls, [])
            p.retriever.search.assert_not_called()

    def test_existing_law_sets_never_enter_form_branch(self):
        from eval.run_forms import misused
        report = misused()
        self.assertEqual(report["questions"], 139)
        self.assertEqual(report["caught"], [])

    def test_docx_nested_table_merge_and_paragraph_order(self):
        from docx import Document
        from io import BytesIO
        doc = Document()
        doc.add_paragraph("Bắt đầu")
        table = doc.add_table(rows=2, cols=2)
        table.cell(0, 0).merge(table.cell(1, 0)).text = "Ô gộp"
        table.cell(0, 1).text = "Hàng một"
        table.cell(1, 1).text = "Hàng hai"
        doc.add_paragraph("Kết thúc")
        stream = BytesIO()
        doc.save(stream)
        view = read_docx(stream.getvalue())
        self.assertEqual([b["type"] for b in view["blocks"]], ["paragraph", "table", "paragraph"])
        self.assertEqual(view["blocks"][1]["rows"][0][0]["rowspan"], 2)
        self.assertEqual(view["blocks"][1]["rows"][1][0]["text"], "Hàng hai")
        self.assertTrue(view["plain_text"].startswith("Bắt đầu\nÔ gộp\tHàng một"))
        self.assertTrue(view["plain_text"].endswith("Kết thúc"))


if __name__ == "__main__":
    unittest.main()
