"""Offline checks for the eval preflight and model fingerprint (mock LLM and store)."""

import sys
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from eval.checks import fingerprint, preflight


class CheckTests(unittest.TestCase):
    def test_fingerprint_warns_on_changed_decisions_without_blocking(self):
        llm = Mock()
        llm.generate.return_value = {"tool": "none", "facts": {}}
        result = fingerprint(llm)
        self.assertFalse(result["ok"])
        self.assertIn("FP1", result["mismatches"])
        self.assertNotIn("FP3", result["mismatches"])  # "Đặt cọc là gì?" really is no-tool

    def test_unreachable_llm_or_qdrant_stops_the_run(self):
        llm = Mock()
        llm.generate.side_effect = RuntimeError("down")
        with self.assertRaises(SystemExit):
            fingerprint(llm)
        with patch("api.main.get_store", side_effect=ConnectionError("refused")), self.assertRaises(SystemExit) as caught:
            preflight()
        self.assertIn("docker start legal-qdrant", str(caught.exception))


if __name__ == "__main__":
    unittest.main()
