"""Finite backpack contents. Use integer grams for exact capacity checks."""

from dataclasses import dataclass, replace
from enum import StrEnum


class Item(StrEnum):
    RATION = "ration"
    WATER = "water"

    @property
    def grams(self) -> int:
        return 250 if self is Item.RATION else 500


@dataclass(frozen=True, slots=True)
class Inventory:
    capacity: int
    ration: int = 0
    water: int = 0

    def __post_init__(self):
        for value in (self.capacity, self.ration, self.water):
            if type(value) is not int or value < 0:
                raise ValueError("Capacity and counts must be nonnegative integers")
        if self.weight > self.capacity:
            raise ValueError("Backpack capacity exceeded")

    @classmethod
    def starter(cls, strength: int, extra_capacity: int = 0) -> "Inventory":
        return cls(capacity=(8 + strength) * 1000 + extra_capacity, ration=7, water=14)

    @property
    def weight(self) -> int:
        return self.ration * Item.RATION.grams + self.water * Item.WATER.grams

    def count(self, item: Item) -> int:
        return getattr(self, item.value)

    def add(self, item: Item) -> "Inventory":
        return replace(self, **{item.value: self.count(item) + 1})

    def remove(self, item: Item) -> "Inventory":
        return replace(self, **{item.value: self.count(item) - 1})

    def snapshot(self) -> dict:
        return dict(
            weight=self.weight,
            capacity=self.capacity,
            items={
                item.value: dict(count=self.count(item), grams=item.grams)
                for item in Item
            },
        )
