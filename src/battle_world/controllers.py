"""A controller sees immutable input and proposes one action at a time."""

from dataclasses import dataclass
from math import cos, tau
from random import Random
from typing import Protocol

from .energy import Energy
from .health import Health
from .inventory import Inventory
from .needs import Needs
from .profiles import Profile
from .skills import Skills
from .sleep import MAX_DEBT, Sleep
from .vision import Vision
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
    sleep: Sleep
    inventory: Inventory
    skills: Skills
    vision: Vision

    @property
    def nearby(self) -> int:
        return len(self.vision.contacts)

    @property
    def unavailable(self) -> int:
        return sum(contact.status != "active" for contact in self.vision.contacts)

    @property
    def name(self) -> str:
        return self.profile.name


@dataclass(frozen=True, slots=True)
class MoveTo:
    destination: Position


@dataclass(frozen=True, slots=True)
class Wait:
    """Stay in place until the next decision tick."""


@dataclass(frozen=True, slots=True)
class TakeNap:
    """Request sleep instead of choosing another destination."""


class Controller(Protocol):
    label: str

    def decide(self, observation: Observation) -> MoveTo | Wait | TakeNap: ...


@dataclass(slots=True)
class PatrolController:
    """Choose a target near home or pause for one decision tick."""

    rng: Random
    label = "Patrol"

    def decide(self, observation: Observation) -> MoveTo | Wait | TakeNap:
        if self.prefers_sleep(observation):
            return TakeNap()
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

    @staticmethod
    def prefers_sleep(obs: Observation) -> bool:
        """Compare the benefits of sleep and staying active at this decision."""
        darkness = max(0.0, cos(tau * (obs.minutes % 1440) / 1440))
        fatigue = 1 - obs.energy.level / 100
        injury = 1 - obs.health.hp / 100
        urgency = max(obs.needs.hunger, obs.needs.thirst) / 100
        coverage_gap = obs.unavailable / obs.nearby if obs.nearby else 0.0
        # Initial tuning for the scripted baseline. No shift or bedtime per agent.
        sleep_value = (
            obs.sleep.debt / MAX_DEBT + 0.38 * fatigue + 0.18 * darkness + 0.15 * injury
        )
        patrol_value = 0.84 + 0.42 * coverage_gap + 0.35 * urgency**4
        return sleep_value > patrol_value
