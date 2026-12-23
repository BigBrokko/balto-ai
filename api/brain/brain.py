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
        state = self.state
        decision = state.decision
        article = state.article
        return {
            "active": self.active,
            "trace": list(self.state.trace),
            "last_trace": list(self.last_trace),
            "focus": self.state.focus,
            "conversation_with": self.state.conversation_with,
            "decision": {"action": decision.action, "reason": decision.reason} if decision else None,
            "article": {"title": article["title"], "source": article["source"], "url": article["url"]} if article else None,
            "last_article": (
                {key: state.last_article[key] for key in ("title", "source", "url")} if state.last_article else None
            ),
            "want": state.want["description"] if state.want else None,
            "wants": [
                {"description": w["description"], "progress": w["progress"], "target": w["target"], "status": w["status"]}
                for w in state.wants_today
            ],
            "world": {
                "x": state.position[0],
                "y": state.position[1],
                "facing": state.facing,
                "pose": "walk" if state.path else state.pose if state.pose_ticks else "idle",
                "speech": state.speech,
                "ball": {"x": state.ball[0], "y": state.ball[1]},
                "steps": [list(step) for step in state.steps],
                "celebrating": state.celebrate_ticks > 0,
            },
        }
