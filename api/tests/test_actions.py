from agent import actions
from agent.actions import execute


def test_read_article_marks_it_read(monkeypatch):
    marked = []
    monkeypatch.setattr(actions, "mark_article_read", lambda *args: marked.append(args))

    result = execute("read_article", {
        "article_id": 3,
        "title": "Zeehond gered",
        "source": "nu.nl",
        "url": "https://www.nu.nl/3",
        "summary": "A young seal was rescued.",
        "rating": 9,
    })

    assert marked == [(3, "A young seal was rescued.", 9)]
    assert result is not None
    assert result["importance"] == 5
    assert result["article"]["url"] == "https://www.nu.nl/3"
    assert "<article>" in result["observation"]
    assert result["say"] == ""


def test_read_article_reaction_is_said_and_remembered(monkeypatch):
    monkeypatch.setattr(actions, "mark_article_read", lambda *args: None)

    result = execute("read_article", {
        "article_id": 3,
        "title": "Zeehond gered",
        "source": "nu.nl",
        "url": "https://www.nu.nl/3",
        "summary": "A young seal was rescued.",
        "rating": 9,
        "reaction": "Wat lief, een zeehondje!",
    })

    assert result is not None
    assert result["say"] == "Wat lief, een zeehondje!"
    assert result["text"].endswith("Balto thought: Wat lief, een zeehondje!")


def test_play_is_an_action():
    result = execute("play", {})
    assert result is not None
    assert result["text"] == "Balto played with his ball"


def test_read_article_needs_notes(monkeypatch):
    monkeypatch.setattr(actions, "mark_article_read", lambda *args: None)
    assert execute("read_article", {"article_id": 3}) is None
