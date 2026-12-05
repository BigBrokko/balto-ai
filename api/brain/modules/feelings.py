from brain.state import BrainState


class FeelingsModule:
    name = "feelings"

    def run(self, state: BrainState) -> bool:
        state.stats.next_tick()
        return True