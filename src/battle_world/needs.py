"""Survival needs measured as percentages. Higher values mean greater need."""

from dataclasses import dataclass, replace

HUNGER_INTERVAL = 4
THIRST_INTERVAL = 2
SUPPLY_AT = 80
PORTION = 50


@dataclass(frozen=True, slots=True)
class Needs:
    hunger: int = 0
    thirst: int = 0

    def __post_init__(self):
        for value in (self.hunger, self.thirst):
            if type(value) is not int or not 0 <= value <= 100:
                raise ValueError("Needs must be integers from 0 to 100")

    def advance(self, tick: int) -> "Needs":
        return Needs(
            min(100, self.hunger + (tick % HUNGER_INTERVAL == 0)),
            min(100, self.thirst + (tick % THIRST_INTERVAL == 0)),
        )

    def eat(self) -> "Needs":
        return replace(self, hunger=max(0, self.hunger - PORTION))

    def drink(self) -> "Needs":
        return replace(self, thirst=max(0, self.thirst - PORTION))

    def resupply(self) -> "Needs":
        """Temporary preview aid until survivors can gather resources."""
        needs = self.eat() if self.hunger >= SUPPLY_AT else self
        return needs.drink() if needs.thirst >= SUPPLY_AT else needs

    @property
    def damage(self) -> int:
        return (1 if self.hunger == 100 else 0) + (2 if self.thirst == 100 else 0)
