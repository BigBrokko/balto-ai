from typing import Literal

from pydantic import BaseModel, Field, ValidationError
from core.db import load_messages, mark_article_read, set_conversation_answered, set_message_to_seen

Action = Literal["eat", "sleep", "drink", "skip", "read_message_board", "reply_to_message", "read_article", "play"]

class Choice(BaseModel):
    reason: str = Field(description="Short reason for your choice")
    action: Action
    importance: int = Field(default=1, ge=1, le=10, description="How important this action is, from 1 (routine) to 10 (very important)")

class TalkArgs(BaseModel):
    text: str = Field(description="The text to say if Balto wants to talk")
    importance: int = Field(default=1, ge=1, le=10, description="The importance of the action, from 1 to 10, where 10 is the most important")

class EatArgs(BaseModel):
    importance: int = Field(default=1, ge=1, le=10, description="The importance of the action, from 1 to 10, where 10 is the most important")

class DrinkArgs(BaseModel):
    importance: int = Field(default=1, ge=1, le=10, description="The importance of the action, from 1 to 10, where 10 is the most important")

class SleepArgs(BaseModel):
    importance: int = Field(default=1, ge=1, le=10, description="The importance of the action, from 1 to 10, where 10 is the most important")

class SkipArgs(BaseModel):
    importance: int = Field(default=1, ge=1, le=10, description="The importance of the action, from 1 to 10, where 10 is the most important")

class ReadMessageBoardArgs(BaseModel):
    importance: int = Field(default=1, ge=1, le=10, description="The importance of the action, from 1 to 10, where 10 is the most important")

class ReadArticleArgs(BaseModel):
    article_id: int
    title: str = Field(min_length=1)
    source: str = Field(min_length=1)
    url: str = Field(min_length=1)
    summary: str = Field(min_length=1)
    rating: int = Field(ge=1, le=10)
    reaction: str = ""
    requested_by: str = ""
    importance: int = Field(default=1, ge=1, le=10)

class PlayArgs(BaseModel):
    importance: int = Field(default=1, ge=1, le=10)

class ReplyToMessage(BaseModel):
    user: str = Field(min_length=1, description="The name of the visitor you reply to")
    text: str = Field(min_length=1, description="Your reply in Dutch")
    importance: int = Field(default=1, ge=1, le=10, description="The importance of the action, from 1 to 10")




def clean(value: str) -> str:
    return value.replace("<", "").replace(">", "")


def format_board(messages: list[dict]) -> str:
    lines = [f"[{m['id']}] {clean(m['user'])}: {clean(m['message'])}" for m in messages]
    return "<messageboard>\n" + "\n".join(lines) + "\n</messageboard>"


def eat(importance: int):
    """Eat something."""
    return {"text": "Balto ate something", "importance": importance}

def sleep(importance: int):
    """Take a nap."""
    return {"text": "Balto is sleeping", "importance": importance}

def drink(importance: int):
    """Drink some water."""
    return {"text": "Balto is drinking", "importance": importance}

def skip(importance: int):
    """Do nothing this turn, when none of your stats need attention."""
    return {"text": "Balto skipped a turn", "importance": importance}

def talk(text: str, importance: int):
    """Say something out loud."""
    return {"text": f"Balto says: {text}", "importance": importance}

def read_message_board(importance: int):
    """Read new messages on the messageboard. Replying to one afterwards gives a much bigger boost."""
    messages = load_messages()
    if not messages:
        return {"text": "Balto checked the messageboard, but there were no new messages", "importance": importance}

    messages = list(reversed(messages))  # oudste eerst, zoals een gesprek
    set_message_to_seen(tuple(m["id"] for m in messages))
    said = "; ".join(f"{m['user']} said: {m['message']}" for m in messages)
    return {
        "text": f"Balto read the messageboard. {said}",
        "importance": max(importance, 5),
        "observation": (
            "You read the messageboard. New messages:\n"
            f"{format_board(messages)}\n"
            "You can answer one of them with reply_to_message."
        ),
    }

def reply_to_message(user: str, text: str, importance: int):
    """Reply to the visitor you are talking with (see Focus)."""
    set_conversation_answered(user)
    return {
        "text": f"Balto replied to {user}: {text}",
        "importance": max(importance, 5),
        "reply": {"to": user, "message": text},
    }

MAX_SPOKEN_TITLE = 50


def spoken_title(title: str) -> str:
    return title if len(title) <= MAX_SPOKEN_TITLE else title[: MAX_SPOKEN_TITLE - 1].rstrip() + "…"


def read_article(article_id: int, title: str, source: str, url: str, summary: str, rating: int, reaction: str, requested_by: str, importance: int):
    """Read the article mentioned under Focus on your phone, wherever you are. Satisfies your curiosity."""
    mark_article_read(article_id, summary, rating)
    thought = f" Balto thought: {reaction}" if reaction else ""
    say = f"“{spoken_title(title)}” — {reaction}" if reaction else f"Ik las net “{spoken_title(title)}”"
    asked = f" because {requested_by} asked" if requested_by else ""
    return {
        "text": f"Balto read '{title}' ({source}){asked}: {summary}{thought}",
        "importance": max(importance, 2 + rating // 3),
        "article": {"title": title, "source": source, "url": url, "rating": rating},
        "observation": f"You read an article. Your notes:\n<article>\n{title}: {summary}\n</article>",
        "say": say,
        **({"reply": {"to": requested_by, "message": say}} if requested_by else {}),
    }

def play(importance: int):
    """Play with your ball. Great fun when you are bored, but it makes you a bit tired."""
    return {"text": "Balto played with his ball", "importance": max(importance, 2)}

EXECUTER = {
    "eat": (EatArgs, eat),
    "sleep": (SleepArgs, sleep),
    "drink": (DrinkArgs, drink),
    #"talk": (TalkArgs, talk),
    "read_message_board": (ReadMessageBoardArgs, read_message_board),
    "reply_to_message": (ReplyToMessage, reply_to_message),
    "read_article": (ReadArticleArgs, read_article),
    "play": (PlayArgs, play),
    "skip": (SkipArgs, skip)
}

EFFECTS = {
    "eat":   {"fullness": 30},
    "sleep": {"energy": 40},
    "drink": {"hydration": 35},
    #"talk":  {"mood": 5, "excitement": 10},
    "read_message_board": {"mood": 5, "excitement": 5},
    "reply_to_message": {"mood": 15, "excitement": 20},
    "read_article": {"mood": 5, "excitement": 25},
    "play": {"mood": 10, "excitement": 40, "energy": -5},
    "skip":  {"mood": 0}
}

def tools_to_prompt() -> str:
    lines = []
    for name, (_, func) in EXECUTER.items():
        doc = (func.__doc__ or "").strip()
        effects = ", ".join(f"{stat} +{n}" for stat, n in EFFECTS[name].items())
        lines.append(f"- {name}: {doc} ({effects})")
    return "\n".join(lines)

def get_tools() -> list[dict]:
    tools = []
    for action, (ArgsModel, function) in EXECUTER.items():
        tools.append({
            "type": "function",
            "function": {
                "name": action,
                "description": function.__doc__,
                "parameters": ArgsModel.model_json_schema()
            }
        })
    return tools

def execute(action: str, arguments: dict | None = None):
    if action not in EXECUTER:
        raise ValueError(f"Unknown action: {action}")

    ArgsModel, action = EXECUTER[action]

    try:
        args = ArgsModel.model_validate(arguments or {})
    except ValidationError as e:
        print(f"Skipped invalid arguments for action {action}: {e}")
        return None

    return action(**args.model_dump())

if __name__ == "__main__":
    print(execute("eat"))