import ollama
from pydantic import ValidationError

from agent.actions import Choice, clean, tools_to_prompt
from agent.agent import PROMPT_TEMPLATE
from brain.modules.wants import describe
from brain.state import BrainState


class DecisionModule:
    name = "decision"

    def __init__(self, model: str):
        self.model = model
        self.prompt = PROMPT_TEMPLATE.format(tools=tools_to_prompt())

    def run(self, state: BrainState) -> bool:
        if state.busy or state.decision is not None:
            return False
        stats = ", ".join(f"{n}: {v:.0f}" for n, v in state.stats.return_stats().items())
        prompt_text = f"Stats: {stats}"
        if state.focus:
            prompt_text += f"\n\nFocus: {state.focus}"
        if state.person:
            prompt_text += f"\n\n<person>\n{clean(state.person['summary'])}\n</person>"
        if state.wants:
            goals = "\n".join(f"- {describe(w)}" for w in state.wants)
            prompt_text += f"\n\n<wants>\n{goals}\n</wants>"
        if state.memories:
            remembered = "\n".join(f"- {m}" for m in state.memories)
            prompt_text += f"\n\n<memories>\n{remembered}\n</memories>"
        user_msg = {"role": "user", "content": prompt_text}

        response = ollama.chat(
            model=self.model,
            messages=[{"role": "system", "content": self.prompt}] + state.history + [user_msg],
            format=Choice.model_json_schema(),
            think=False,
        )

        content = response.message.content
        if not content:
            print("LLM gaf een leeg antwoord")
            return True
        
        try:
            state.decision = Choice.model_validate_json(content)
        except ValidationError as e:
            print("could not parse response:", e)
            return True

        state.remember(user_msg)
        state.remember({"role": "assistant", "content": content})
        return True