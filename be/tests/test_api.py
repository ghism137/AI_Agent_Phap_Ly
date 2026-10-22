"""Offline checks for the FastAPI layer; no Qdrant, model or Groq access."""

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from api.main import app, to_sources


class ApiTests(unittest.TestCase):
    def test_to_sources_maps_citation_fields(self):
        citation = {"chunk_id": "c1", "doc_name": "BLDS 2015", "article": "Điều 117",
                    "clause": "Khoản 1", "point": "Điểm a", "source": "x.docx", "quote": "nguyên văn"}
        self.assertEqual(to_sources([citation]), [{"doc_title": "BLDS 2015", "article": "Điều 117",
                                                   "clause": "Khoản 1 Điểm a", "text": "nguyên văn"}])
        self.assertEqual(to_sources([{**citation, "clause": None, "point": None}])[0]["clause"], "")

    def test_routes_registered(self):
        paths = {getattr(route, "path", None) for route in app.routes}
        self.assertLessEqual({"/api/health", "/api/index-info", "/api/chat"}, paths)


if __name__ == "__main__":
    unittest.main()
