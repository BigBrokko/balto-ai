import os
import time
from dataclasses import dataclass

import ollama
from pydantic import ValidationError

from agent.actions import EFFECTS, Choice, execute, get_tools

MODEL = os.getenv("MODEL", "qwen3.5:9b")

@dataclass
class Stats:
    """
    Dataclass for the stats of the agent
    """
    def __init__(self, mood: float = 100, energy: float = 100, fullness: float = 100, hydration: float = 100, excitement: float = 100):
        self.mood: float = mood
        self.energy: float = energy
        self.fullness: float = fullness
        self.hydration: float = hydration
        self.excitement: float = excitement

    def next_tick(self):
        self.mood = max(0, self.mood - 0.2)
        self.energy = max(0, self.energy - 1)
        self.fullness = max(0, self.fullness - 0.333)
        self.hydration = max(0, self.hydration - 0.25)
        self.excitement = max(0, self.excitement - 3)

    def apply(self, effects: dict):
        for stat, amount in effects.items():
            setattr(self, stat, min(100, getattr(self, stat) + amount))

    def return_stats(self):
        return {
            "mood": self.mood,
            "energy": self.energy,
            "fullness": self.fullness,
            "hydration": self.hydration,
            "excitement": self.excitement
        }

class Balto:
    """
    The class for the agent.
    """
    def __init__(self, model, stats: Stats):
        self.model = model
        self.tools = get_tools()
        self.stats = stats
        self.prompt = f"""
                        You are Balto, a living being with the following stats:
                        - Mood (0 means bad mood, 100 means good mood)
                        - Energy (0 means tired, 100 means energetic)
                        - Fullness (0 means starving, 100 means full)
                        - Hydration (0 means dehydrated, 100 means well-hydrated)
                        - Excitement (0 means bored, 100 means excited)
                        You choice actions based on your stats. Talking gives a mood and excitement boost. You can choose to eat, sleep, drink, talk, or skip a turn.
                        The stats are from 0 to 100, where 100 is the best. Choose one action based on your stats. If you have nothing to do, you can skip a turn.
                        Also give a reason for your choice, and if you choose to talk, give a text to say. The text should be in Dutch.
                        you also need to give an importance for your action, from 1 to 10, where 10 is the most important. also add the importance to the reason for your choice.
                        """


    def step(self, message: str):
        self.stats.next_tick()
        stats = f"Stats: {self.stats.return_stats()}"

        response = ollama.chat(
            model=self.model,
            messages=[
                {"role": "system", "content": self.prompt},
                {"role": "user", "content": str(message) + " " + stats}
            ],
            format=Choice.model_json_schema(),
            think=False
        )

        for call in response.message.tool_calls or []:
            print(execute(call.function.name, call.function.arguments))

        try:
            choice = Choice.model_validate_json(response.message.content)
        except ValidationError as e:
            print("could not parse response:", e)
            return

        arguments = {"text": choice.text, "importance": choice.importance} if choice.text else {"importance": choice.importance}
        print(f"DEBUG: {arguments}")
        result = execute(choice.action, arguments)
        if result is not None:
            self.stats.apply(EFFECTS[choice.action])
            return result
        return

    def test_step(self):
        self.stats.next_tick()
        print(f"Stats:\n    Mood: {self.stats.return_stats()['mood']},\n    Energy: {self.stats.return_stats()['energy']},\n    Fullness: {self.stats.return_stats()['fullness']},\n    Hydration: {self.stats.return_stats()['hydration']},\n    Excitement: {self.stats.return_stats()['excitement']}")


if __name__ == "__main__":
    agent = Balto(MODEL, Stats())
    step_count = 0
    while True:
        step_count += 1
        print(f"step: {step_count}")
        agent.step("")
        time.sleep(1)
        