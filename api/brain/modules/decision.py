import ollama
from pydantic import ValidationError

from agent.actions import Choice, tools_to_prompt
from agent.agent import PROMPT_TEMPLATE
from brain.state import BrainState


class DecisionModule:
    name = "decision"

    def __init__(self, model: str):
        self.model = model
        self.prompt = PROMPT_TEMPLATE.format(tools=tools_to_prompt())

    def run(self, state: BrainState) -> None:
        stats = ", ".join(f"{n}: {v:.0f}" for n, v in state.stats.return_stats().items())
        user_msg = {"role": "user", "content": f"Stats: {stats}"}

        response = ollama.chat(
            model=self.model,
            messages=[{"role": "system", "content": self.prompt}] + state.history + [user_msg],
            format=Choice.model_json_schema(),
            think=False,
        )

        try:
            state.decision = Choice.model_validate_json(response.message.content)
        except ValidationError as e:
            print("could not parse response:", e)
            return

        state.remember(user_msg)
        state.remember({"role": "assistant", "content": response.message.content})