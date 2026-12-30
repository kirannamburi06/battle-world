"""Permanent roster identities, independent of world seed and spawn location."""

from dataclasses import astuple, dataclass


def _validate_scores(*scores: int) -> None:
    for score in scores:
        if type(score) is not int or not 1 <= score <= 10:
            raise ValueError("Scores must be integers from 1 to 10")


@dataclass(frozen=True, slots=True)
class Personality:
    curiosity: int
    caution: int
    empathy: int = 5
    generosity: int = 5
    aggression: int = 5
    loyalty: int = 5
    selfishness: int = 5
    trust: int = 5
    intelligence: int = 5
    creativity: int = 5

    def __post_init__(self):
        _validate_scores(*astuple(self))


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
