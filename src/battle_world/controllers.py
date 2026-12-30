"""A controller sees immutable input and proposes one action at a time."""

from dataclasses import dataclass
from random import Random
from typing import Protocol

from .energy import Energy
from .health import Health
from .needs import Needs
from .profiles import Profile
from .world import Position


@dataclass(frozen=True, slots=True)
class Observation:
    profile: Profile
    position: Position
    home: Position
    tick: int
    minutes: int
    health: Health
    needs: Needs
    energy: Energy

    @property
    def name(self) -> str:
        return self.profile.name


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
    """Choose a target near home or pause for one decision tick."""

    rng: Random
    label = "Patrol"

    def decide(self, observation: Observation) -> MoveTo | Wait:
        traits = observation.profile.personality
        if self.rng.randrange(20) < traits.caution:
            return Wait()
        reach = 2 + traits.curiosity
        return MoveTo(
            Position(
                observation.home.x + self.rng.randint(-reach, reach),
                observation.home.y + self.rng.randint(-reach, reach),
            )
        )
