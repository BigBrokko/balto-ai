import random

from brain.modules.body import PENDING_FIELDS
from brain.state import BrainState
from core.world import Place, World

WANDER = 0.1
WANDER_RADIUS = 5


class NavigationModule:
    name = "autopilot"

    def __init__(self, world: World, rng: random.Random | None = None):
        self.world = world
        self.rng = rng or random.Random()

    def run(self, state: BrainState) -> bool:
        choice = state.decision
        if choice is None or state.path:
            return False

        if choice.action == "skip":
            return self._wander(state)

        route = self._route(choice.action, state)
        if route is None:
            return False

        place, path = route
        if not path:
            state.facing = place.face
            return False

        state.pending = {
            "decision": choice,
            "face": place.face,
            **{name: getattr(state, name) for name in PENDING_FIELDS},
        }
        state.path = path
        state.decision = None
        return True

    def _route(self, action: str, state: BrainState) -> tuple[Place, list[tuple[int, int]]] | None:
        if action == "play":
            options = self.world.spots_beside(state.ball)
        else:
            options = [self.world.places[action]] if action in self.world.places else []

        routes = []
        for place in options:
            path = self.world.find_path(state.position, place.tile)
            if path is not None:
                routes.append((place, path))
        if options and not routes:
            print(f"No route for {action}, Balto acts where he stands")
        return min(routes, key=lambda route: len(route[1]), default=None)

    def _wander(self, state: BrainState) -> bool:
        if self.rng.random() >= WANDER:
            return False
        target = self.world.random_tile_near(state.position, WANDER_RADIUS, self.rng)
        path = self.world.find_path(state.position, target) if target else None
        if not path:
            return False
        state.path = path
        return True
