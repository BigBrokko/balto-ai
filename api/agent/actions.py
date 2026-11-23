from typing import Literal

from pydantic import BaseModel, Field, ValidationError


class Choice(BaseModel):
    reason: str = Field("Waarom kiest Balto dit?")
    action: Literal["eat", "sleep", "drink", "talk", "skip"]
    text: str | None = Field(default=None, description="The text to say if Balto wants to talk")

class TalkArgs(BaseModel):
    text: str = Field(description="The text to say if Balto wants to talk")

class EatArgs(BaseModel):
    pass
class DrinkArgs(BaseModel):
    pass
class SleepArgs(BaseModel):
    pass
class SkipArgs(BaseModel):
    pass

def eat():
    """
    Actions for eating something
    """
    return "Balto ate something"

def sleep():
    """
    Actions for sleeping
    """
    return "Balto is sleeping"

def drink():
    """
    Actions for drinking
    """
    return "Balto is drinking"

def skip():
    """
    Actions for skipping a turn
    """
    return "Balto skipped a turn"

def talk(text: str):
    return f"Balto says: {text}"

EXECUTER = {
    "eat": (EatArgs, eat),
    "sleep": (SleepArgs, sleep),
    "drink": (DrinkArgs, drink),
    "talk": (TalkArgs, talk),
    "skip": (SkipArgs, skip)
}

EFFECTS = {
    "eat":   {"hunger": 30},
    "sleep": {"energy": 40},
    "drink": {"thirst": 35},
    "talk":  {"mood": 15, "boredom": 20},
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