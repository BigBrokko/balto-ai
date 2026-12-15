import brain.modules.memory as memory_module
from agent.agent import Stats
from brain.modules.memory import MemoryModule, cosine_similarity, recency
from brain.state import BrainState


def test_same_direction_is_one():
    assert cosine_similarity([1, 2, 3], [2, 4, 6]) == 1.0


def test_unrelated_is_zero():
    assert cosine_similarity([1, 0], [0, 1]) == 0.0


def test_recent_scores_higher_than_old():
    assert recency(0) == 1.0
    assert recency(10) > recency(1000)

def test_reflections_are_searched_too(monkeypatch):
    event = {"text": "Balto ate something", "importance": 1, "tick": 5, "day": 0, "embedding": [0.0, 1.0]}
    reflection = {"text": "Mark loves his dog Pip.", "importance": 7, "tick": 5, "day": 0, "embedding": [1.0, 0.0]}
    monkeypatch.setattr(memory_module, "embed_text", lambda text: [1.0, 0.0])
    monkeypatch.setattr(memory_module, "load_memories", lambda: [event])
    monkeypatch.setattr(memory_module, "load_reflections", lambda: [reflection])
    state = BrainState(stats=Stats(), tick=5, day=0)
    state.focus = "Mark talks about Pip"

    MemoryModule(ticks_in_day=100, top_k=1).run(state)

    assert state.memories == ["Mark loves his dog Pip."]
