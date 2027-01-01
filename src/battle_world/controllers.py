"""A controller sees immutable input and proposes one action at a time."""

from dataclasses import dataclass
from math import cos, tau
from random import Random
from typing import Protocol

from .energy import Energy
from .health import Health
from .inventory import Inventory, Item
from .memory import Knowledge
from .navigation import DIRECTIONS
from .needs import SUPPLY_AT, Needs
from .profiles import Profile
from .skills import Skills
from .sleep import MAX_DEBT, Sleep
from .vision import Contact, Vision
from .world import Position


@dataclass(frozen=True, slots=True)
class Observation:
    profile: Profile
    position: Position
    home: Position
    tick: int
    minutes: int
    health: Health
    needs: Needs
    energy: Energy
    sleep: Sleep
    inventory: Inventory
    skills: Skills
    vision: Vision
    knowledge: Knowledge | None = None

    @property
    def nearby(self) -> int:
        return len(self.vision.contacts)

    @property
    def unavailable(self) -> int:
        return sum(contact.status != "active" for contact in self.vision.contacts)

    @property
    def name(self) -> str:
        return self.profile.name


@dataclass(frozen=True, slots=True)
class MoveTo:
    destination: Position


@dataclass(frozen=True, slots=True)
class Wait:
    """Stay in place until the next decision tick."""


@dataclass(frozen=True, slots=True)
class TakeNap:
    """Request sleep instead of choosing another destination."""


@dataclass(frozen=True, slots=True)
class Rest:
    pass


@dataclass(frozen=True, slots=True)
class Wake:
    pass


@dataclass(frozen=True, slots=True)
class Consume:
    item: Item


@dataclass(frozen=True, slots=True)
class Assist:
    target: str
    item: Item


@dataclass(frozen=True, slots=True)
class Gather:
    position: Position


@dataclass(frozen=True, slots=True)
class DrinkAtBank:
    source: Position


def freshwater(view: Vision, p: Position) -> bool:
    tile = view.tile_at(p)
    return bool(tile and tile.biome in ("River", "Lake") and tile.feature != "Bridge")


def banks(o: Observation):
    """Walkable, visible banks in order of distance. Do not consult the map."""
    taken = {c.position for c in o.vision.contacts}
    for r in range(o.vision.radius + 1):
        for dx in range(-r, r + 1):
            for dy in range(-r, r + 1) if abs(dx) == r else (-r, r):
                p = Position(o.position.x + dx, o.position.y + dy)
                tile = o.vision.tile_at(p)
                if not tile or tile.blocked or p in taken or tile.feature == "Bridge":
                    continue
                for u, v in DIRECTIONS[:4]:
                    water = Position(p.x + u, p.y + v)
                    if freshwater(o.vision, water):
                        yield p, water
                        break


type Action = (
    Gather | DrinkAtBank | MoveTo | Wait | TakeNap | Rest | Wake | Consume | Assist
)


class Controller(Protocol):
    label: str

    def decide(self, observation: Observation) -> Action: ...


@dataclass(slots=True)
class PatrolController:
    """Choose a target near home or pause for one decision tick."""

    rng: Random
    label = "Patrol"

    def decide(self, observation: Observation) -> MoveTo | Wait | TakeNap:
        if self.prefers_sleep(observation):
            return TakeNap()
        traits = observation.profile.personality
        if self.rng.randrange(20) < traits.caution:
            return Wait()
        reach = 2 + traits.curiosity
        return MoveTo(
            Position(
                observation.home.x + self.rng.randint(-reach, reach),
                observation.home.y + self.rng.randint(-reach, reach),
            )
        )

    @staticmethod
    def prefers_sleep(obs: Observation) -> bool:
        """Compare the benefits of sleep and staying active at this decision."""
        darkness = max(0.0, cos(tau * (obs.minutes % 1440) / 1440))
        fatigue = 1 - obs.energy.level / 100
        injury = 1 - obs.health.hp / 100
        urgency = max(obs.needs.hunger, obs.needs.thirst) / 100
        coverage_gap = obs.unavailable / obs.nearby if obs.nearby else 0.0
        # Initial tuning for the scripted baseline. No shift or bedtime per agent.
        sleep_value = (
            obs.sleep.debt / MAX_DEBT + 0.38 * fatigue + 0.18 * darkness + 0.15 * injury
        )
        patrol_value = 0.84 + 0.42 * coverage_gap + 0.35 * urgency**4
        return sleep_value > patrol_value


def distance(a: Position, b: Position) -> int:
    return max(abs(a.x - b.x), abs(a.y - b.y))


def remembered(o, kind):
    if not o.knowledge:
        return None
    return min(
        (n for n in o.knowledge.recall(kind) if not o.vision.tile_at(n.point)),
        key=lambda n: distance(n.point, o.position),
        default=None,
    )


def open_neighbors(obs: Observation, center: Position):
    occupied = {c.position for c in obs.vision.contacts}
    for dx, dy in DIRECTIONS:
        p = Position(center.x + dx, center.y + dy)
        tile = obs.vision.tile_at(p)
        if tile and not tile.blocked and p not in occupied and p != obs.position:
            yield p


@dataclass(slots=True)
class RandomController:
    """Sample local choices without ranking their survival value."""

    rng: Random
    label = "Random"

    def decide(self, observation: Observation) -> Action:
        o = observation
        options: list[Action] = [Wait()]
        options.extend(MoveTo(p) for p in open_neighbors(o, o.position))
        if o.energy.level < 100:
            options.append(Rest())
        if o.sleep.debt and not o.needs.damage:
            options.append(TakeNap())
        for item, need in [(Item.WATER, o.needs.thirst), (Item.RATION, o.needs.hunger)]:
            if need and o.inventory.count(item):
                options.append(Consume(item))
        if o.needs.thirst and not o.inventory.water:
            for dx, dy in DIRECTIONS[:4]:
                source = Position(o.position.x + dx, o.position.y + dy)
                if freshwater(o.vision, source):
                    options.append(DrinkAtBank(source))
        if o.position in o.vision.food:
            options.append(Gather(o.position))
        for contact in o.vision.contacts:
            if distance(o.position, contact.position) == 1:
                options.extend(
                    Assist(contact.id, i)
                    for i in contact.requests
                    if o.inventory.count(i)
                )
        return self.rng.choice(options)


@dataclass(slots=True)
class RuleController(PatrolController):
    """Prioritize survival, then weigh the cost of helping a visible peer."""

    label = "Rules"

    @staticmethod
    def willing(o: Observation, c: Contact, item: Item) -> bool:
        t = o.profile.personality
        support = 2 * t.empathy + t.generosity + t.loyalty + t.trust
        if o.knowledge:
            support += dict(o.knowledge.trust).get(c.name, 0)
        risk = t.selfishness * 2 + t.aggression + t.caution
        scarcity = 10 if o.inventory.count(item) == 1 else 0
        need = o.needs.thirst if item is Item.WATER else o.needs.hunger
        travel = distance(o.position, c.position) // 4
        return support >= risk + scarcity + need // 10 + travel

    def decide(self, observation: Observation) -> Action:
        o = observation
        t = o.profile.personality
        # Higher intelligence anticipates shortages sooner.
        threshold = SUPPLY_AT - 2 * t.intelligence
        for item, need in [(Item.WATER, o.needs.thirst), (Item.RATION, o.needs.hunger)]:
            if need >= threshold and o.inventory.count(item):
                return Consume(item)
        for c in sorted(
            o.vision.contacts, key=lambda c: distance(o.position, c.position)
        ):
            for item in c.requests:
                if not o.inventory.count(item) or not self.willing(o, c, item):
                    continue
                if distance(o.position, c.position) == 1:
                    return Assist(c.id, item)
                choices = sorted(
                    open_neighbors(o, c.position), key=lambda p: distance(o.position, p)
                )
                if choices:
                    # More creative survivors consider alternate approaches.
                    return MoveTo(self.rng.choice(choices[: 1 + t.creativity // 3]))
        if o.needs.thirst >= threshold and not o.inventory.water:
            for bank, source in banks(o):
                if bank == o.position:
                    return DrinkAtBank(source)
                return MoveTo(bank)
            if known := remembered(o, "Bank"):
                return MoveTo(known.point)
        if o.needs.hunger >= threshold and not o.inventory.ration:
            taken = {c.position for c in o.vision.contacts}
            available = [p for p in o.vision.food if p not in taken]
            if available:
                spot = min(available, key=lambda p: distance(o.position, p))
                return Gather(spot) if spot == o.position else MoveTo(spot)
            if known := remembered(o, "Food"):
                return MoveTo(known.point)
        if o.energy.level <= 25:
            return Rest()
        return PatrolController.decide(self, o)


POLICIES = {
    cls.label: cls for cls in (PatrolController, RandomController, RuleController)
}
