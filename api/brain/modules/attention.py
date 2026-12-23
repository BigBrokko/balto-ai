import random

from agent.actions import Choice, clean, format_board
from brain.modules.wants import describe
from brain.state import BrainState
from core.db import load_messages, load_open_conversations, set_conversation_answered

BORED = 30
MAX_ATTEMPTS = 3
MOTIVATION = 0.05
PURSUABLE = ("play", "read_article")


class AttentionModule:
    name = "attention"

    def __init__(self, rng: random.Random | None = None):
        self._attempts: dict[str, int] = {}
        self.rng = rng or random.Random()

    def run(self, state: BrainState) -> bool:
        if state.busy or state.decision is not None:
            return False

        conversation = self._next_conversation()
        if conversation:
            user, messages = conversation
            state.conversation_with = user
            state.conversation = messages
            state.urgent = True
            state.focus = (
                f"You are talking with {clean(user)}. Their messages:\n"
                f"{format_board(messages)}\n"
                "You can answer with reply_to_message."
            )
            if any(w["action"] == "reply_to_message" and (w["about"] or "").lower() == user.lower() for w in state.wants):
                state.focus += f"\nYou wanted to talk with {clean(user)} today!"
            return True

        unread = load_messages()
        if unread:
            names = sorted({clean(m["user"]) for m in unread})
            state.urgent = True
            state.focus = (
                f"There are {len(unread)} new messages on the messageboard "
                f"from {', '.join(names)}."
            )
            return True

        pursuable = [w for w in state.wants if w["action"] in PURSUABLE]
        want = self.rng.choice(pursuable) if pursuable else None
        if state.stats.excitement < BORED:
            state.bored = True
            state.focus = "You are bored and want something to do."
            if want:
                state.want = want
                state.focus += f"\nYou want to: {describe(want)}"
            return True

        if want and self.rng.random() < MOTIVATION:
            state.want = want
            state.focus = f"You have time to work on your goal: {describe(want)}"
            return True

        state.decision = Choice(
            reason="attention: nothing needs attention",
            action="skip",
            importance=1,
        )
        return True

    def _next_conversation(self) -> tuple[str, list[dict]] | None:
        open_messages = load_open_conversations()
        users = list(dict.fromkeys(m["user"] for m in open_messages))
        self._attempts = {u: n for u, n in self._attempts.items() if u in users}

        for user in users:
            self._attempts[user] = self._attempts.get(user, 0) + 1
            if self._attempts[user] > MAX_ATTEMPTS:
                set_conversation_answered(user)
                del self._attempts[user]
                continue
            return user, [m for m in open_messages if m["user"] == user]
        return None
