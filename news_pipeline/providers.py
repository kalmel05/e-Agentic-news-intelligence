"""Provider boundary; no network connection is made in demo mode."""
import json
import os
from dataclasses import dataclass
from pathlib import Path
from typing import Protocol

@dataclass
class Reply:
    text: str
    input_tokens: int | None = None
    output_tokens: int | None = None

class Provider(Protocol):
    model: str
    def complete(self, stage: str, system: str, payload: dict) -> Reply: ...

class DemoProvider:
    """Read hand-authored mock responses. These are not Claude outputs."""
    model = "mock-fixtures"
    def __init__(self, path: Path):
        self.fixtures = json.loads(path.read_text(encoding="utf-8"))

    def complete(self, stage, system, payload):
        key = payload["article"]["id"]
        return Reply(json.dumps(self.fixtures[key][stage]))

class ClaudeProvider:
    def __init__(self, model: str | None = None, client=None):
        self.model = model or os.getenv("ANTHROPIC_MODEL", "")
        if not self.model:
            raise ValueError("Set ANTHROPIC_MODEL to a model ID available in your Claude Console.")
        if client is None:
            if not os.getenv("ANTHROPIC_API_KEY"):
                raise ValueError("Set ANTHROPIC_API_KEY before running live mode.")
            from anthropic import Anthropic
            client = Anthropic(max_retries=2, timeout=40.0)
        self.client = client

    def complete(self, stage, system, payload):
        response = self.client.messages.create(
            model=self.model,
            max_tokens=1800,
            system=system,
            messages=[{"role": "user", "content": json.dumps(payload, ensure_ascii=False)}],
        )
        if response.stop_reason == "max_tokens":
            raise RuntimeError("Model output truncated; reduce input or increase max_tokens.")
        body = "".join(block.text for block in response.content if block.type == "text")
        return Reply(body, response.usage.input_tokens, response.usage.output_tokens)


class GroqProvider:
    """Groq chat-completion adapter; same interface as Claude."""
    def __init__(self, model=None, client=None):
        self.model = model or os.getenv("GROQ_MODEL") or "openai/gpt-oss-20b"
        if client is None:
            if not os.getenv("GROQ_API_KEY"):
                raise ValueError("Set GROQ_API_KEY before running live Groq mode.")
            from groq import Groq
            client = Groq(timeout=40.0, max_retries=2)
        self.client = client

    def complete(self, stage, system, payload):
        response = self.client.chat.completions.create(
            model=self.model,
            messages=[
                {"role": "system", "content": system},
                {"role": "user", "content": json.dumps(payload, ensure_ascii=False)}
            ],
            temperature=0.2, max_completion_tokens=3000,
            response_format={"type": "json_object"}
        )
        choice = response.choices[0]
        if choice.finish_reason == "length":
            raise RuntimeError("Model output truncated.")
        return Reply(choice.message.content or "",
                     response.usage.prompt_tokens if response.usage else None,
                     response.usage.completion_tokens if response.usage else None)


def make_provider(name, model=None):
    if name == "groq":
        return GroqProvider(model)
    if name == "claude":
        return ClaudeProvider(model)
    raise ValueError("Unknown provider.")
