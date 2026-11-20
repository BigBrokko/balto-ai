"""
This file is for testing the simulation loop.
It initializes the simulation state and runs the simulation for a specified number of ticks.
Works in the terminal and prints the stats in a formatted way.
The simulation state is updated every tick, and the stats are printed in a loop until the specified number of ticks is reached.
"""

from core.loop import SimState, run_simulation

sim_state = SimState()


def main():
    num_ticks = 17280  # Number of ticks to simulate
    run_simulation(sim_state, num_ticks)
    return 0


if __name__ == "__main__":
    main()
