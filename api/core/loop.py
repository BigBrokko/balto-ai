import os

from agent.agent import Balto, Stats

MODEL = os.getenv('MODEL', 'qwen3.5:4b')

class SimState:
    def __init__(self):
        self.tick = 0
        self.day = 0
        self.ticks_in_day = 17280
        self.tick_duration = 0.1

    def update(self):
        self.tick += 1

        # Update tick and increment day if a full day has passed
        if self.tick >= self.ticks_in_day:
            self.tick = 0
            self.day += 1


def run_simulation(sim_state: SimState, num_ticks: int):
    agent = Balto(MODEL, "agent/actions.json", Stats())
    for _ in range(num_ticks):
        sim_state.update()
        agent.step("")
