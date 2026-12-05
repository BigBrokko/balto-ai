from agent.actions import EFFECTS, execute
from brain.state import BrainState


class ActingModule:
    name = "actions"

    def run(self, state: BrainState) -> None:
        choice = state.decision
        if choice is None:
            return  # niemand heeft iets besloten, dus niets te doen

        arguments = choice.model_dump(exclude={"reason", "action"}, exclude_none=True)
        result = execute(choice.action, arguments)
        if result is None:
            return

        state.stats.apply(EFFECTS[choice.action])
        if result.get("observation"):
            state.remember({"role": "user", "content": result["observation"]})
        state.result = result