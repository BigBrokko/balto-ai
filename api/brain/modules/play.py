import random

from brain.state import BrainState
from core.world import World

KICK_RADIUS = 4


class PlayModule:
    name = "actions"

    def __init__(self, world: World, rng: random.Random | None = None):
        self.world = world
        self.rng = rng or random.Random()

    def run(self, state: BrainState) -> bool:
        if not state.result or not state.decision or state.decision.action != "play":
            return False

        for _ in range(10):
            target = self.world.random_tile_near(state.ball, KICK_RADIUS, self.rng)
            if target and target != state.position and self.world.spots_beside(target):
                state.ball = target
                return True
        return False
