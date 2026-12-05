import math

from brain.state import BrainState
from core.db import embed_text, load_memories


def cosine_similarity(a: list[float], b: list[float]) -> float:
    dot = sum(x * y for x, y in zip(a, b))
    norm_a = math.sqrt(sum(x * x for x in a))
    norm_b = math.sqrt(sum(y * y for y in b))
    if norm_a == 0 or norm_b == 0:
        return 0.0
    return dot / (norm_a * norm_b)


def recency(age_in_ticks: int, decay: float = 0.999) -> float:
    return decay ** max(age_in_ticks, 0)


def last_observation(state: BrainState) -> str | None:
    """Tijdelijk (tot stap 4): het laatste wat Balto meemaakte, zoals berichten die hij las."""
    for message in reversed(state.history):
        if message["role"] == "user" and not message["content"].startswith("Stats:"):
            return message["content"]
    return None


class MemoryModule:
    name = "memory"

    def __init__(self, ticks_in_day: int, top_k: int = 5):
        self.ticks_in_day = ticks_in_day
        self.top_k = top_k
        self._last_query: str | None = None
        self._last_embedding: list[float] = []

    def run(self, state: BrainState) -> bool:
        if state.decision is not None:
            return False

        query = state.focus or last_observation(state)
        if not query:
            return False

        if query != self._last_query:
            self._last_embedding = embed_text(query)
            self._last_query = query

        now = state.day * self.ticks_in_day + state.tick
        scored: list[tuple[float, str]] = []
        for memory in load_memories():
            age = now - (memory["day"] * self.ticks_in_day + memory["tick"])
            score = (
                recency(age)
                + memory["importance"] / 10
                + cosine_similarity(self._last_embedding, memory["embedding"])
            )
            scored.append((score, memory["text"]))

        scored.sort(reverse=True)
        state.memories = [text for _, text in scored[: self.top_k]]
        return bool(state.memories)