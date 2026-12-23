from dataclasses import dataclass, field

from agent.actions import Choice
from agent.agent import Stats


@dataclass
class BrainState:
    stats: Stats
    tick: int = 0
    day: int = 0
    history: list[dict] = field(default_factory=list)
    last_read: tuple[int, int] | None = None
    position: tuple[int, int] = (0, 0)
    facing: str = "right"
    path: list[tuple[int, int]] = field(default_factory=list)
    pending: dict | None = None
    pose: str = "idle"
    pose_ticks: int = 0
    speech: str | None = None
    speech_ticks: int = 0
    speech_queue: str | None = None
    ball: tuple[int, int] = (0, 0)
    wants: list[dict] = field(default_factory=list)
    wants_today: list[dict] = field(default_factory=list)
    celebrate_ticks: int = 0
    last_article: dict | None = None
    intention: dict | None = None

    decision: Choice | None = None
    result: dict | None = None
    trace: list[str] = field(default_factory=list)
    focus: str | None = None
    memories: list[str] = field(default_factory=list)
    reply_text: str | None = None
    conversation_with: str | None = None
    conversation: list[dict] = field(default_factory=list)
    person: dict | None = None
    bored: bool = False
    urgent: bool = False
    article: dict | None = None
    reading: dict | None = None
    busy: bool = False
    steps: list[tuple[int, int]] = field(default_factory=list)
    want: dict | None = None
    request: dict | None = None

    def start_tick(self, tick: int, day: int):
        self.tick = tick
        self.day = day
        self.decision = None
        self.result = None
        self.trace = []
        self.focus = None
        self.memories = []
        self.reply_text = None
        self.conversation_with = None
        self.conversation = []
        self.person = None
        self.bored = False
        self.urgent = False
        self.article = None
        self.reading = None
        self.busy = False
        self.steps = []
        self.want = None
        self.request = None

    def remember(self, message: dict, max_size: int = 12):
        self.history.append(message)
        self.history = self.history[-max_size:]
