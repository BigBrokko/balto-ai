import random

import pytest

import brain.modules.interests as interests_module
from agent.agent import Stats
from brain.modules.interests import READ_COOLDOWN, STARTING_INTERESTS, InterestsLearningModule, InterestsModule
from brain.state import BrainState

SPACE = [1.0, 0.0]
ANIMALS = [0.0, 1.0]


class NoExplore(random.Random):
    def random(self):
        return 0.99


class AlwaysExplore(random.Random):
    def random(self):
        return 0.0

    def choice(self, seq):
        return seq[-1]


@pytest.fixture
def world(monkeypatch):
    data = {
        "articles": [
            {"id": 1, "title": "Nieuwe planeet ontdekt", "source": "nu.nl", "url": "https://www.nu.nl/1", "text": "x", "embedding": SPACE},
            {"id": 2, "title": "Puppy's in het asiel", "source": "nu.nl", "url": "https://www.nu.nl/2", "text": "y", "embedding": ANIMALS},
        ],
        "interests": [
            {"topic": "space", "weight": 0.2, "embedding": SPACE},
            {"topic": "animals", "weight": 0.9, "embedding": ANIMALS},
        ],
        "saved": [],
        "embeddings": {"space": SPACE, "animals": ANIMALS, "dogs": ANIMALS, "cooking": [0.7, -0.7]},
    }
    monkeypatch.setattr(interests_module, "load_unread_articles", lambda: data["articles"])
    monkeypatch.setattr(interests_module, "load_interests", lambda: data["interests"])
    monkeypatch.setattr(interests_module, "save_interest", lambda *args: data["saved"].append(args))
    monkeypatch.setattr(interests_module, "embed_text", lambda text: data["embeddings"].get(text, [1.0, 1.0]))
    return data


def bored_state(**kwargs) -> BrainState:
    state = BrainState(stats=Stats(excitement=10), tick=500, day=0, **kwargs)
    state.bored = True
    state.focus = "You are bored and want something to do."
    return state


def test_does_nothing_when_not_bored(world):
    state = bored_state()
    state.bored = False
    assert InterestsModule(100, NoExplore()).run(state) is False
    assert state.article is None


def test_picks_article_that_matches_interests(world):
    state = bored_state()

    assert InterestsModule(100, NoExplore()).run(state) is True

    assert state.article is not None
    assert state.article["id"] == 2
    assert state.focus is not None
    assert "<article>Puppy's in het asiel</article>" in state.focus


def test_sometimes_explores(world):
    state = bored_state()
    InterestsModule(100, AlwaysExplore()).run(state)
    assert state.article is not None
    assert state.article["id"] == 2


def test_waits_after_reading(world):
    state = bored_state(last_read=(0, 500 - READ_COOLDOWN + 1))
    assert InterestsModule(100, NoExplore()).run(state) is False

    state = bored_state(last_read=(0, 500 - READ_COOLDOWN))
    assert InterestsModule(100, NoExplore()).run(state) is True


def test_cooldown_counts_across_days(world):
    state = bored_state(last_read=(0, 90))
    state.day, state.tick = 1, 10
    assert InterestsModule(100, NoExplore()).run(state) is False


def test_seeds_starting_interests_when_empty(world):
    world["interests"] = []
    InterestsModule(100, NoExplore()).run(bored_state())
    assert [call[0] for call in world["saved"]] == STARTING_INTERESTS


def read_state(topic: str, rating: int) -> BrainState:
    state = BrainState(stats=Stats(), tick=7, day=2)
    state.reading = {"summary": "s", "topic": topic, "rating": rating}
    state.result = {"article": {"title": "t", "source": "nu.nl", "url": "u", "rating": rating}}
    return state


def test_learning_strengthens_similar_interest(world):
    state = read_state("dogs", 10)

    assert InterestsLearningModule().run(state) is True

    assert world["saved"] == [("animals", 1.0, ANIMALS)]
    assert state.last_read == (2, 7)


def test_learning_weakens_boring_interest(world):
    InterestsLearningModule().run(read_state("space", 1))
    topic, weight, _ = world["saved"][0]
    assert topic == "space"
    assert weight == pytest.approx(0.12)


def test_learning_adds_new_interest_when_fascinating(world):
    InterestsLearningModule().run(read_state("cooking", 8))
    assert world["saved"] == [("cooking", 0.5, [0.7, -0.7])]


def test_learning_ignores_new_boring_topic(world):
    InterestsLearningModule().run(read_state("cooking", 4))
    assert world["saved"] == []


def test_learning_skips_other_actions(world):
    state = BrainState(stats=Stats())
    state.result = {"text": "Balto ate something"}
    assert InterestsLearningModule().run(state) is False
