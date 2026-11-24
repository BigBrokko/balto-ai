import os

from agent.agent import Balto, Stats
from core.db import store_event

MODEL = os.getenv('MODEL', 'qwen3.5:4b')

class SimState:
    def __init__(self, tick: int = 0, day: int = 0):
        self.tick = tick
        self.day = day
        self.ticks_in_day = 17280
        self.tick_duration = 5

    def update(self):
        self.tick += 1

        # Update tick and increment day if a full day has passed
        if self.tick >= self.ticks_in_day:
            self.tick = 0
            self.day += 1

        return [{
            "tick": self.tick,
            "day": self.day
        }]


def run_simulation(sim_state: SimState, num_ticks: int):
    agent = Balto(MODEL, Stats())
    while True:
        sim_state.update()
        output = agent.step("")
        store_event(str(output.text), sim_state.day, int(output.importance))
