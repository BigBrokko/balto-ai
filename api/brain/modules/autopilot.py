from agent.actions import Action, Choice
from brain.state import BrainState


NEEDS: dict[str, Action] = {
    "energy": "sleep",
    "fullness": "eat",
    "hydration": "drink",
}
CRITICAL = 20


class AutopilotModule:
    name = "autopilot"

    def run(self, state: BrainState) -> bool:
        if state.busy:
            return False
        stats = state.stats.return_stats()
        urgent = {stat: stats[stat] for stat in NEEDS if stats[stat] < CRITICAL}
        if not urgent:
            return False

        lowest = min(urgent, key=lambda stat: urgent[stat])
        action = NEEDS[lowest]

        state.decision = Choice(
            reason=f"autopilot: {lowest} is {urgent[lowest]:.0f}",
            action=action,
            importance=2,
        )
        state.remember({
            "role": "user",
            "content": f"Your body acted on its own: {action} (your {lowest} was very low).",
        })
        return True