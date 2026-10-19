"""Offline checks for official document names (config file only, no services)."""

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from api.main import to_sources
from rag.doc_names import display_name, is_known_name
from rag.prompt import build_prompt, render_answer


class DocNameTests(unittest.TestCase):
    def test_display_name_maps_file_names_and_falls_back(self):
        self.assertEqual(display_name("VBPLHN2026"), "Bộ luật Lao động 2019")
        self.assertEqual(display_name("145_2020_ND-CP_459400"), "Nghị định 145/2020/NĐ-CP")
        self.assertEqual(display_name("01_2019_NQ-HDTP_367130"), "01_2019_NQ-HDTP_367130")  # not in the table

    def test_known_names_aliases_case_and_accents(self):
        for name in ("Bộ luật Dân sự 2015", "BLDS 2015", "NĐ 145/2020", "nghi dinh 145/2020/nd-cp", "BỘ LUẬT LAO ĐỘNG 2019",
                     "Bộ luật Lao động số 45/2019/QH14", "  Nghị định 145.  "):
            self.assertTrue(is_known_name(name), name)

    def test_invented_or_empty_names_are_unknown(self):
        for name in ("Nghị định 52/2026/NĐ-CP", "Bộ luật Lao động năm 2026", "", "   ", None):
            self.assertFalse(is_known_name(name), name)


    def test_sources_show_the_official_name_but_keep_doc_name(self):
        chunk = {"chunk_id": "c1", "content": "Điều 26. Tiền lương thử việc ít nhất 85%.",
                 "metadata": {"doc_name": "VBPLHN2026", "article": "Điều 26", "source_file": "VBPLHN2026.docx"}}
        prompt, sources = build_prompt("q", [chunk])
        self.assertIn('"doc_title": "Bộ luật Lao động 2019"', prompt)
        result = render_answer({"sufficient": True, "answer": "Ít nhất 85%.",
                                "evidence": [{"chunk_id": "c1", "quote": "ít nhất 85%"}]}, sources)
        citation = result["citations"][0]
        self.assertEqual((citation["doc_name"], citation["doc_title"]), ("VBPLHN2026", "Bộ luật Lao động 2019"))
        self.assertIn("Căn cứ: Bộ luật Lao động 2019 — Điều 26", result["answer"])
        self.assertEqual(to_sources(result["citations"])[0]["doc_title"], "Bộ luật Lao động 2019")


if __name__ == "__main__":
    unittest.main()
