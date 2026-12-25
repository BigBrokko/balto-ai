import json
from datetime import date
from types import SimpleNamespace

import pytest

import brain.modules.wishes as wishes_module
from agent.agent import Stats
from brain.modules.wishes import CHECK_EVERY, GRANT_CHECK_EVERY, WishesModule
from brain.state import BrainState

TICKS_IN_DAY = 17280
IDEA = {"capability": "draw", "wish": "Mag ik leren tekenen?", "reason": "Ik heb zoveel over kunst gelezen."}


class FakeWishes:
    def __init__(self):
        self.rows: list[dict] = []
        self.events: list[tuple] = []
        self.interests = [{"topic": "art", "weight": 0.9}, {"topic": "space", "weight": 0.6}]

    def add(self, wish_date, day, tick, interest, capability, wish, reason):
        self.rows.append({
            "id": len(self.rows) + 1, "wish_date": wish_date, "interest": interest, "capability": capability,
            "wish": wish, "reason": reason, "status": "open", "noticed": 0,
        })

    def on(self, wish_date):
        return any(r["wish_date"] == wish_date for r in self.rows)

    def grants(self):
        return [r for r in self.rows if r["status"] == "granted" and not r["noticed"]]

    def noticed(self, wish_id):
        next(r for r in self.rows if r["id"] == wish_id)["noticed"] = 1


class Calendar:
    def __init__(self):
        self.day = date(2026, 12, 23)

    def __call__(self) -> date:
        return self.day


@pytest.fixture
def db(monkeypatch):
    fake = FakeWishes()
    monkeypatch.setattr(wishes_module, "add_wish", fake.add)
    monkeypatch.setattr(wishes_module, "has_wish_on", fake.on)
    monkeypatch.setattr(wishes_module, "load_wishes", lambda: list(reversed(fake.rows)))
    monkeypatch.setattr(wishes_module, "load_interests", lambda: fake.interests)
    monkeypatch.setattr(wishes_module, "load_unnoticed_grants", fake.grants)
    monkeypatch.setattr(wishes_module, "set_wish_noticed", fake.noticed)
    monkeypatch.setattr(wishes_module, "store_event", lambda *args: fake.events.append(args))
    return fake


def fake_chat(answer: dict, calls: list):
    def chat(**kwargs):
        calls.append(kwargs)
        return SimpleNamespace(message=SimpleNamespace(content=json.dumps(answer)))
    return chat


def bored(tick: int = 100) -> BrainState:
    state = BrainState(stats=Stats(excitement=10))
    state.tick = tick
    state.bored = True
    return state


def module(calendar: Calendar | None = None) -> WishesModule:
    return WishesModule("nep", ticks_in_day=TICKS_IN_DAY, today=calendar or Calendar())


def test_strong_interest_becomes_a_wish(db, monkeypatch):
    calls = []
    monkeypatch.setattr(wishes_module.llm, "chat", fake_chat(IDEA, calls))
    state = bored()

    assert module().run(state) is True

    assert db.rows[0]["interest"] == "art"
    assert db.rows[0]["capability"] == "draw"
    assert db.rows[0]["wish_date"] == "2026-12-23"
    assert state.speech_queue == "Mag ik leren tekenen?"
    assert "<interest>art</interest>" in calls[0]["messages"][1]["content"]
    assert "- play" in calls[0]["messages"][1]["content"]


def test_only_one_wish_per_day(db, monkeypatch):
    calls = []
    monkeypatch.setattr(wishes_module.llm, "chat", fake_chat(IDEA, calls))
    db.interests.append({"topic": "music", "weight": 0.95})
    calendar = Calendar()
    wishes = module(calendar)

    wishes.run(bored(100))
    wishes.run(bored(100 + CHECK_EVERY))
    assert len(db.rows) == 1

    calendar.day = date(2026, 12, 24)
    monkeypatch.setattr(wishes_module.llm, "chat", fake_chat({**IDEA, "capability": "sing"}, calls))
    wishes.run(bored(100 + 2 * CHECK_EVERY))
    assert [r["capability"] for r in db.rows] == ["draw", "sing"]


def test_restart_remembers_todays_wish(db, monkeypatch):
    calls = []
    monkeypatch.setattr(wishes_module.llm, "chat", fake_chat(IDEA, calls))
    db.add("2026-12-23", 1, 5, "music", "sing", "Mag ik zingen?", "Muziek!")

    assert module().run(bored()) is False
    assert calls == []


def test_no_wish_without_a_strong_interest(db, monkeypatch):
    calls = []
    monkeypatch.setattr(wishes_module.llm, "chat", fake_chat(IDEA, calls))
    db.interests = [{"topic": "space", "weight": 0.6}]

    assert module().run(bored()) is False
    assert calls == []


def test_no_wish_while_not_bored(db, monkeypatch):
    calls = []
    monkeypatch.setattr(wishes_module.llm, "chat", fake_chat(IDEA, calls))
    state = bored()
    state.bored = False

    assert module().run(state) is False
    assert calls == []


def test_never_wishes_for_what_he_can_do(db, monkeypatch):
    calls = []
    monkeypatch.setattr(wishes_module.llm, "chat", fake_chat({**IDEA, "capability": "Play"}, calls))

    module().run(bored())

    assert db.rows == []


def test_interest_he_already_wished_for_is_skipped(db, monkeypatch):
    calls = []
    monkeypatch.setattr(wishes_module.llm, "chat", fake_chat(IDEA, calls))
    db.add("2026-12-20", 1, 5, "Art", "paint", "Mag ik schilderen?", "Kunst!")

    assert module().run(bored()) is False
    assert calls == []


def test_granted_wish_makes_balto_happy(db):
    db.add("2026-12-20", 1, 5, "art", "draw", "Mag ik leren tekenen?", "Kunst!")
    db.rows[0]["status"] = "granted"
    state = BrainState(stats=Stats(mood=50))
    wishes = module()

    assert wishes.run(state) is True

    assert state.stats.mood > 50
    assert state.celebrate_ticks > 0
    assert state.speech_queue is not None
    assert "draw" in state.speech_queue
    assert db.rows[0]["noticed"] == 1
    assert "granted" in db.events[0][0]

    state.tick = GRANT_CHECK_EVERY
    assert wishes.run(state) is False
