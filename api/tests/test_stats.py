from agent.actions import EFFECTS
from agent.agent import Stats
from brain.modules.attention import BORED
from brain.modules.autopilot import CRITICAL, NEEDS
from brain.modules.decision import PLAY_ENERGY, VERY_BORED

THINK_EVERY = 600
HOURS = 4


def live(hours: int) -> tuple[Stats, dict[str, int], dict[str, float]]:
    stats = Stats()
    last_thought = -THINK_EVERY
    counts = {"body": 0, "play": 0}
    lowest = {"mood": 100.0, "excitement": 100.0}

    for tick in range(hours * 3600):
        stats.next_tick()
        needs = {stat: getattr(stats, stat) for stat in NEEDS if getattr(stats, stat) < CRITICAL}
        if needs:
            stats.apply(EFFECTS[NEEDS[min(needs, key=lambda s: needs[s])]])
            counts["body"] += 1
        elif stats.excitement < BORED and stats.energy >= PLAY_ENERGY:
            thinking = tick - last_thought >= THINK_EVERY
            if thinking or stats.excitement < VERY_BORED:
                stats.apply(EFFECTS["play"])
                counts["play"] += 1
                if thinking:
                    last_thought = tick
        if tick > 3600:
            lowest = {stat: min(lowest[stat], getattr(stats, stat)) for stat in lowest}
    return stats, counts, lowest


def test_body_needs_leave_room_for_playing():
    _, counts, _ = live(HOURS)
    assert counts["body"] < 30
    assert counts["play"] >= counts["body"] / 3


def test_mood_and_excitement_stay_up():
    _, _, lowest = live(HOURS)
    assert lowest["excitement"] > 15
    assert lowest["mood"] > 20


def test_stats_never_go_below_zero():
    stats = Stats(mood=0.01, excitement=0.01)
    stats.next_tick()
    assert stats.mood == 0
    assert stats.excitement == 0
