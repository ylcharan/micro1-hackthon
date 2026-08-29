from __future__ import annotations

import json
import os
import re
from pathlib import Path

import httpx
from dotenv import load_dotenv

load_dotenv()


class LLMError(RuntimeError):
    pass


def _strip_fences(text: str) -> str:
    text = text.strip()
    fenced = re.search(r"```(?:json)?\s*([\s\S]*?)```", text)
    if fenced:
        return fenced.group(1).strip()
    return text


def parse_json_object(text: str) -> dict:
    raw = _strip_fences(text)
    try:
        data = json.loads(raw)
    except json.JSONDecodeError:
        start = raw.find("{")
        end = raw.rfind("}")
        if start == -1 or end == -1:
            raise LLMError(f"model did not return JSON: {text[:400]}")
        data = json.loads(raw[start : end + 1])
    if not isinstance(data, dict):
        raise LLMError("model JSON was not an object")
    return data


class ChatClient:
    def __init__(self) -> None:
        self.api_key = os.getenv("MERGECITE_API_KEY") or os.getenv("OPENAI_API_KEY") or ""
        self.base_url = os.getenv("MERGECITE_BASE_URL", "https://api.openai.com/v1").rstrip("/")
        self.model = os.getenv("MERGECITE_MODEL", "gpt-4o-mini")

    def require(self) -> None:
        if not self.api_key:
            raise LLMError(
                "No API key. Set MERGECITE_API_KEY or OPENAI_API_KEY in .env "
                "(see .env.example)."
            )

    def chat(self, messages: list[dict], *, temperature: float = 0.0) -> str:
        self.require()
        url = f"{self.base_url}/chat/completions"
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }
        payload = {
            "model": self.model,
            "temperature": temperature,
            "messages": messages,
            "response_format": {"type": "json_object"},
        }
        try:
            with httpx.Client(timeout=90.0) as client:
                response = client.post(url, headers=headers, json=payload)
        except httpx.HTTPError as exc:
            raise LLMError(f"HTTP error talking to {url}: {exc}") from exc
        if response.status_code == 400:
            payload.pop("response_format", None)
            with httpx.Client(timeout=90.0) as client:
                response = client.post(url, headers=headers, json=payload)
        if response.status_code >= 400:
            raise LLMError(f"LLM {response.status_code}: {response.text[:500]}")
        data = response.json()
        try:
            return data["choices"][0]["message"]["content"]
        except (KeyError, IndexError) as exc:
            raise LLMError(f"unexpected LLM payload: {data!r}") from exc


def write_dotenv_reminder(root: Path) -> None:
    example = root / ".env.example"
    if example.exists() and not (root / ".env").exists():
        return
