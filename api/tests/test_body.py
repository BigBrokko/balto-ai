import random

from agent import actions
from agent.actions import Choice
from agent.agent import Stats
from brain.brain import Brain
from brain.modules.acting import ActingModule
from brain.modules.attention import AttentionModule
from brain.modules.autopilot import AutopilotModule
from brain.modules.body import SPEECH_TICKS, STEPS_PER_TICK, BodyModule
from brain.modules.navigation import NavigationModule
from brain.modules.play import PlayModule
from brain.state import BrainState
from core.world import World


def world() -> World:
    rows = ["......", ".####.", "......"]
    walls = [1 if c == "#" else 0 for row in rows for c in row]
    places = [
        {"name": "voerbak", "x": 5 * 16 + 8, "y": 2 * 16 + 8, "properties": [{"name": "actions", "value": "eat"}, {"name": "face", "value": "left"}]},
        {"name": "prikbord", "x": 0 * 16 + 8, "y": 0 * 16 + 8, "properties": [{"name": "actions", "value": "reply_to_message"}]},
    ]
    return World({
        "width": 6, "height": 3, "tilewidth": 16, "tileheight": 16,
        "layers": [
            {"name": "walls", "type": "tilelayer", "data": walls},
            {"name": "places", "type": "objectgroup", "objects": places},
        ],
    })


class NeverWander(random.Random):
    def random(self):
        return 0.99


class AlwaysWander(random.Random):
    def random(self):
        return 0.0


def test_far_away_action_becomes_a_walk():
    state = BrainState(stats=Stats(), position=(0, 2))
    state.decision = Choice(reason="honger", action="eat")

    assert NavigationModule(world(), NeverWander()).run(state) is True

    assert state.decision is None
    assert state.path == [(1, 2), (2, 2), (3, 2), (4, 2), (5, 2)]
    assert state.pending is not None
    assert state.pending["decision"].action == "eat"


def test_action_on_the_spot_happens_now():
    state = BrainState(stats=Stats(), position=(5, 2))
    state.decision = Choice(reason="honger", action="eat")

    assert NavigationModule(world(), NeverWander()).run(state) is False

    assert state.decision is not None
    assert state.facing == "left"


def test_body_walks_a_few_tiles_per_tick_and_faces_the_way():
    state = BrainState(stats=Stats(), position=(5, 2))
    state.path = [(4, 2), (3, 2), (2, 2), (1, 2), (0, 2)]

    assert BodyModule().run(state) is True

    assert STEPS_PER_TICK == 3
    assert state.steps == [(4, 2), (3, 2), (2, 2)]
    assert state.position == (2, 2)
    assert state.facing == "left"
    assert state.busy is True
    assert state.path == [(1, 2), (0, 2)]


def test_body_stops_at_the_end_of_the_path():
    state = BrainState(stats=Stats(), position=(2, 2))
    state.path = [(1, 2)]

    BodyModule().run(state)

    assert state.steps == [(1, 2)]
    assert state.path == []


def test_arrival_restores_the_prepared_action():
    state = BrainState(stats=Stats(), position=(0, 1))
    state.path = [(0, 0)]
    state.pending = {
        "decision": Choice(reason="antwoorden", action="reply_to_message"),
        "face": "right",
        "reply_text": "Hoi Mark!",
        "conversation_with": "Mark",
        "conversation": [{"id": 1, "user": "Mark", "message": "hoi"}],
        "person": None,
        "article": None,
        "reading": None,
        "request": None,
    }

    BodyModule().run(state)

    assert state.decision is not None
    assert state.decision.action == "reply_to_message"
    assert state.reply_text == "Hoi Mark!"
    assert state.conversation_with == "Mark"
    assert state.pending is None
    assert state.facing == "right"


def test_thinking_modules_rest_while_walking():
    state = BrainState(stats=Stats(energy=5, excitement=5), position=(0, 0))
    state.busy = True

    assert AutopilotModule().run(state) is False
    assert AttentionModule().run(state) is False
    assert state.decision is None


def test_reading_does_not_need_a_walk():
    state = BrainState(stats=Stats(), position=(0, 2))
    state.decision = Choice(reason="nieuwsgierig", action="read_article")

    assert NavigationModule(world(), NeverWander()).run(state) is False

    assert state.path == []
    assert state.decision is not None


def test_idle_balto_sometimes_wanders():
    state = BrainState(stats=Stats(), position=(0, 0))
    state.decision = Choice(reason="niks", action="skip")

    assert NavigationModule(world(), AlwaysWander(3)).run(state) is True

    assert state.path
    assert state.decision is not None
    assert state.pending is None


class Hungry:
    name = "decision"

    def run(self, state: BrainState) -> bool:
        if state.busy or state.path or state.stats.fullness >= 60:
            return False
        state.decision = Choice(reason="honger", action="eat")
        return True


def test_eating_far_away_takes_a_walk_then_happens():
    brain = Brain(
        BrainState(stats=Stats(fullness=50), position=(0, 2)),
        [BodyModule(), Hungry(), NavigationModule(world(), NeverWander()), ActingModule()],
    )

    results = [brain.step(tick, 0) for tick in range(1, 4)]

    assert results[:2] == [None, None]
    assert results[2] is not None
    assert results[2]["text"] == "Balto ate something"
    assert brain.state.position == (5, 2)
    assert brain.state.facing == "left"
    assert brain.snapshot()["world"]["pose"] == "eat"
    assert brain.last_trace == ["autopilot", "actions"]


def test_reply_shows_a_speech_bubble_for_a_while(monkeypatch):
    monkeypatch.setattr(actions, "set_conversation_answered", lambda user: None)
    state = BrainState(stats=Stats(), position=(0, 0))
    state.decision = Choice(reason="antwoorden", action="reply_to_message")
    state.conversation_with = "Mark"
    state.reply_text = "Hoi!"

    ActingModule().run(state)
    assert state.speech_queue == "@Mark Hoi!"

    BodyModule().run(state)
    assert state.speech == "@Mark Hoi!"
    for _ in range(SPEECH_TICKS - 1):
        BodyModule().run(state)
    assert state.speech == "@Mark Hoi!"
    BodyModule().run(state)
    assert state.speech is None


def test_balto_remembers_the_last_article(monkeypatch):
    monkeypatch.setattr(actions, "mark_article_read", lambda *args: None)
    state = BrainState(stats=Stats())
    state.decision = Choice(reason="nieuwsgierig", action="read_article")
    state.article = {"id": 3, "title": "Zeehond gered", "source": "nu.nl", "url": "https://www.nu.nl/3"}
    state.reading = {"summary": "A seal was rescued.", "topic": "animals", "rating": 8, "reaction": "Lief!"}

    ActingModule().run(state)
    state.start_tick(2, 0)

    assert state.article is None
    assert state.last_article is not None
    assert state.last_article["url"] == "https://www.nu.nl/3"
    assert state.speech_queue == "“Zeehond gered” — Lief!"


def test_reaction_waits_until_reading_is_done():
    state = BrainState(stats=Stats(), position=(0, 0))
    state.pose, state.pose_ticks = "read", 3
    state.speech_queue = "Wat lief!"

    BodyModule().run(state)
    assert state.speech is None
    assert state.busy is True

    state.busy = False
    BodyModule().run(state)
    assert state.speech is None

    state.busy = False
    BodyModule().run(state)
    assert state.speech == "Wat lief!"
    assert state.busy is False


def test_balto_walks_next_to_the_ball_to_play():
    state = BrainState(stats=Stats(), position=(0, 2), ball=(4, 0))
    state.decision = Choice(reason="verveling", action="play")

    assert NavigationModule(world(), NeverWander()).run(state) is True

    assert state.path[-1] in [(3, 0), (5, 0)]
    assert state.pending is not None
    assert state.pending["face"] == ("right" if state.path[-1] == (3, 0) else "left")


def test_play_kicks_the_ball_somewhere_else():
    state = BrainState(stats=Stats(), position=(3, 0), ball=(4, 0))
    state.decision = Choice(reason="verveling", action="play")
    state.result = {"text": "Balto played with his ball"}

    assert PlayModule(world(), random.Random(4)).run(state) is True

    assert state.ball != (4, 0)
    assert state.ball != state.position
    assert world().walkable(state.ball)


def test_ball_stays_put_for_other_actions():
    state = BrainState(stats=Stats(), position=(3, 0), ball=(4, 0))
    state.decision = Choice(reason="honger", action="eat")
    state.result = {"text": "Balto ate something"}

    assert PlayModule(world()).run(state) is False
    assert state.ball == (4, 0)
