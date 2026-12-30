"""A controller sees immutable input and proposes one action at a time."""

from dataclasses import dataclass
from random import Random
from typing import Protocol

from .world import Position


@dataclass(frozen=True, slots=True)
class Observation:
    name: str
    position: Position
    home: Position
    tick: int
    minutes: int


@dataclass(frozen=True, slots=True)
class MoveTo:
    destination: Position


@dataclass(frozen=True, slots=True)
class Wait:
    """Stay in place until the next decision tick."""


class Controller(Protocol):
    label: str

    def decide(self, observation: Observation) -> MoveTo | Wait: ...


@dataclass(slots=True)
class PatrolController:
    """Keep the original seeded patrol distribution and draw order."""

    rng: Random
    label = "Patrol"

    def decide(self, observation: Observation) -> MoveTo:
        return MoveTo(
            Position(
                observation.home.x + self.rng.randint(-6, 6),
                observation.home.y + self.rng.randint(-5, 5),
            )
        )
