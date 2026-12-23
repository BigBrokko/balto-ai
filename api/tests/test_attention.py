import pytest

import brain.modules.attention as attention_module
from agent.agent import Stats
from brain.modules.attention import MAX_ATTEMPTS, AttentionModule
from brain.state import BrainState


@pytest.fixture
def board(monkeypatch):
    data = {"unread": [], "open": [], "answered": []}
    monkeypatch.setattr(attention_module, "load_messages", lambda: data["unread"])
    monkeypatch.setattr(attention_module, "load_open_conversations", lambda: data["open"])
    monkeypatch.setattr(attention_module, "set_conversation_answered", data["answered"].append)
    return data


def test_skips_when_nothing_happens(board):
    state = BrainState(stats=Stats())

    AttentionModule().run(state)

    assert state.decision is not None
    assert state.decision.action == "skip"


def test_focus_on_unread_messages(board):
    board["unread"] = [{"user": "Mark", "message": "hoi"}, {"user": "Mark", "message": "hallo?"}]
    state = BrainState(stats=Stats())

    AttentionModule().run(state)

    assert state.decision is None
    assert state.focus is not None
    assert "2 new messages" in state.focus
    assert state.focus.count("Mark") == 1


def test_focus_when_bored(board):
    state = BrainState(stats=Stats(excitement=10))

    AttentionModule().run(state)

    assert state.focus is not None
    assert "bored" in state.focus
    assert state.bored is True


def test_open_conversation_comes_first(board):
    board["unread"] = [{"id": 3, "user": "Mark", "message": "hoi"}]
    board["open"] = [{"id": 1, "user": "Lisa", "message": "hey"}]
    state = BrainState(stats=Stats())

    AttentionModule().run(state)

    assert state.conversation_with == "Lisa"
    assert state.focus is not None
    assert "hey" in state.focus


def test_one_person_at_a_time_oldest_first(board):
    board["open"] = [
        {"id": 1, "user": "Mark", "message": "hoi"},
        {"id": 2, "user": "Lisa", "message": "hey"},
        {"id": 3, "user": "Mark", "message": "ben je daar?"},
    ]
    state = BrainState(stats=Stats())

    AttentionModule().run(state)

    assert state.conversation_with == "Mark"
    assert [m["id"] for m in state.conversation] == [1, 3]


def test_gives_up_after_max_attempts(board):
    board["open"] = [{"id": 1, "user": "Lisa", "message": "spam"}]
    attention = AttentionModule()

    for _ in range(MAX_ATTEMPTS):
        state = BrainState(stats=Stats())
        attention.run(state)
        assert state.conversation_with == "Lisa"

    state = BrainState(stats=Stats())
    attention.run(state)

    assert board["answered"] == ["Lisa"]
    assert state.conversation_with is None


def test_visitors_are_urgent_boredom_is_not(board):
    bored = BrainState(stats=Stats(excitement=10))
    AttentionModule().run(bored)
    assert bored.urgent is False

    board["unread"] = [{"id": 3, "user": "Mark", "message": "hoi"}]
    unread = BrainState(stats=Stats(excitement=10))
    AttentionModule().run(unread)
    assert unread.urgent is True

    board["open"] = [{"id": 1, "user": "Lisa", "message": "hey"}]
    talking = BrainState(stats=Stats())
    AttentionModule().run(talking)
    assert talking.urgent is True

