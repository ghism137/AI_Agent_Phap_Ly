"""Remote rerank offline tests: RERANK_URL unset = the local model exactly as before; set = one POST to {url}/score,
and every remote failure falls back to the local model without logging the token or the texts. No model, no network."""

import importlib
import os
import sys
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

import httpx

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from embeddings import bge_reranker
from embeddings.bge_reranker import CrossEncoderReranker

TOKEN = "secret-token-xyz"
QUERY = "thời gian thử việc tối đa"
DOCS = ["đoạn luật một", "đoạn luật hai"]


def reply(status=200, body=None, json_error=False):
    response = Mock(status_code=status)
    response.json.side_effect = ValueError("bad json") if json_error else None
    response.json.return_value = body
    return response


class RemoteRerankTests(unittest.TestCase):
    def setUp(self):
        self.model = Mock()
        self.model.compute_score.return_value = [0.1, 0.2]
        self.reranker = CrossEncoderReranker(model=self.model)
        self.env = {"RERANK_URL": "https://x.trycloudflare.com/", "RERANK_TOKEN": TOKEN, "RERANK_TIMEOUT_S": "10"}

    def test_no_url_uses_the_local_model_only(self):
        with patch.dict(os.environ, {"RERANK_URL": ""}), patch("httpx.post") as post:
            self.assertEqual(self.reranker.score(QUERY, DOCS), [0.1, 0.2])
        post.assert_not_called()
        self.model.compute_score.assert_called_once_with([(QUERY, d) for d in DOCS])
        self.assertEqual(self.reranker.last_source, "cpu")

    def test_single_local_score_is_wrapped(self):
        self.model.compute_score.return_value = 0.7
        with patch.dict(os.environ, {"RERANK_URL": ""}):
            self.assertEqual(self.reranker.score(QUERY, DOCS[:1]), [0.7])

    def test_remote_success(self):
        with patch.dict(os.environ, self.env), patch("httpx.post", return_value=reply(body={"scores": [0.9, 0.3]})) as post:
            self.assertEqual(self.reranker.score(QUERY, DOCS), [0.9, 0.3])
        self.model.compute_score.assert_not_called()
        self.assertEqual(self.reranker.last_source, "remote")
        args, kwargs = post.call_args
        self.assertEqual(args[0], "https://x.trycloudflare.com/score")
        self.assertEqual(kwargs["headers"], {"Authorization": f"Bearer {TOKEN}"})
        self.assertEqual(kwargs["json"], {"query": QUERY, "contents": DOCS})
        self.assertEqual(kwargs["timeout"], 10.0)

    def test_default_timeout_is_30_seconds(self):
        del self.env["RERANK_TIMEOUT_S"]
        with patch.dict(os.environ, self.env), patch("httpx.post", return_value=reply(body={"scores": [1, 0]})) as post:
            os.environ.pop("RERANK_TIMEOUT_S", None)
            self.reranker.score(QUERY, DOCS)
        self.assertEqual(post.call_args.kwargs["timeout"], 30.0)

    def test_url_without_trailing_slash(self):
        self.env["RERANK_URL"] = "https://x.trycloudflare.com"
        with patch.dict(os.environ, self.env), patch("httpx.post", return_value=reply(body={"scores": [1, 0]})) as post:
            self.reranker.score(QUERY, DOCS)
        self.assertEqual(post.call_args[0][0], "https://x.trycloudflare.com/score")

    def test_every_failure_falls_back_to_cpu(self):
        failures = {
            "timeout": {"side_effect": httpx.TimeoutException("t")},
            "network": {"side_effect": httpx.ConnectError("c")},
            "http500": {"return_value": reply(500, {"scores": [0.9, 0.3]})},
            "http401": {"return_value": reply(401, {"detail": "no"})},
            "bad_json": {"return_value": reply(json_error=True)},
            "no_scores_key": {"return_value": reply(body={"result": [0.9, 0.3]})},
            "wrong_count": {"return_value": reply(body={"scores": [0.9]})},
            "nan": {"return_value": reply(body={"scores": [float("nan"), 0.3]})},
            "inf": {"return_value": reply(body={"scores": [float("inf"), 0.3]})},
            "string": {"return_value": reply(body={"scores": ["0.9", 0.3]})},
            "bool": {"return_value": reply(body={"scores": [True, 0.3]})},
        }
        for name, behaviour in failures.items():
            with self.subTest(name), patch.dict(os.environ, self.env), patch("httpx.post", **behaviour):
                self.model.compute_score.reset_mock()
                with self.assertLogs("embeddings.bge_reranker", level="WARNING") as logs:
                    self.assertEqual(self.reranker.score(QUERY, DOCS), [0.1, 0.2])
                self.model.compute_score.assert_called_once()
                self.assertEqual(self.reranker.last_source, "cpu_fallback")
                text = "\n".join(logs.output)
                for secret in (TOKEN, QUERY, *DOCS):
                    self.assertNotIn(secret, text)

    def test_require_remote_raises_instead_of_cpu(self):
        self.env["RERANK_REQUIRE_REMOTE"] = "1"
        with patch.dict(os.environ, self.env), patch("httpx.post", side_effect=httpx.ConnectError("c")):
            with self.assertRaises(RuntimeError) as ctx:
                self.reranker.score(QUERY, DOCS)
        self.model.compute_score.assert_not_called()
        self.assertNotIn(TOKEN, str(ctx.exception))

    def test_empty_contents_calls_nothing(self):
        with patch.dict(os.environ, self.env), patch("httpx.post") as post:
            self.assertEqual(self.reranker.score(QUERY, []), [])
        post.assert_not_called()
        self.model.compute_score.assert_not_called()

    def test_import_makes_no_request(self):
        with patch("httpx.post") as post, patch("httpx.Client") as client:
            importlib.reload(bge_reranker)
        post.assert_not_called()
        client.assert_not_called()


if __name__ == "__main__":
    unittest.main()
