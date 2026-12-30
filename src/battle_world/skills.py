"""Practice through movement. Both skills start at level zero."""

from bisect import bisect_right
from dataclasses import dataclass
from math import isfinite

THRESHOLDS = (0, 25, 75, 150, 250, 375)
SAVINGS_PER_LEVEL = 3
GRAMS_PER_LEVEL = 500


@dataclass(frozen=True, slots=True)
class Skill:
    xp: float = 0

    def __post_init__(self):
        if type(self.xp) not in (int, float) or not 0 <= self.xp <= THRESHOLDS[-1]:
            raise ValueError("Invalid skill experience")

    @property
    def level(self) -> int:
        return bisect_right(THRESHOLDS, self.xp) - 1

    def earn(self, amount: float) -> "Skill":
        if not isfinite(amount) or amount < 0:
            raise ValueError("Experience must be finite and nonnegative")
        return Skill(min(THRESHOLDS[-1], round(self.xp + amount, 8)))

    def snapshot(self) -> dict:
        level = self.level
        next_xp = THRESHOLDS[level + 1] if level + 1 < len(THRESHOLDS) else None
        return dict(xp=self.xp, level=level, start=THRESHOLDS[level], next=next_xp)


@dataclass(frozen=True, slots=True)
class Skills:
    navigation: Skill = Skill()
    hauling: Skill = Skill()

    @property
    def extra_capacity(self) -> int:
        return self.hauling.level * GRAMS_PER_LEVEL

    def practice(self, distance: float, grams: int) -> "Skills":
        return Skills(
            self.navigation.earn(distance), self.hauling.earn(distance * grams / 10000)
        )

    def snapshot(self) -> dict:
        return dict(
            navigation=self.navigation.snapshot(),
            hauling=self.hauling.snapshot(),
            savings=self.navigation.level * SAVINGS_PER_LEVEL,
            extra_capacity=self.extra_capacity,
        )
