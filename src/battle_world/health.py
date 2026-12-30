"""Immutable health state. Recovery advances only on simulation ticks."""

from dataclasses import dataclass

MAX_HP = 100
ACTIVE_HP = 25
RECOVERY_DELAY = 3
HEAL_PER_TICK = 5


@dataclass(frozen=True, slots=True)
class Health:
    hp: int = MAX_HP
    cooldown: int = 0

    def __post_init__(self):
        if type(self.hp) is not int or not 0 <= self.hp <= MAX_HP:
            raise ValueError("Invalid health points")
        if type(self.cooldown) is not int or not 0 <= self.cooldown <= RECOVERY_DELAY:
            raise ValueError("Invalid recovery delay")

    @property
    def incapacitated(self) -> bool:
        return self.hp < ACTIVE_HP

    def damage(self, amount: int) -> "Health":
        if type(amount) is not int or amount < 0:
            raise ValueError("Damage must be a non-negative integer")
        if not amount or not self.hp:
            return self
        return Health(max(0, self.hp - amount), RECOVERY_DELAY)

    def advance(self) -> "Health":
        if self.cooldown:
            return Health(self.hp, self.cooldown - 1)
        if self.hp == MAX_HP:
            return self
        return Health(min(MAX_HP, self.hp + HEAL_PER_TICK))
