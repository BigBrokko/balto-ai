import pytest

from agent.actions import Choice
from agent.agent import Stats
from brain.brain import Brain
from brain.state import BrainState


class Spy:
    def __init__(self, name: str, brain_ref: list, seen: list, active: bool = True):
        self.name = name
        self._brain_ref = brain_ref
        self._seen = seen
        self._active = active

    def run(self, state: BrainState) -> bool:
        self._seen.append(self._brain_ref[0].active)
        return self._active


class Decider:
    name = "decision"

    def run(self, state: BrainState) -> bool:
        state.decision = Choice(reason="honger", action="eat")
        state.focus = "food"
        return True


class Broken:
    name = "broken"

    def run(self, state: BrainState) -> bool:
        raise RuntimeError("kapot")


def test_active_is_the_running_module():
    ref, seen = [], []
    brain = Brain(BrainState(stats=Stats()), [Spy("feelings", ref, seen), Spy("memory", ref, seen)])
    ref.append(brain)

    brain.step(1, 0)

    assert seen == ["feelings", "memory"]
    assert brain.active is None


def test_last_trace_only_has_modules_that_did_something():
    ref, seen = [], []
    brain = Brain(
        BrainState(stats=Stats()),
        [Spy("feelings", ref, seen), Spy("autopilot", ref, seen, active=False), Spy("actions", ref, seen)],
    )
    ref.append(brain)

    brain.step(1, 0)

    assert brain.last_trace == ["feelings", "actions"]


def test_snapshot_describes_the_tick():
    brain = Brain(BrainState(stats=Stats()), [Decider()])

    brain.step(1, 0)

    assert brain.snapshot() == {
        "active": None,
        "trace": ["decision"],
        "last_trace": ["decision"],
        "focus": "food",
        "conversation_with": None,
        "decision": {"action": "eat", "reason": "honger"},
        "article": None,
        "last_article": None,
        "want": None,
        "wants": [],
        "world": {"x": 0, "y": 0, "facing": "right", "pose": "idle", "speech": None, "ball": {"x": 0, "y": 0}, "steps": [], "celebrating": False},
    }


def test_active_is_cleared_after_a_crash():
    brain = Brain(BrainState(stats=Stats()), [Broken()])

    with pytest.raises(RuntimeError):
        brain.step(1, 0)

    assert brain.active is None
