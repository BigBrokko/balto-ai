import os
import time
from dataclasses import dataclass

import ollama
from pydantic import ValidationError

from agent.actions import EFFECTS, Choice, execute, get_tools

MODEL = os.getenv("MODEL", "qwen3.5:4b")

@dataclass
class Stats:
    """
    Dataclass for the stats of the agent
    """
    def __init__(self, mood: float = 100, energy: float = 100, hunger: float = 100, thirst: float = 100, boredom: float = 100):
        self.mood: float = mood
        self.energy: float = energy
        self.hunger: float = hunger
        self.thirst: float = thirst
        self.boredom: float = boredom

    def next_tick(self):
        self.mood = max(0, self.mood - 0.2)
        self.energy = max(0, self.energy - 1)
        self.hunger = max(0, self.hunger - 0.333)
        self.thirst = max(0, self.thirst - 0.25)
        self.boredom = max(0, self.boredom - 0.1)

    def apply(self, effects: dict):
        for stat, amount in effects.items():
            setattr(self, stat, min(100, getattr(self, stat) + amount))

    def return_stats(self):
        return {
            "mood": self.mood,
            "energy": self.energy,
            "hunger": self.hunger,
            "thirst": self.thirst,
            "boredom": self.boredom
        }

class Balto:
    """
    The class for the agent.
    """
    def __init__(self, model, stats: Stats):
        self.model = model
        self.tools = get_tools()
        self.stats = stats

    def step(self, message: str):
        self.stats.next_tick()
        stats = f"Stats: {self.stats.return_stats()}"

        response = ollama.chat(
            model=self.model,
            messages=[
                {"role": "system", "content": f"You are a living being. You have certain stats from 0 to 100, 100 means that the stat is satisfied. You have certain actions{self.tools}, choose one based on your stats. If you have nothing to do, you can skip a turn."},
                {"role": "user", "content": str(message) + " " + stats}
            ],
            format=Choice.model_json_schema(),
            think=False
            # tools=self.tools
        )

        print("DEBUG:", response.done_reason)

        for call in response.message.tool_calls or []:
            print(execute(call.function.name, call.function.arguments))

        try:
            choice = Choice.model_validate_json(response.message.content)
        except ValidationError as e:
            print("could not parse response:", e)
            return

        print(f"reason: {choice.reason}")

        arguments = {"text": choice.text} if choice.text else {}
        result = execute(choice.action, arguments)
        if result is not None:
            self.stats.apply(EFFECTS[choice.action])
            return result
        return

    def test_step(self):
        self.stats.next_tick()
        print(f"Stats:\n    Mood: {self.stats.return_stats()['mood']},\n    Energy: {self.stats.return_stats()['energy']},\n    Hunger: {self.stats.return_stats()['hunger']},\n    Thirst: {self.stats.return_stats()['thirst']},\n    Boredom: {self.stats.return_stats()['boredom']}")


if __name__ == "__main__":
    agent = Balto(MODEL, Stats())
    step_count = 0
    while True:
        step_count += 1
        print(f"step: {step_count}")
        agent.step("")
        time.sleep(1)
        