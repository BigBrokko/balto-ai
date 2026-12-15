import pytest

import brain.modules.recording as recording_module
from agent.actions import Choice
from agent.agent import Stats
from brain.modules.recording import RecordingModule
from brain.state import BrainState


@pytest.fixture
def stored(monkeypatch):
    calls = []
    monkeypatch.setattr(recording_module, "store_event", lambda *args: calls.append(args))
    return calls


def acted_state(action: str, text: str, importance: int = 1) -> BrainState:
    state = BrainState(stats=Stats(), tick=4, day=1)
    state.decision = Choice(reason="test", action=action)
    state.result = {"text": text, "importance": importance}
    return state


def test_stores_event(stored):
    assert RecordingModule().run(acted_state("eat", "Balto ate something", 2)) is True
    assert stored == [("Balto ate something", 4, 1, 2)]


def test_does_not_store_skip(stored):
    assert RecordingModule().run(acted_state("skip", "Balto skipped a turn")) is False
    assert stored == []


def test_does_not_store_same_text_twice(stored):
    recording = RecordingModule()

    recording.run(acted_state("sleep", "Balto is sleeping"))
    recording.run(acted_state("sleep", "Balto is sleeping"))
    recording.run(acted_state("eat", "Balto ate something"))
    recording.run(acted_state("sleep", "Balto is sleeping"))

    assert [call[0] for call in stored] == [
        "Balto is sleeping",
        "Balto ate something",
        "Balto is sleeping",
    ]


def test_does_nothing_without_result(stored):
    state = BrainState(stats=Stats())
    assert RecordingModule().run(state) is False
    assert stored == []
