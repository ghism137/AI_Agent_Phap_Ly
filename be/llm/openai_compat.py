"""OpenAI-compatible chat completions (JSON schema output); settings come only from be/.env."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from dotenv import dotenv_values


class ModelMismatchError(Exception):
    """The endpoint answered with a model other than MODEL. Not a RuntimeError, so no retry or fallback hides it."""


class OpenAICompatClient:
    """Same interface as GroqClient: generate(prompt, system_instruction=, schema=) -> dict | None."""

    def __init__(self, env_path: Path | None = None, timeout: float = 120.0) -> None:
        path = env_path if env_path is not None else Path(__file__).resolve().parents[1] / ".env"
        if not path.is_file():
            raise ValueError("Thiếu file .env ở thư mục be/; thêm BASE_URL, API_KEY, MODEL vào file này.")
        values = dotenv_values(path, encoding="utf-8", interpolate=False)
        settings = {name: (values.get(name) or "").strip() for name in ("BASE_URL", "API_KEY", "MODEL")}
        missing = [name for name, value in settings.items() if not value or "${" in value]
        if missing:
            raise ValueError(f"File .env phải chứa giá trị hợp lệ cho: {', '.join(missing)}.")
        self._base_url = settings["BASE_URL"].rstrip("/")
        self._api_key = settings["API_KEY"]
        self.model = settings["MODEL"]
        self._timeout = timeout
        self._client = None
        self.usage = {"prompt_tokens": 0, "completion_tokens": 0}  # running totals, reported by eval
        self.served_models: set[str] = set()  # "model" field of each response, recorded by eval

    def generate(self, prompt: str, *, system_instruction: str, schema: dict,
                 reasoning_effort: str | None = None) -> Any:
        import httpx

        body = {
            "model": self.model,
            "temperature": 0,
            "messages": [{"role": "system", "content": system_instruction}, {"role": "user", "content": prompt}],
            "response_format": {"type": "json_schema",
                                "json_schema": {"name": "legal_rag_response", "strict": True, "schema": schema}},
        }
        if reasoning_effort:  # endpoint accepts none|low|medium|high|xhigh|max (probed 2026-10-17)
            body["reasoning_effort"] = reasoning_effort
        try:
            if self._client is None:
                self._client = httpx.Client(timeout=self._timeout,
                                            headers={"Authorization": f"Bearer {self._api_key}"})
            response = self._client.post(f"{self._base_url}/chat/completions", json=body)
            response.raise_for_status()
            data = response.json()
            for key in self.usage:
                self.usage[key] += int((data.get("usage") or {}).get(key) or 0)
            served = str(data.get("model") or "")
            content = data["choices"][0]["message"]["content"]
        except Exception as exc:  # never let the key or the request body reach logs
            status = getattr(getattr(exc, "response", None), "status_code", None)
            raise RuntimeError(f"LLM request failed ({type(exc).__name__}, status {status}).") from None
        self.served_models.add(served)
        # shortcut: trusts the response's "model" field; a proxy may echo the request, so this cannot prove the backend
        if served != self.model:
            raise ModelMismatchError(f"Endpoint trả model '{served or '(trống)'}' khác MODEL cấu hình '{self.model}'.")
        if not content:
            return None
        try:
            return json.loads(content)
        except ValueError:
            return None

    def close(self) -> None:
        if self._client is not None:
            self._client.close()
            self._client = None
