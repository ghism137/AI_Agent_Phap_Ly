"""Offline checks for the OpenAI-compatible adapter; no network access."""

import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from llm.openai_compat import ModelMismatchError, OpenAICompatClient

KEY = "sk-test-not-a-real-key"


class FakeHttp:
    def __init__(self, content=None, error=None, model="test-model"):
        self.content, self.error, self.calls, self.model = content, error, [], model

    def post(self, url, json):
        self.calls.append((url, json))
        if self.error:
            raise self.error
        return SimpleNamespace(raise_for_status=lambda: None,
                               json=lambda: {"model": self.model, "choices": [{"message": {"content": self.content}}],
                                             "usage": {"prompt_tokens": 7, "completion_tokens": 3}})


class OpenAICompatTests(unittest.TestCase):
    def setUp(self):
        self.temp = TemporaryDirectory()
        self.env = Path(self.temp.name) / ".env"
        self.env.write_text(f"BASE_URL=https://example.test/v1/\nAPI_KEY={KEY}\nMODEL=test-model\n", encoding="utf-8")

    def tearDown(self):
        self.temp.cleanup()

    def test_missing_settings_are_reported_by_name(self):
        self.env.write_text("BASE_URL=https://example.test/v1\nAPI_KEY=${KEY}\n", encoding="utf-8")
        with self.assertRaises(ValueError) as caught:
            OpenAICompatClient(self.env)
        self.assertIn("API_KEY", str(caught.exception))
        self.assertIn("MODEL", str(caught.exception))
        with self.assertRaises(ValueError):
            OpenAICompatClient(Path(self.temp.name) / "missing.env")

    def test_generate_sends_schema_and_parses_json(self):
        client = OpenAICompatClient(self.env)
        client._client = FakeHttp('{"ok": true}')
        schema = {"type": "object"}
        self.assertEqual(client.generate("p", system_instruction="s", schema=schema), {"ok": True})
        url, body = client._client.calls[0]
        self.assertEqual(url, "https://example.test/v1/chat/completions")
        self.assertEqual((body["model"], body["temperature"]), ("test-model", 0))
        self.assertEqual(body["response_format"]["json_schema"]["schema"], schema)
        self.assertTrue(body["response_format"]["json_schema"]["strict"])
        self.assertNotIn("reasoning_effort", body)
        client.generate("p", system_instruction="s", schema=schema, reasoning_effort="none")
        self.assertEqual(client._client.calls[1][1]["reasoning_effort"], "none")
        self.assertEqual(client.usage, {"prompt_tokens": 14, "completion_tokens": 6})

    def test_a_different_served_model_stops_the_call(self):
        client = OpenAICompatClient(self.env)
        client._client = FakeHttp('{"ok": true}', model="other-model")
        with self.assertRaises(ModelMismatchError):
            client.generate("p", system_instruction="s", schema={})
        self.assertFalse(issubclass(ModelMismatchError, RuntimeError))  # must not be retried or swallowed
        self.assertEqual(client.served_models, {"other-model"})

    def test_errors_do_not_leak_the_key_and_bad_json_is_none(self):
        client = OpenAICompatClient(self.env)
        client._client = FakeHttp(error=RuntimeError(f"401 for key {KEY}"))
        with self.assertRaises(RuntimeError) as caught:
            client.generate("p", system_instruction="s", schema={})
        self.assertNotIn(KEY, str(caught.exception))
        self.assertIsNone(caught.exception.__cause__)
        for content in ("không phải json", "", None):
            client._client = FakeHttp(content)
            self.assertIsNone(client.generate("p", system_instruction="s", schema={}))


if __name__ == "__main__":
    unittest.main()
