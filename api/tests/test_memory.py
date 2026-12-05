from brain.modules.memory import cosine_similarity, recency


def test_same_direction_is_one():
    assert cosine_similarity([1, 2, 3], [2, 4, 6]) == 1.0


def test_unrelated_is_zero():
    assert cosine_similarity([1, 0], [0, 1]) == 0.0


def test_recent_scores_higher_than_old():
    assert recency(0) == 1.0
    assert recency(10) > recency(1000)