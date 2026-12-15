from agent.agent import Stats
from brain.brain import Brain
from brain.modules.acting import ActingModule
from brain.modules.autopilot import AutopilotModule
from brain.modules.feelings import FeelingsModule
from brain.state import BrainState


def test_sleeps_when_tired():
    state = BrainState(stats=Stats(energy=10))
    assert AutopilotModule().run(state) is True
    assert state.decision.action == "sleep"


def test_picks_lowest_need():
    state = BrainState(stats=Stats(energy=15, fullness=5))
    AutopilotModule().run(state)
    assert state.decision.action == "eat"


def test_does_nothing_when_fine():
    state = BrainState(stats=Stats())
    assert AutopilotModule().run(state) is False
    assert state.decision is None

def test_trace_when_autopilot_acts():
    brain = Brain(
        state=BrainState(stats=Stats(energy=10)),
        modules=[FeelingsModule(), AutopilotModule(), ActingModule()],
    )
    brain.step(tick=1, day=0)
    assert brain.state.trace == ["feelings", "autopilot", "actions"]
    assert brain.state.result is not None

def test_start_tick_clears_per_tick_fields():
    state = BrainState(stats=Stats())
    state.focus = "iets van vorige tick"
    state.memories = ["oude herinnering"]
    state.conversation_with = "Mark"
    state.conversation = [{"id": 1}]
    state.person = {"summary": "oud"}

    state.start_tick(tick=1, day=0)

    assert state.focus is None
    assert state.memories == []
    assert state.conversation_with is None
    assert state.conversation == []
    assert state.person is None
