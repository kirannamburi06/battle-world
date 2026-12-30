"""Permanent roster identities, independent of world seed and spawn location."""

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class Personality:
    curiosity: int
    caution: int

    def __post_init__(self):
        for score in (self.curiosity, self.caution):
            if type(score) is not int or not 1 <= score <= 10:
                raise ValueError("Trait scores must be integers from 1 to 10")


@dataclass(frozen=True, slots=True)
class Profile:
    id: str
    name: str
    personality: Personality
