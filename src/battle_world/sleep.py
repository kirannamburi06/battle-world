"""Sleep pressure in simulated minutes, independent of physical energy."""

from dataclasses import dataclass

MAX_DEBT = 18 * 60
RECOVERY = 2


@dataclass(frozen=True, slots=True)
class Sleep:
    debt: int = 0
    asleep: bool = False

    def __post_init__(self):
        if type(self.debt) is not int or not 0 <= self.debt <= MAX_DEBT:
            raise ValueError("Invalid sleep debt")

    def nap(self) -> "Sleep":
        return Sleep(self.debt, self.debt > 0)

    def wake(self) -> "Sleep":
        return Sleep(self.debt)

    def advance(self, *, interrupted: bool = False) -> "Sleep":
        if self.asleep and not interrupted:
            debt = max(0, self.debt - RECOVERY)
            return Sleep(debt, debt > 0)
        debt = min(MAX_DEBT, self.debt + 1)
        return Sleep(debt)
