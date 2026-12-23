from brain.state import BrainState

PENDING_FIELDS = ("reply_text", "conversation_with", "conversation", "person", "article", "reading", "request")
POSES = {"sleep": ("sleep", 20), "eat": ("eat", 3), "drink": ("eat", 3), "read_article": ("read", 8), "play": ("play", 6)}
SPEECH_TICKS = 8
STEPS_PER_TICK = 3


class BodyModule:
    name = "autopilot"

    def run(self, state: BrainState) -> bool:
        state.pose_ticks = max(0, state.pose_ticks - 1)
        state.speech_ticks = max(0, state.speech_ticks - 1)
        state.celebrate_ticks = max(0, state.celebrate_ticks - 1)
        if not state.speech_ticks:
            state.speech = None
        if state.speech_queue and not state.pose_ticks:
            state.speech, state.speech_ticks = state.speech_queue, SPEECH_TICKS
            state.speech_queue = None
        if state.pose_ticks:
            state.busy = True

        if not state.path:
            return False

        state.busy = True
        for _ in range(STEPS_PER_TICK):
            if not state.path:
                break
            step = state.path.pop(0)
            dx = step[0] - state.position[0]
            if dx:
                state.facing = "right" if dx > 0 else "left"
            state.steps.append(step)
            state.position = step

        if not state.path and state.pending:
            pending, state.pending = state.pending, None
            state.facing = pending["face"]
            state.decision = pending["decision"]
            for name in PENDING_FIELDS:
                setattr(state, name, pending[name])
        return True
