import os
from dataclasses import dataclass
from functools import cache

import anthropic
import ollama
from anthropic import transform_schema
from anthropic.types import MessageParam

CLAUDE_MODEL = "claude-haiku-5-5"
MAX_TOKENS = 1024
TIMEOUT = 60


@dataclass
class Message:
    content: str


@dataclass
class Response:
    message: Message
    prompt_eval_count: int | None = None


def provider() -> str:
    return os.getenv("LLM_PROVIDER", "ollama").lower()


def chat(model: str, messages: list[dict], schema: dict | None = None, options: dict | None = None) -> Response:
    if provider() == "anthropic":
        return _claude(messages, schema)
    response = ollama.chat(model=model, messages=messages, format=schema, think=False, options=options)
    return Response(Message(response.message.content or ""), response.prompt_eval_count)


@cache
def _client() -> anthropic.Anthropic:
    return anthropic.Anthropic(timeout=TIMEOUT)


def to_claude(messages: list[dict]) -> tuple[str, list[MessageParam]]:
    system = "\n\n".join(m["content"] for m in messages if m["role"] == "system")
    turns: list[tuple[str, str]] = []
    for m in messages:
        role = m["role"]
        if role == "system":
            continue
        if turns and turns[-1][0] == role:
            turns[-1] = (role, turns[-1][1] + "\n\n" + m["content"])
        elif turns or role == "user":
            turns.append((role, m["content"]))
    params: list[MessageParam] = [
        {"role": "user", "content": text} if role == "user" else {"role": "assistant", "content": text}
        for role, text in turns
    ]
    return system, params


def _claude(messages: list[dict], schema: dict | None) -> Response:
    system, turns = to_claude(messages)
    extra: dict = {}
    if system:
        extra["system"] = system
    if schema:
        extra["output_config"] = {"format": {"type": "json_schema", "schema": transform_schema(schema)}}
    response = _client().messages.create(
        model=os.getenv("CLAUDE_MODEL", CLAUDE_MODEL),
        max_tokens=MAX_TOKENS,
        thinking={"type": "disabled"},
        messages=turns,
        **extra,
    )
    text = "".join(block.text for block in response.content if block.type == "text")
    return Response(Message(text), response.usage.input_tokens)
