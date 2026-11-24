from typing import Literal

from pydantic import BaseModel, Field, ValidationError


class Choice(BaseModel):
    reason: str = Field(description="The reason for the choice")
    action: Literal["eat", "sleep", "drink", "talk", "skip"]
    text: str = Field(description="The text to say if Balto wants to talk")
    importance: int = Field(default=1, ge=1, le=10, description="The importance of the action, from 1 to 10, where 10 is the most important")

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

def eat(importance: int):
    """
    Actions for eating something
    """
    return {"text": "Balto ate something", "importance": importance}

def sleep(importance: int):
    """
    Actions for sleeping
    """
    return {"text": "Balto is sleeping", "importance": importance}

def drink(importance: int):
    """
    Actions for drinking
    """
    return {"text": "Balto is drinking", "importance": importance}

def skip(importance: int):
    """
    Actions for skipping a turn
    """
    return {"text": "Balto skipped a turn", "importance": importance}

def talk(text: str, importance: int):
    """
    Actions for talking, with a text to say. This gives a mood and excitement boost to Balto.
    """
    return {"text": f"Balto says: {text}", "importance": importance}

EXECUTER = {
    "eat": (EatArgs, eat),
    "sleep": (SleepArgs, sleep),
    "drink": (DrinkArgs, drink),
    "talk": (TalkArgs, talk),
    "skip": (SkipArgs, skip)
}

EFFECTS = {
    "eat":   {"fullness": 30},
    "sleep": {"energy": 40},
    "drink": {"hydration": 35},
    "talk":  {"mood": 15, "excitement": 20},
    "skip":  {"mood": 0}
}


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