"""D6: moving SYSTEM_INSTRUCTION out of rag/prompt.py must not change a single character."""

import hashlib
import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from rag.prompt import RESPONSE_SCHEMA, SYSTEM_INSTRUCTION

# Measured on rag/prompt.py before the split (commit 5a1898f).
SYSTEM_SHA256 = "a801934c559707c94e928acbe6a7d20fbb7d4e093e0f1fb096829d3cfbc2f8c5"
SCHEMA_SHA256 = "2ab73b2b4218a8a9c6e7ea8aa64d1fbaa1ed7158bee50386a595d1692a2a1dd6"


class PromptRefactorTests(unittest.TestCase):
    def test_system_instruction_and_schema_are_byte_identical(self):
        self.assertEqual(len(SYSTEM_INSTRUCTION), 6051)
        self.assertEqual(hashlib.sha256(SYSTEM_INSTRUCTION.encode()).hexdigest(), SYSTEM_SHA256)
        self.assertEqual(hashlib.sha256(json.dumps(RESPONSE_SCHEMA, sort_keys=True).encode()).hexdigest(), SCHEMA_SHA256)


if __name__ == "__main__":
    unittest.main()
