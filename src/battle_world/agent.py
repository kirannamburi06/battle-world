"""State owned by the simulation, never handed to a decision controller."""

from collections import deque
from dataclasses import asdict, dataclass, field

from .controllers import Controller, Observation
from .navigation import footprint
from .profiles import Profile
from .world import Position


@dataclass(slots=True)
class Agent:
    profile: Profile
    task: str
    home: Position
    position: Position
    controller: Controller
    path: deque[Position] = field(default_factory=deque)
    progress: float = 0.0
    motion: list[dict[str, float]] = field(default_factory=list)
    manual: bool = False

    @property
    def name(self) -> str:
        return self.profile.name

    def observe(self, tick: int, minutes: int) -> Observation:
        return Observation(self.profile, self.position, self.home, tick, minutes)

    def reserved(self) -> set[Position]:
        """Reserve the entire edge while moving between tile centers."""
        if self.progress:
            return footprint(self.position, self.path[0])
        return {self.position}

    def snapshot(self) -> dict:
        task = self.task
        if self.manual:
            remaining = len(self.path)
            task = f"En route · {remaining} step{'s' if remaining != 1 else ''}"
        return dict(
            **asdict(self.profile),
            x=self.position.x,
            y=self.position.y,
            task=task,
            motion=[p.copy() for p in self.motion],
            controller="Manual" if self.manual else self.controller.label,
            destination=asdict(self.path[-1]) if self.path else None,
        )
