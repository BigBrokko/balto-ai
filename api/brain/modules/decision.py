import math
import time
from collections.abc import Callable

from pydantic import ValidationError

from agent.actions import Choice, clean, tools_to_prompt
from agent.agent import PROMPT_TEMPLATE
from brain.modules.wants import describe
from brain.state import BrainState
from core import llm


NUM_CTX = 8192
VERY_BORED = 10
PLAY_ENERGY = 25


class DecisionModule:
    name = "decision"

    def __init__(self, model: str, think_every: float = 0, clock: Callable[[], float] = time.monotonic):
        self.model = model
        self.prompt = PROMPT_TEMPLATE.format(tools=tools_to_prompt())
        self.think_every = think_every
        self.clock = clock
        self.last_thought: float | None = None

    def run(self, state: BrainState) -> bool:
        if state.busy or state.decision is not None:
            return False
        now = self.clock()
        if not state.urgent and self.last_thought is not None and now - self.last_thought < self.think_every:
            minutes = math.ceil((self.think_every - (now - self.last_thought)) / 60)
            if state.bored and state.stats.excitement < VERY_BORED and state.stats.energy >= PLAY_ENERGY:
                state.decision = Choice(reason="decision: so bored, grabbing my ball", action="play", importance=1)
            else:
                state.decision = Choice(reason=f"decision: resting, next thought in {minutes} min", action="skip", importance=1)
            return True
        self.last_thought = now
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

        response = llm.chat(
            model=self.model,
            messages=[{"role": "system", "content": self.prompt}] + state.history + [user_msg],
            schema=Choice.model_json_schema(),
            options={"num_ctx": NUM_CTX},
        )

        content = response.message.content or ""
        try:
            state.decision = Choice.model_validate_json(content)
        except ValidationError:
            tokens = getattr(response, "prompt_eval_count", None)
            print(f"Decision gave no valid choice ({content[:40]!r}, prompt was {tokens} tokens); forgetting the oldest half of the history")
            state.history = state.history[len(state.history) // 2 :]
            return True

        focus = f"\nFocus: {state.focus.splitlines()[0]}" if state.focus else ""
        state.remember({"role": "user", "content": f"Stats: {stats}{focus}"})
        state.remember({"role": "assistant", "content": content})
        return True