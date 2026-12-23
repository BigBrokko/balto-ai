import json
from types import SimpleNamespace

import pytest

from agent.actions import Choice
from core import llm


class FakeClaude:
    def __init__(self, answer: str):
        self.calls: list[dict] = []
        self.answer = answer
        self.messages = SimpleNamespace(create=self.create)

    def create(self, **kwargs):
        self.calls.append(kwargs)
        return SimpleNamespace(
            content=[SimpleNamespace(type="text", text=self.answer)],
            usage=SimpleNamespace(input_tokens=321),
        )


@pytest.fixture
def claude(monkeypatch):
    fake = FakeClaude(json.dumps({"reason": "x", "action": "play"}))
    monkeypatch.setenv("LLM_PROVIDER", "anthropic")
    monkeypatch.delenv("CLAUDE_MODEL", raising=False)
    monkeypatch.setattr(llm, "_client", lambda: fake)
    return fake


def test_system_goes_apart_and_turns_alternate():
    system, turns = llm.to_claude([
        {"role": "system", "content": "Je bent Balto."},
        {"role": "assistant", "content": "verloren antwoord"},
        {"role": "user", "content": "Stats: a"},
        {"role": "user", "content": "Your body acted on its own"},
        {"role": "assistant", "content": "{}"},
        {"role": "user", "content": "Stats: b"},
    ])

    assert system == "Je bent Balto."
    assert [t["role"] for t in turns] == ["user", "assistant", "user"]
    assert turns[0]["content"] == "Stats: a\n\nYour body acted on its own"


def test_merging_does_not_change_the_history():
    history = [{"role": "user", "content": "a"}, {"role": "user", "content": "b"}]
    llm.to_claude(history)
    assert history[0]["content"] == "a"


def test_claude_gets_a_strict_schema(claude):
    response = llm.chat(
        model="qwen3.5:9b",
        messages=[{"role": "system", "content": "sys"}, {"role": "user", "content": "hoi"}],
        schema=Choice.model_json_schema(),
        options={"temperature": 0.3, "num_ctx": 8192},
    )

    call = claude.calls[0]
    assert call["model"] == llm.CLAUDE_MODEL
    assert call["system"] == "sys"
    assert "temperature" not in call
    assert call["thinking"] == {"type": "disabled"}
    schema = call["output_config"]["format"]["schema"]
    assert schema["additionalProperties"] is False
    assert "maximum" not in schema["properties"]["importance"]
    assert Choice.model_validate_json(response.message.content).action == "play"
    assert response.prompt_eval_count == 321


def test_plain_text_without_schema(claude, monkeypatch):
    monkeypatch.setenv("CLAUDE_MODEL", "claude-test")
    llm.chat(model="x", messages=[{"role": "user", "content": "hoi"}])

    call = claude.calls[0]
    assert call["model"] == "claude-test"
    assert "output_config" not in call
    assert "system" not in call


def test_ollama_stays_the_default(monkeypatch):
    calls = []

    def chat(**kwargs):
        calls.append(kwargs)
        return SimpleNamespace(message=SimpleNamespace(content=None), prompt_eval_count=12)

    monkeypatch.delenv("LLM_PROVIDER", raising=False)
    monkeypatch.setattr(llm.ollama, "chat", chat)

    response = llm.chat(model="qwen3.5:9b", messages=[{"role": "user", "content": "hoi"}], schema={"type": "object"})

    assert calls[0]["format"] == {"type": "object"}
    assert calls[0]["think"] is False
    assert response.message.content == ""
    assert response.prompt_eval_count == 12
