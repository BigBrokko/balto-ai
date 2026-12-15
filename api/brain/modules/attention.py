from agent.actions import Choice, clean, format_board
from brain.state import BrainState
from core.db import load_messages, load_open_conversations, set_conversation_answered

BORED = 30
MAX_ATTEMPTS = 3


class AttentionModule:
    name = "attention"

    def __init__(self):
        self._attempts: dict[str, int] = {}

    def run(self, state: BrainState) -> bool:
        if state.busy or state.decision is not None:
            return False

        conversation = self._next_conversation()
        if conversation:
            user, messages = conversation
            state.conversation_with = user
            state.conversation = messages
            state.focus = (
                f"You are talking with {clean(user)}. Their messages:\n"
                f"{format_board(messages)}\n"
                "You can answer with reply_to_message."
            )
            return True

        unread = load_messages()
        if unread:
            names = sorted({clean(m["user"]) for m in unread})
            state.focus = (
                f"There are {len(unread)} new messages on the messageboard "
                f"from {', '.join(names)}."
            )
            return True

        if state.stats.excitement < BORED:
            state.bored = True
            state.focus = "You are bored and want something to do."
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
