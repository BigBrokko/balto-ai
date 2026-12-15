from brain.module import Module
from brain.state import BrainState


class Brain:
    def __init__(self, state: BrainState, modules: list[Module]):
        self.state = state
        self.modules = modules
        self.active: str | None = None
        self.last_trace: list[str] = []

    def step(self, tick: int, day: int) -> dict | None:
        self.state.start_tick(tick, day)
        try:
            for module in self.modules:
                self.active = module.name
                if module.run(self.state):
                    self.state.trace.append(module.name)
        finally:
            self.active = None
        self.last_trace = list(self.state.trace)
        return self.state.result

    def snapshot(self) -> dict:
        decision = self.state.decision
        article = self.state.article
        return {
            "active": self.active,
            "trace": list(self.state.trace),
            "last_trace": list(self.last_trace),
            "focus": self.state.focus,
            "conversation_with": self.state.conversation_with,
            "decision": {"action": decision.action, "reason": decision.reason} if decision else None,
            "article": {"title": article["title"], "source": article["source"], "url": article["url"]} if article else None,
        }
