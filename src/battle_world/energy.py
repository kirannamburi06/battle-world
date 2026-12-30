"""Energy rules shared by the simulation and the clear-route ETA."""

from dataclasses import dataclass

from .skills import SAVINGS_PER_LEVEL, Skill
from .sleep import Sleep

UNTRAINED = Skill()
FULL = 100
TIRED = 25
IDLE_GAIN = 2
REST_GAIN = 10


@dataclass(frozen=True, slots=True)
class Energy:
    level: float = FULL
    resting: bool = False

    def __post_init__(self):
        if type(self.level) not in (float, int) or not 0 <= self.level <= FULL:
            raise ValueError("Energy must be between 0 and 100")
        if self.level == 0 and not self.resting:
            raise ValueError("Exhausted survivors must rest")

    @property
    def speed(self) -> float:
        if self.resting:
            return 0.0
        return 0.5 if self.level <= TIRED else 1.0

    def rest(self) -> "Energy":
        return Energy(self.level, True) if self.level < FULL else self

    def advance(
        self, distance: float, endurance: int, navigation: Skill = UNTRAINED
    ) -> "Energy":
        if distance == 0:
            gain = REST_GAIN if self.resting else IDLE_GAIN
            level = min(FULL, self.level + gain)
            return Energy(level, self.resting and level < FULL)
        if not 0 < distance <= self.speed:
            raise ValueError("Distance exceeds available movement")
        cost = (
            distance
            * (3 - 0.15 * endurance)
            * (1 - navigation.level * SAVINGS_PER_LEVEL / 100)
        )
        level = max(0, round(self.level - cost, 8))
        return Energy(level, level == 0)

    def sleeping_tick(self) -> "Energy":
        return Energy(min(FULL, self.level + REST_GAIN))

    def travel_ticks(
        self,
        remaining: float,
        endurance: int,
        sleep: Sleep,
        navigation: Skill = UNTRAINED,
    ) -> int:
        """Include current sleep, rest and fatigue, assuming an unobstructed route."""
        state = self
        ticks = 0
        while remaining > 1e-10:
            ticks += 1
            asleep = sleep.asleep
            sleep = sleep.advance()
            if asleep:
                state = state.sleeping_tick()
                continue
            distance = min(remaining, state.speed)
            state = state.advance(distance, endurance, navigation)
            navigation = navigation.earn(distance)
            remaining -= distance
        return ticks
