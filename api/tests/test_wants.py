import json
import random
from types import SimpleNamespace

import pytest

import brain.modules.attention as attention_module
import brain.modules.decision as decision_module
import brain.modules.interests as interests_module
import brain.modules.wants as wants_module
from agent.actions import Choice
from agent.agent import Stats
from brain.modules.attention import AttentionModule
from brain.modules.decision import DecisionModule
from brain.modules.interests import InterestsModule
from brain.modules.wants import PLAN_COOLDOWN, WantsModule, WantsTracker
from brain.state import BrainState

SPACE = [1.0, 0.0]
DOGS = [0.0, 1.0]


class FakeWants:
    def __init__(self):
        self.rows: list[dict] = []
        self.events: list[tuple] = []
        self.people = [{"name": "Mark", "summary": "Has a dog called Pip."}]

    def add(self, description, action, about, target, day, about_embedding):
        self.rows.append({
            "id": len(self.rows) + 1, "description": description, "action": action, "about": about,
            "about_embedding": about_embedding, "target": target, "progress": 0, "status": "active", "day": day,
        })

    def active(self):
        return [dict(r) for r in self.rows if r["status"] == "active"]

    def of_day(self, day):
        return [dict(r) for r in self.rows if r["day"] == day]

    def update(self, want_id, progress, status):
        row = next(r for r in self.rows if r["id"] == want_id)
        row.update(progress=progress, status=status)

    def expire(self, before_day):
        missed = [r for r in self.rows if r["status"] == "active" and r["day"] < before_day]
        for r in missed:
            r["status"] = "expired"
        return [r["description"] for r in missed]


@pytest.fixture
def db(monkeypatch):
    fake = FakeWants()
    monkeypatch.setattr(wants_module, "add_want", fake.add)
    monkeypatch.setattr(wants_module, "load_active_wants", fake.active)
    monkeypatch.setattr(wants_module, "load_wants_of_day", fake.of_day)
    monkeypatch.setattr(wants_module, "update_want", fake.update)
    monkeypatch.setattr(wants_module, "expire_wants", fake.expire)
    monkeypatch.setattr(wants_module, "load_people", lambda: fake.people)
    monkeypatch.setattr(wants_module, "load_reflections", lambda limit: [{"text": "Visitors make me happy."}])
    monkeypatch.setattr(wants_module, "load_interests", lambda: [{"topic": "space", "weight": 0.8}])
    monkeypatch.setattr(wants_module, "embed_text", lambda text: SPACE if text == "space" else DOGS)
    monkeypatch.setattr(wants_module, "store_event", lambda *args: fake.events.append(args))
    return fake


def fake_chat(answer, calls=None):
    def chat(**kwargs):
        if calls is not None:
            calls.append(kwargs)
        return SimpleNamespace(message=SimpleNamespace(content=answer))
    return chat


PLAN = json.dumps({"wants": [
    {"description": "I want to learn about space", "action": "read_article", "about": "space", "target": 2},
    {"description": "I want to ask Mark about Pip", "action": "reply_to_message", "about": "mark", "target": 1},
    {"description": "I want to chat with Lisa", "action": "reply_to_message", "about": "Lisa", "target": 1},
    {"description": "I want to play", "action": "play", "about": "ball", "target": 3},
]})


def test_plan_needs_at_most_three_wants(db, monkeypatch):
    monkeypatch.setattr(wants_module.ollama, "chat", fake_chat(PLAN))
    WantsModule("nep", 100).run(BrainState(stats=Stats(), day=1))
    assert db.rows == []


def test_planning_makes_checkable_wants(db, monkeypatch):
    plan = json.loads(PLAN)
    plan["wants"] = plan["wants"][1:]
    calls = []
    monkeypatch.setattr(wants_module.ollama, "chat", fake_chat(json.dumps(plan), calls))
    state = BrainState(stats=Stats(), day=1)

    assert WantsModule("nep", 100).run(state) is True

    assert [(r["action"], r["about"]) for r in db.rows] == [
        ("reply_to_message", "Mark"),
        ("reply_to_message", None),
        ("play", None),
    ]
    assert len(state.wants) == 3
    assert "Your goals for today" in state.history[-1]["content"]
    prompt = calls[0]["messages"][1]["content"]
    assert "<people>\n- Mark: Has a dog called Pip.\n</people>" in prompt
    assert "<yesterday>\n- nothing yet\n</yesterday>" in prompt


def test_reading_want_gets_a_topic_embedding(db, monkeypatch):
    plan = {"wants": [json.loads(PLAN)["wants"][0]]}
    monkeypatch.setattr(wants_module.ollama, "chat", fake_chat(json.dumps(plan)))
    WantsModule("nep", 100).run(BrainState(stats=Stats(), day=1))
    assert db.rows[0]["about_embedding"] == SPACE


def test_no_new_plan_while_wants_are_open(db, monkeypatch):
    db.add("I want to play", "play", None, 1, 1, None)
    calls = []
    monkeypatch.setattr(wants_module.ollama, "chat", fake_chat("{}", calls))

    assert WantsModule("nep", 100).run(BrainState(stats=Stats(), day=1)) is False
    assert calls == []


def test_failed_plan_waits_before_trying_again(db, monkeypatch):
    calls = []
    monkeypatch.setattr(wants_module.ollama, "chat", fake_chat("not json", calls))
    wants = WantsModule("nep", 10_000)

    wants.run(BrainState(stats=Stats(), day=1, tick=5))
    wants.run(BrainState(stats=Stats(), day=1, tick=5 + PLAN_COOLDOWN - 1))
    assert len(calls) == 1
    wants.run(BrainState(stats=Stats(), day=1, tick=5 + PLAN_COOLDOWN))
    assert len(calls) == 2


def test_new_day_expires_old_wants_with_a_little_disappointment(db, monkeypatch):
    monkeypatch.setattr(wants_module.ollama, "chat", fake_chat("not json"))
    wants = WantsModule("nep", 100)
    state = BrainState(stats=Stats(mood=50), day=1)
    wants.run(state)
    db.add("I want to play", "play", None, 2, 1, None)

    state.day = 2
    wants.run(state)

    assert db.rows[0]["status"] == "expired"
    assert state.stats.mood == 45
    assert any("did not manage" in m["content"] for m in state.history)


def test_planning_waits_while_busy(db, monkeypatch):
    calls = []
    monkeypatch.setattr(wants_module.ollama, "chat", fake_chat(PLAN, calls))
    state = BrainState(stats=Stats(), day=1)
    state.busy = True
    assert WantsModule("nep", 100).run(state) is False
    assert calls == []


def acted(action: str, **fields) -> BrainState:
    state = BrainState(stats=Stats(mood=50), day=1, tick=3)
    state.decision = Choice(reason="test", action=action)
    state.result = {"text": "done"}
    for name, value in fields.items():
        setattr(state, name, value)
    return state


def test_tracker_counts_and_celebrates(db):
    db.add("I want to play", "play", None, 2, 1, None)
    tracker = WantsTracker()

    state = acted("play", wants=db.active())
    assert tracker.run(state) is True
    assert db.rows[0]["progress"] == 1
    assert state.celebrate_ticks == 0

    state = acted("play", wants=db.active())
    tracker.run(state)
    assert db.rows[0]["status"] == "done"
    assert state.wants == []
    assert state.wants_today[0]["status"] == "done"
    assert state.stats.mood == 65
    assert state.celebrate_ticks > 0
    assert db.events[0][0] == "Balto achieved his goal: I want to play"


def test_tracker_ignores_other_actions(db):
    db.add("I want to play", "play", None, 1, 1, None)
    assert WantsTracker().run(acted("eat", wants=db.active())) is False
    assert db.rows[0]["progress"] == 0


def test_talking_want_needs_the_right_person(db):
    db.add("I want to ask Mark about Pip", "reply_to_message", "Mark", 1, 1, None)

    assert WantsTracker().run(acted("reply_to_message", wants=db.active(), conversation_with="Lisa")) is False
    assert WantsTracker().run(acted("reply_to_message", wants=db.active(), conversation_with="mark")) is True


def test_reading_want_matches_topic_or_title(db):
    db.add("I want to learn about space", "read_article", "space", 3, 1, SPACE)

    def read(topic, embedding):
        return acted("read_article", wants=db.active(), reading={"topic": topic}, article={"embedding": embedding})

    assert WantsTracker().run(read("dogs", DOGS)) is False
    assert WantsTracker().run(read("outer space", DOGS)) is True
    assert WantsTracker().run(read("rockets", SPACE)) is True
    assert db.rows[0]["progress"] == 2


@pytest.fixture
def quiet_board(monkeypatch):
    monkeypatch.setattr(attention_module, "load_messages", list)
    monkeypatch.setattr(attention_module, "load_open_conversations", list)


class Always(random.Random):
    def random(self):
        return 0.0


class Never(random.Random):
    def random(self):
        return 0.99


PLAY_WANT = {"id": 1, "description": "I want to play", "action": "play", "about": None, "about_embedding": None, "target": 3, "progress": 1}


def test_bored_balto_thinks_of_his_want(quiet_board):
    state = BrainState(stats=Stats(excitement=5), wants=[PLAY_WANT])
    AttentionModule(Never()).run(state)
    assert state.want == PLAY_WANT
    assert state.focus is not None
    assert "You want to: I want to play (1/3)" in state.focus


def test_idle_balto_sometimes_works_on_his_want(quiet_board):
    state = BrainState(stats=Stats(), wants=[PLAY_WANT])
    AttentionModule(Always()).run(state)
    assert state.decision is None
    assert state.want == PLAY_WANT

    state = BrainState(stats=Stats(), wants=[PLAY_WANT])
    AttentionModule(Never()).run(state)
    assert state.decision is not None
    assert state.decision.action == "skip"


def test_attention_takes_turns_between_wants(quiet_board):
    read = {**PLAY_WANT, "id": 2, "action": "read_article", "description": "I want to learn about space"}
    picked = set()
    attention = AttentionModule(random.Random(1))
    for _ in range(20):
        state = BrainState(stats=Stats(excitement=5), wants=[PLAY_WANT, read])
        attention.run(state)
        assert state.want is not None
        picked.add(state.want["id"])
    assert picked == {1, 2}


def test_talking_wants_wait_for_the_visitor(quiet_board, monkeypatch):
    talk = {**PLAY_WANT, "action": "reply_to_message", "about": "Mark", "description": "I want to ask Mark about Pip"}
    state = BrainState(stats=Stats(excitement=5), wants=[talk])
    AttentionModule(Always()).run(state)
    assert state.want is None

    monkeypatch.setattr(attention_module, "load_open_conversations", lambda: [{"id": 1, "user": "Mark", "message": "hoi"}])
    state = BrainState(stats=Stats(), wants=[talk])
    AttentionModule(Never()).run(state)
    assert state.focus is not None
    assert "You wanted to talk with Mark today!" in state.focus


def test_reading_want_picks_a_matching_article(monkeypatch):
    articles = [
        {"id": 1, "title": "Puppy's", "source": "nu.nl", "url": "u1", "text": "t", "embedding": DOGS},
        {"id": 2, "title": "Mars", "source": "nu.nl", "url": "u2", "text": "t", "embedding": SPACE},
    ]
    monkeypatch.setattr(interests_module, "load_unread_articles", lambda: articles)
    monkeypatch.setattr(interests_module, "load_interests", lambda: [{"topic": "dogs", "weight": 1.0, "embedding": DOGS}])
    state = BrainState(stats=Stats(), tick=5000)
    state.focus = "You have time to work on your goal."
    state.want = {"action": "read_article", "about_embedding": SPACE}

    assert InterestsModule(10_000, Never()).run(state) is True
    assert state.article is not None
    assert state.article["id"] == 2


def test_decision_sees_the_wants(monkeypatch):
    calls = []
    monkeypatch.setattr(decision_module.ollama, "chat", fake_chat(json.dumps({"reason": "fun", "action": "play"}), calls))
    state = BrainState(stats=Stats(), wants=[PLAY_WANT])

    DecisionModule("nep").run(state)

    assert "<wants>\n- I want to play (1/3)\n</wants>" in calls[0]["messages"][-1]["content"]
