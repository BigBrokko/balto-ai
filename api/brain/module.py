from typing import Protocol

from brain.state import BrainState


class Module(Protocol):
    name: str

    def run(self, state: BrainState) -> None: ...