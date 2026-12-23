import json
from types import SimpleNamespace

import httpx
import pytest

import brain.modules.requests as requests_module
import brain.modules.writer as writer_module
from agent import actions
from agent.actions import Choice
from agent.agent import Stats
from brain.modules.acting import ActingModule
from brain.modules.requests import IntentionModule, RequestModule, decision_text, willing
from brain.modules.writer import WriterModule
from brain.state import BrainState

KNOL = {"url": "https://nl.wikipedia.org/wiki/Enzo_Knol", "title": "Enzo Knol", "source": "wikipedia",
        "text": "Enzo Knol is een Nederlandse youtuber."}


def fake_chat(answer, calls=None):
    def chat(**kwargs):
        if calls is not None:
            calls.append(kwargs)
        return SimpleNamespace(message=SimpleNamespace(content=answer))
    return chat


@pytest.fixture(autouse=True)
def chat_history(monkeypatch):
    history: list[dict] = []
    monkeypatch.setattr(requests_module, "load_chat_with", lambda user: history)
    return history


@pytest.fixture
def wikipedia(monkeypatch):
    found = {"article": KNOL, "searched": []}

    def search(topic):
        found["searched"].append(topic)
        if isinstance(found["article"], Exception):
            raise found["article"]
        return found["article"]

    monkeypatch.setattr(requests_module, "search_wikipedia", search)
    monkeypatch.setattr(requests_module, "save_requested_article", lambda url, title, source, text: {
        "id": 7, "url": url, "title": title, "source": source, "text": text, "embedding": [1.0]})
    return found


def talking(message: str, stats: Stats | None = None) -> BrainState:
    state = BrainState(stats=stats or Stats())
    state.conversation_with = "chefke"
    state.conversation = [{"id": 5, "user": "chefke", "message": message}]
    state.focus = "You are talking with chefke."
    return state


def test_bored_balto_says_yes_to_playing():
    assert willing("play", Stats(excitement=10)) == (True, "spelen klinkt heerlijk")


def test_busy_or_tired_balto_says_no_to_playing():
    assert willing("play", Stats(excitement=90))[0] is False
    assert willing("play", Stats(excitement=10, energy=10)) == (False, "je bent te moe om te spelen")


def test_full_balto_does_not_eat():
    assert willing("eat", Stats(fullness=95))[0] is False
    assert willing("eat", Stats(fullness=40))[0] is True


def test_understands_a_play_request(monkeypatch):
    monkeypatch.setattr(requests_module.ollama, "chat", fake_chat(json.dumps({"action": "play"})))
    state = talking("ga eens met de bal spelen", Stats(excitement=10))

    assert RequestModule("nep").run(state) is True

    assert state.request is not None
    assert state.request["action"] == "play"
    assert state.request["agree"] is True
    assert state.focus is not None
    assert "chefke asks you to: play. You decided: yes." in state.focus


def test_chatting_is_not_a_request(monkeypatch):
    monkeypatch.setattr(requests_module.ollama, "chat", fake_chat(json.dumps({"action": "none"})))
    state = talking("hoi balto, hoe gaat het?")
    RequestModule("nep").run(state)
    assert state.request is None


def test_reading_request_looks_up_wikipedia(monkeypatch, wikipedia):
    asked = {"action": "read_article", "topics": ["Nathan van der Gunst", "Acid"]}
    monkeypatch.setattr(requests_module.ollama, "chat", fake_chat(json.dumps(asked)))
    state = talking("lees over Nathan van der gunst, of onder zijn youtubenaam Acid")

    RequestModule("nep").run(state)

    assert wikipedia["searched"] == [["Nathan van der Gunst", "Acid"]]
    assert state.request is not None
    assert state.request["agree"] is True
    assert state.request["article"]["title"] == "Enzo Knol"
    assert state.request["article"]["requested_by"] == "chefke"


@pytest.mark.parametrize("result", [None, httpx.ConnectError("offline")])
def test_nothing_found_is_a_polite_no(monkeypatch, wikipedia, result):
    wikipedia["article"] = result
    monkeypatch.setattr(requests_module.ollama, "chat", fake_chat(json.dumps({"action": "read_article", "topics": ["xyzzy"]})))
    state = talking("lees over xyzzy")

    RequestModule("nep").run(state)

    assert state.request is not None
    assert state.request["agree"] is False
    assert state.request["reason"] == "je kon niks vinden over xyzzy"


def test_understands_each_message_only_once(monkeypatch):
    calls = []
    monkeypatch.setattr(requests_module.ollama, "chat", fake_chat(json.dumps({"action": "play"}), calls))
    module = RequestModule("nep")

    assert module.run(talking("speel!", Stats(excitement=10))) is True
    second = talking("speel!", Stats(excitement=10))
    assert module.run(second) is False

    assert len(calls) == 1
    assert second.request is not None
    assert second.request["action"] == "play"


def test_writer_hears_the_decision(monkeypatch):
    calls = []
    monkeypatch.setattr(writer_module.ollama, "chat", fake_chat("Nee hoor, ik ben moe!", calls))
    state = talking("ga eens spelen")
    state.decision = Choice(reason="answer", action="reply_to_message")
    state.request = {"action": "play", "topic": None, "by": "chefke", "article": None, "agree": False, "reason": "je bent te moe om te spelen"}

    WriterModule("nep").run(state)

    prompt = calls[0]["messages"][1]["content"]
    assert "Besluit: Je zegt nee, want je bent te moe om te spelen." in prompt
    assert "Zeg nooit dat je niet op internet kunt." in calls[0]["messages"][0]["content"]


def test_yes_becomes_a_promise_that_is_kept(monkeypatch):
    monkeypatch.setattr(actions, "set_conversation_answered", lambda user: None)
    state = talking("ga eens spelen")
    state.decision = Choice(reason="answer", action="reply_to_message")
    state.reply_text = "Ja, leuk!"
    state.request = {"action": "play", "topic": None, "by": "chefke", "article": None, "agree": True, "reason": "x"}

    ActingModule().run(state)
    assert state.intention == {"action": "play", "article": None, "by": "chefke"}

    state.start_tick(2, 0)
    assert IntentionModule().run(state) is True
    assert state.decision is not None
    assert state.decision.action == "play"
    assert state.intention is None


def test_no_is_not_a_promise(monkeypatch):
    monkeypatch.setattr(actions, "set_conversation_answered", lambda user: None)
    state = talking("ga eens spelen")
    state.decision = Choice(reason="answer", action="reply_to_message")
    state.reply_text = "Nee hoor"
    state.request = {"action": "play", "topic": None, "by": "chefke", "article": None, "agree": False, "reason": "x"}

    ActingModule().run(state)
    assert state.intention is None


def test_promise_waits_while_busy():
    state = BrainState(stats=Stats())
    state.intention = {"action": "play", "article": None, "by": "chefke"}
    state.busy = True
    assert IntentionModule().run(state) is False
    assert state.intention is not None


def test_requested_article_is_read_and_answered_in_the_chat(monkeypatch):
    monkeypatch.setattr(actions, "mark_article_read", lambda *args: None)
    state = BrainState(stats=Stats())
    state.intention = {"action": "read_article", "by": "chefke", "article": {**KNOL, "id": 7, "requested_by": "chefke"}}

    IntentionModule().run(state)
    assert state.article is not None
    state.reading = {"summary": "A Dutch youtuber.", "topic": "youtube", "rating": 8, "reaction": "Wat een grappige gast!"}
    ActingModule().run(state)

    assert state.result is not None
    assert state.result["reply"] == {"to": "chefke", "message": "“Enzo Knol” — Wat een grappige gast!"}
    assert state.speech_queue == "@chefke “Enzo Knol” — Wat een grappige gast!"
    assert "because chefke asked" in state.result["text"]


def test_correction_is_understood_with_the_earlier_chat(monkeypatch, chat_history):
    chat_history.extend([
        {"id": 1, "user": "chefke", "message": "lees eens over enzoknol"},
        {"id": 2, "user": "Balto", "message": "@chefke “Slavische talen” — Wat leuk!"},
        {"id": 5, "user": "chefke", "message": "enzoknol is geen slavische taal"},
    ])
    calls = []
    monkeypatch.setattr(requests_module.ollama, "chat", fake_chat(json.dumps({"action": "none"}), calls))

    RequestModule("nep").run(talking("enzoknol is geen slavische taal"))

    prompt = calls[0]["messages"][1]["content"]
    assert "<chat>\nchefke: lees eens over enzoknol\nBalto: @chefke “Slavische talen” — Wat leuk!\n</chat>" in prompt
    assert prompt.count("enzoknol is geen slavische taal") == 1


def test_writer_sees_what_balto_said_before(monkeypatch, chat_history):
    chat_history.append({"id": 2, "user": "Balto", "message": "@chefke “Slavische talen” — Wat leuk!"})
    calls = []
    monkeypatch.setattr(writer_module.ollama, "chat", fake_chat("Oeps, foutje!", calls))
    state = talking("enzoknol is geen slavische taal")
    state.decision = Choice(reason="answer", action="reply_to_message")

    WriterModule("nep").run(state)

    prompt = calls[0]["messages"][1]["content"]
    assert "Eerder gesprek:\n<chat>\nBalto: @chefke “Slavische talen” — Wat leuk!\n</chat>" in prompt
    assert "geef dat dan eerlijk en vrolijk toe" in calls[0]["messages"][0]["content"]


def test_decision_text_names_the_article():
    request = {"action": "read_article", "agree": True, "reason": "je bent nieuwsgierig", "article": {"title": "Enzo Knol"}}
    assert decision_text(request) == "Je zegt ja (je bent nieuwsgierig): je gaat zo op je telefoon lezen over “Enzo Knol”."
