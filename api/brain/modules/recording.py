from brain.state import BrainState
from core.db import store_event

NOT_WORTH_REMEMBERING = {"skip"}


class RecordingModule:
    name = "memory"

    def __init__(self):
        self._last_text: str | None = None

    def run(self, state: BrainState) -> bool:
        if not state.result or not state.decision:
            return False
        if state.decision.action in NOT_WORTH_REMEMBERING:
            return False

        text = str(state.result.get("text"))
        if text == self._last_text:
            return False

        store_event(text, state.tick, state.day, int(state.result.get("importance", 1)))
        self._last_text = text
        return True
