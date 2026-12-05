from brain.state import BrainState


class FeelingsModule:
    name = "feelings"

    def run(self, state: BrainState) -> None:
        state.stats.next_tick()