from datetime import date
from types import SimpleNamespace

import pytest

import brain.modules.requests as requests_module
import brain.modules.writer as writer_module
from agent.actions import Choice
from agent.agent import Stats
from brain.modules.writer import WriterModule, describe_feelings
from brain.state import BrainState


@pytest.fixture(autouse=True)
def no_earlier_chat(monkeypatch):
    monkeypatch.setattr(requests_module, "load_chat_with", lambda user: [])


def fake_chat(answer: str, calls: list | None = None):
    def chat(**kwargs):
        if calls is not None:
            calls.append(kwargs)
        return SimpleNamespace(message=SimpleNamespace(content=answer))
    return chat


def reply_state() -> BrainState:
    state = BrainState(stats=Stats())
    state.decision = Choice(reason="test", action="reply_to_message")
    state.conversation_with = "Mark"
    state.conversation = [{"id": 1, "user": "Mark", "message": "hoi Balto!"}]
    return state


def test_does_nothing_for_other_actions():
    state = BrainState(stats=Stats())
    state.decision = Choice(reason="test", action="eat")
    assert WriterModule("nep").run(state) is False
    assert state.reply_text is None


def test_writes_reply(monkeypatch):
    monkeypatch.setattr(writer_module.llm, "chat", fake_chat('"Hoi Mark!"'))
    state = reply_state()

    WriterModule("nep").run(state)

    assert state.reply_text == "Hoi Mark!"


def test_cancels_when_empty(monkeypatch):
    monkeypatch.setattr(writer_module.llm, "chat", fake_chat("   "))
    state = reply_state()

    WriterModule("nep").run(state)

    assert state.decision is None


def test_cancels_without_conversation(monkeypatch):
    monkeypatch.setattr(writer_module.llm, "chat", fake_chat("Hoi!"))
    state = reply_state()
    state.conversation_with = None

    WriterModule("nep").run(state)

    assert state.decision is None


def test_person_card_is_in_prompt(monkeypatch):
    calls = []
    monkeypatch.setattr(writer_module.llm, "chat", fake_chat("Hoi Mark!", calls))
    state = reply_state()
    state.person = {"summary": "Mark heeft een hond die Pip heet."}

    WriterModule("nep").run(state)

    prompt = calls[0]["messages"][1]["content"]
    assert "<person>\nMark heeft een hond die Pip heet.\n</person>" in prompt
    assert "hoi Balto!" in prompt


def test_feelings_in_words():
    assert describe_feelings(Stats(energy=10)) == "vrolijk, moe, enthousiast"
    assert describe_feelings(Stats(mood=50, excitement=50)) == "rustig"


@pytest.mark.parametrize(("today", "festive"), [
    (date(2026, 12, 25), True),
    (date(2027, 1, 1), True),
    (date(2027, 1, 2), False),
    (date(2026, 11, 30), False),
])
def test_christmas_only_until_new_year(monkeypatch, today, festive):
    calls = []
    monkeypatch.setattr(writer_module.llm, "chat", fake_chat("Hoi!", calls))

    WriterModule("nep", today=lambda: today).run(reply_state())

    assert ("kerstmuts" in calls[0]["messages"][1]["content"]) is festive

