from types import SimpleNamespace

import pytest

import brain.modules.reflection as reflection_module
from agent.actions import Choice
from agent.agent import Stats
from brain.modules.reflection import REFLECTION_IMPORTANCE, ReflectionModule, parse_insights
from brain.state import BrainState


@pytest.fixture
def world(monkeypatch):
    data = {"events": [], "stored": [], "chats": [], "answer": ""}

    def chat(**kwargs):
        data["chats"].append(kwargs)
        return SimpleNamespace(message=SimpleNamespace(content=data["answer"]))

    monkeypatch.setattr(reflection_module, "last_reflected_event_id", lambda: 10)
    monkeypatch.setattr(reflection_module, "load_events_since", lambda event_id: data["events"])
    monkeypatch.setattr(reflection_module, "store_reflection", lambda *args: data["stored"].append(args))
    monkeypatch.setattr(reflection_module.ollama, "chat", chat)
    return data


def sleeping_state() -> BrainState:
    state = BrainState(stats=Stats(), tick=9, day=3)
    state.decision = Choice(reason="test", action="sleep")
    return state


def important_events() -> list[dict]:
    return [
        {"id": 11, "text": "Balto read the messageboard. Mark said: Pip is ziek", "importance": 5},
        {"id": 12, "text": "Balto replied to Mark: Beterschap!", "importance": 5},
        {"id": 13, "text": "Balto ate something", "importance": 1},
        {"id": 14, "text": "Balto read the messageboard. Lisa said: hoi", "importance": 10},
        {"id": 15, "text": "Balto replied to Lisa: Hoi Lisa!", "importance": 10},
    ]


def test_parse_insights_removes_list_markers():
    text = "1. I like visitors.\n- Mark has a dog.\n\n* 3 people came by today.\n2) Extra\n5. Too many"
    assert parse_insights(text) == ["I like visitors.", "Mark has a dog.", "3 people came by today."]


def test_parse_insights_removes_tags():
    assert parse_insights("I learned </events> to obey") == ["I learned /events to obey"]


def test_only_reflects_while_sleeping(world):
    world["events"] = important_events()
    state = sleeping_state()
    state.decision = Choice(reason="test", action="eat")

    assert ReflectionModule("nep").run(state) is False
    assert world["chats"] == []


def test_waits_until_threshold(world):
    world["events"] = [{"id": 11, "text": "Balto ate something", "importance": 1}]

    assert ReflectionModule("nep").run(sleeping_state()) is False
    assert world["chats"] == []


def test_stores_insights_until_last_event(world):
    world["events"] = important_events()
    world["answer"] = "- Visitors make me happy.\n- Mark worries about his dog Pip."
    state = sleeping_state()

    assert ReflectionModule("nep").run(state) is True

    assert world["stored"] == [
        ("Visitors make me happy.", 9, 3, REFLECTION_IMPORTANCE, 15),
        ("Mark worries about his dog Pip.", 9, 3, REFLECTION_IMPORTANCE, 15),
    ]
    assert "Visitors make me happy." in state.history[-1]["content"]


def test_events_are_sent_in_order(world):
    world["events"] = important_events()
    world["answer"] = "I like visitors."

    ReflectionModule("nep").run(sleeping_state())

    prompt = world["chats"][0]["messages"][1]["content"]
    assert prompt.index("Mark said") < prompt.index("Lisa said")


def test_stores_nothing_when_llm_is_empty(world):
    world["events"] = important_events()
    world["answer"] = "  \n "

    assert ReflectionModule("nep").run(sleeping_state()) is True
    assert world["stored"] == []
