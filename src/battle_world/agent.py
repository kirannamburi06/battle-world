"""State owned by the simulation, never handed to a decision controller."""

from collections import deque
from dataclasses import asdict, dataclass, field

from .controllers import Controller, Observation
from .energy import Energy
from .health import MAX_HP, Health
from .inventory import Inventory, Item
from .navigation import footprint
from .needs import SUPPLY_AT, Needs
from .profiles import Profile
from .sleep import MAX_DEBT, Sleep
from .world import Position


@dataclass(slots=True)
class Agent:
    profile: Profile
    task: str
    home: Position
    position: Position
    controller: Controller
    path: deque[Position] = field(default_factory=deque)
    progress: float = 0.0
    motion: list[dict[str, float]] = field(default_factory=list)
    manual: bool = False
    health: Health = field(default_factory=Health)
    needs: Needs = field(default_factory=Needs)
    energy: Energy = field(default_factory=Energy)
    sleep: Sleep = field(default_factory=Sleep)

    inventory: Inventory = field(init=False)

    def __post_init__(self):
        self.inventory = Inventory.starter(self.profile.physical.strength)

    def consume(self, item: Item) -> bool:
        """Both manual and automatic aid spend a portion only if it helps."""
        if not self.inventory.count(item):
            return False
        updated = self.needs.eat() if item is Item.RATION else self.needs.drink()
        if updated == self.needs:
            return False
        self.inventory = self.inventory.remove(item)
        self.needs = updated
        return True

    def advance_survival(self, tick: int, auto_supply: bool):
        self.needs = self.needs.advance(tick)
        if auto_supply:
            if self.needs.hunger >= SUPPLY_AT:
                self.consume(Item.RATION)
            if self.needs.thirst >= SUPPLY_AT:
                self.consume(Item.WATER)
        damage = self.needs.damage
        self.health = self.health.damage(damage) if damage else self.health.advance()

    @property
    def name(self) -> str:
        return self.profile.name

    def observe(
        self, tick: int, minutes: int, *, nearby: int = 0, unavailable: int = 0
    ) -> Observation:
        return Observation(
            self.profile,
            self.position,
            self.home,
            tick,
            minutes,
            self.health,
            self.needs,
            self.energy,
            self.sleep,
            self.inventory,
            nearby,
            unavailable,
        )

    def reserved(self) -> set[Position]:
        """Reserve the entire edge while moving between tile centers."""
        if self.progress:
            return footprint(self.position, self.path[0])
        return {self.position}

    def snapshot(self) -> dict:
        task = self.task
        if self.health.incapacitated:
            task = "Incapacitated"
        elif self.sleep.asleep:
            task = "Sleeping"
        elif self.energy.resting:
            task = "Resting"
        elif self.manual:
            remaining = len(self.path)
            task = f"En route · {remaining} step{'s' if remaining != 1 else ''}"
        return dict(
            **asdict(self.profile),
            inventory=self.inventory.snapshot(),
            sleep=dict(**asdict(self.sleep), maximum=MAX_DEBT),
            energy=dict(**asdict(self.energy), speed=self.energy.speed),
            needs=dict(**asdict(self.needs), damage=self.needs.damage),
            health=dict(
                **asdict(self.health),
                maximum=MAX_HP,
                incapacitated=self.health.incapacitated,
            ),
            x=self.position.x,
            y=self.position.y,
            task=task,
            motion=[p.copy() for p in self.motion],
            controller="Manual" if self.manual else self.controller.label,
            destination=asdict(self.path[-1]) if self.path else None,
        )
