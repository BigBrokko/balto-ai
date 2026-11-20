class SimState:
    def __init__(self):
        self.tick = 0
        self.day = 0
        self.ticks_in_day = 17280
        self.tick_duration = 0.1
        self.stats_raw = {
            "mood": self.ticks_in_day,
            "energy": self.ticks_in_day,
            "hunger": self.ticks_in_day,
            "thirst": self.ticks_in_day,
            "boredom": self.ticks_in_day,
        }
        self.stats_percent = {stat: 100.0 for stat in self.stats_raw}

    def update(self):
        self.tick += 1

        # Update raw stats based on tick
        self.stats_raw["mood"] = self.stats_raw["mood"] - 0.2
        self.stats_raw["energy"] = self.stats_raw["energy"] - 1
        self.stats_raw["hunger"] = self.stats_raw["hunger"] - 0.333
        self.stats_raw["thirst"] = self.stats_raw["thirst"] - 0.17
        self.stats_raw["boredom"] = self.stats_raw["boredom"] - 0.25

        # Update percentage stats
        for stat in self.stats_percent:
            self.stats_percent[stat] = (self.stats_raw[stat] / self.ticks_in_day) * 100

        # Reset tick and increment day if a full day has passed
        if self.tick >= self.ticks_in_day:
            self.tick = 0
            self.day += 1


def run_simulation(sim_state: SimState, num_ticks: int):
    lines = 0
    for _ in range(num_ticks):
        sim_state.update()
        if lines:
            print(f"\033[{lines}F", end="")
        for stat, value in sim_state.stats_percent.items():
            print(f"{stat.capitalize()}: {value:.2f}\033[K")
        lines = len(sim_state.stats_percent)
