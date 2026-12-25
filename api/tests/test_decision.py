import json
from types import SimpleNamespace

import brain.modules.decision as decision_module
from agent.agent import Stats
from brain.modules.decision import NUM_CTX, DecisionModule
from brain.state import BrainState


def fake_chat(answer: str, calls: list, prompt_tokens: int = 1200):
    def chat(**kwargs):
        calls.append(kwargs)
        return SimpleNamespace(message=SimpleNamespace(content=answer), prompt_eval_count=prompt_tokens)
    return chat


def busy_state() -> BrainState:
    state = BrainState(stats=Stats())
    state.focus = "You are talking with chefke. Their messages:\n<messageboard>\n[1] chefke: hoi\n</messageboard>"
    state.memories = ["Balto read a very long article about frogs. " * 10]
    state.wants = [{"description": "I want to play", "progress": 0, "target": 2}]
    return state


def test_history_stays_slim(monkeypatch):
    calls = []
    monkeypatch.setattr(decision_module.llm, "chat", fake_chat(json.dumps({"reason": "x", "action": "skip"}), calls))
    state = busy_state()

    DecisionModule("nep").run(state)

    assert "<memories>" in calls[0]["messages"][-1]["content"]
    remembered = state.history[-2]["content"]
    assert remembered.startswith("Stats: ")
    assert remembered.endswith("Focus: You are talking with chefke. Their messages:")
    assert "<memories>" not in remembered
    assert "<wants>" not in remembered


def test_context_window_is_big_enough(monkeypatch):
    calls = []
    monkeypatch.setattr(decision_module.llm, "chat", fake_chat(json.dumps({"reason": "x", "action": "skip"}), calls))
    DecisionModule("nep").run(busy_state())
    assert calls[0]["options"]["num_ctx"] == NUM_CTX


def test_broken_answer_makes_room_instead_of_getting_stuck(monkeypatch, capsys):
    calls = []
    monkeypatch.setattr(decision_module.llm, "chat", fake_chat("{", calls, prompt_tokens=4096))
    state = busy_state()
    state.history = [{"role": "user", "content": f"old {i}"} for i in range(12)]

    assert DecisionModule("nep").run(state) is True

    assert state.decision is None
    assert [m["content"] for m in state.history] == [f"old {i}" for i in range(6, 12)]
    assert "prompt was 4096 tokens" in capsys.readouterr().out


def test_slim_history_fits_easily(monkeypatch):
    calls = []
    monkeypatch.setattr(decision_module.llm, "chat", fake_chat(json.dumps({"reason": "x", "action": "skip"}), calls))
    module = DecisionModule("nep")
    state = busy_state()

    for _ in range(20):
        state.decision = None
        module.run(state)

    prompt_chars = sum(len(m["content"]) for m in calls[-1]["messages"])
    assert prompt_chars < 3 * NUM_CTX // 2


class Clock:
    def __init__(self):
        self.now = 1000.0

    def __call__(self) -> float:
        return self.now


def bored_state() -> BrainState:
    state = BrainState(stats=Stats(excitement=10))
    state.focus = "You are bored and want something to do."
    return state


def test_idle_thinking_waits_for_the_interval(monkeypatch):
    calls = []
    monkeypatch.setattr(decision_module.llm, "chat", fake_chat(json.dumps({"reason": "x", "action": "play"}), calls))
    clock = Clock()
    module = DecisionModule("nep", think_every=600, clock=clock)

    module.run(bored_state())
    clock.now += 60
    state = bored_state()
    module.run(state)

    assert len(calls) == 1
    assert state.decision is not None
    assert state.decision.action == "skip"
    assert "9 min" in state.decision.reason

    clock.now += 540
    module.run(bored_state())
    assert len(calls) == 2


def test_visitors_never_wait(monkeypatch):
    calls = []
    monkeypatch.setattr(decision_module.llm, "chat", fake_chat(json.dumps({"reason": "x", "action": "reply_to_message"}), calls))
    clock = Clock()
    module = DecisionModule("nep", think_every=600, clock=clock)

    module.run(bored_state())
    clock.now += 5
    state = busy_state()
    state.urgent = True
    module.run(state)

    assert len(calls) == 2
    assert state.decision is not None
    assert state.decision.action == "reply_to_message"


def test_very_bored_balto_grabs_his_ball_while_resting(monkeypatch):
    calls = []
    monkeypatch.setattr(decision_module.llm, "chat", fake_chat(json.dumps({"reason": "x", "action": "read_message_board"}), calls))
    clock = Clock()
    module = DecisionModule("nep", think_every=600, clock=clock)
    module.run(bored_state())

    clock.now += 60
    very_bored = bored_state()
    very_bored.bored = True
    very_bored.stats.excitement = 5
    module.run(very_bored)

    tired = bored_state()
    tired.bored = True
    tired.stats.excitement = 5
    tired.stats.energy = 10
    module.run(tired)

    assert len(calls) == 1
    assert very_bored.decision is not None
    assert very_bored.decision.action == "play"
    assert tired.decision is not None
    assert tired.decision.action == "skip"

