import random

from agent.actions import clean
from brain.modules.memory import cosine_similarity
from brain.state import BrainState
from core.db import embed_text, load_interests, load_unread_articles, save_interest

STARTING_INTERESTS = ["animals", "nature", "space", "food", "music"]
STARTING_WEIGHT = 0.6
NEW_INTEREST_WEIGHT = 0.5
EXPLORE = 0.2
READ_COOLDOWN = 1800
SIMILAR = 0.75
LEARNING_RATE = 0.1
MIN_WEIGHT = 0.05


def interest_score(article: dict, interests: list[dict]) -> float:
    return max(
        (i["weight"] * cosine_similarity(article["embedding"], i["embedding"]) for i in interests),
        default=0.0,
    )


class InterestsModule:
    name = "interests"

    def __init__(self, ticks_in_day: int, rng: random.Random | None = None):
        self.ticks_in_day = ticks_in_day
        self.rng = rng or random.Random()

    def run(self, state: BrainState) -> bool:
        wanted = state.want if state.want and state.want["action"] == "read_article" else None
        if not (state.bored or wanted) or not self._rested(state):
            return False

        articles = load_unread_articles()
        if not articles:
            return False

        if wanted and wanted["about_embedding"]:
            article = max(articles, key=lambda a: cosine_similarity(a["embedding"], wanted["about_embedding"]))
        elif self.rng.random() < EXPLORE:
            article = self.rng.choice(articles)
        else:
            interests = self._interests()
            article = max(articles, key=lambda a: interest_score(a, interests))

        state.article = article
        state.focus = (
            f"{state.focus}\nThere is an article you could read: "
            f"<article>{clean(article['title'])}</article> ({article['source']})."
        )
        return True

    def _rested(self, state: BrainState) -> bool:
        if state.last_read is None:
            return True
        day, tick = state.last_read
        elapsed = (state.day - day) * self.ticks_in_day + state.tick - tick
        return elapsed >= READ_COOLDOWN

    def _interests(self) -> list[dict]:
        interests = load_interests()
        if interests:
            return interests
        for topic in STARTING_INTERESTS:
            save_interest(topic, STARTING_WEIGHT, embed_text(topic))
        return load_interests()


class InterestsLearningModule:
    name = "interests"

    def run(self, state: BrainState) -> bool:
        article = (state.result or {}).get("article")
        if not article or not state.reading:
            return False

        state.last_read = (state.day, state.tick)
        rating = article["rating"]
        topic = state.reading["topic"]
        topic_embedding = embed_text(topic)

        scored = [(cosine_similarity(topic_embedding, i["embedding"]), i) for i in load_interests()]
        similarity, closest = max(scored, key=lambda pair: pair[0], default=(0.0, None))

        if closest and similarity >= SIMILAR:
            weight = closest["weight"] + LEARNING_RATE * (rating - 5) / 5
            save_interest(closest["topic"], min(1.0, max(MIN_WEIGHT, weight)), closest["embedding"])
        elif rating >= 7:
            save_interest(topic, NEW_INTEREST_WEIGHT, topic_embedding)
        return True
