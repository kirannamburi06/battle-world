"""Permanent roster identities, independent of world seed and spawn location."""

from dataclasses import dataclass


def _validate_scores(*scores: int) -> None:
    for score in scores:
        if type(score) is not int or not 1 <= score <= 10:
            raise ValueError("Scores must be integers from 1 to 10")


@dataclass(frozen=True, slots=True)
class Personality:
    curiosity: int
    caution: int

    def __post_init__(self):
        _validate_scores(self.curiosity, self.caution)


@dataclass(frozen=True, slots=True)
class PhysicalAttributes:
    """Base capabilities, independent of temporary conditions like fatigue."""

    strength: int
    agility: int
    endurance: int

    def __post_init__(self):
        _validate_scores(self.strength, self.agility, self.endurance)


@dataclass(frozen=True, slots=True)
class Profile:
    id: str
    name: str
    personality: Personality
    physical: PhysicalAttributes
