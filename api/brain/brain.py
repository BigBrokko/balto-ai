from brain.module import Module
from brain.state import BrainState


class Brain:
    def __init__(self, state: BrainState, modules: list[Module]):
        self.state = state
        self.modules = modules

    def step(self, tick: int, day: int) -> dict | None:
        self.state.start_tick(tick, day)
        for module in self.modules:
            if module.run(self.state):
                self.state.trace.append(module.name)
        return self.state.result