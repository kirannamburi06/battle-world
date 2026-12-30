"""Per-tab patrols and commands. Shared terrain is immutable."""

from collections import deque
from collections.abc import Callable
from dataclasses import asdict
from math import hypot
from random import Random

from .agent import Agent
from .controllers import Controller, MoveTo, PatrolController, TakeNap, Wait
from .inventory import Item
from .landscape import BIOMES, CHUNK, DEFAULT_SEED, FEATURES, generate
from .navigation import DIAGONAL, can_step, footprint, route
from .profiles import Personality, PhysicalAttributes, Profile
from .world import WORLD, Position

ROSTER = [
    (
        Profile("BW-001", "Atlas", Personality(5, 6), PhysicalAttributes(9, 4, 8)),
        244,
        256,
        "Surveying the outpost",
    ),
    (
        Profile("BW-002", "Nova", Personality(10, 2), PhysicalAttributes(4, 10, 7)),
        227,
        246,
        "Scouting the ridge",
    ),
    (
        Profile("BW-003", "Echo", Personality(7, 8), PhysicalAttributes(6, 7, 8)),
        270,
        255,
        "Checking the ruins",
    ),
    (
        Profile("BW-004", "Raven", Personality(8, 4), PhysicalAttributes(7, 9, 5)),
        231,
        267,
        "Searching for supplies",
    ),
    (
        Profile("BW-005", "Orion", Personality(3, 9), PhysicalAttributes(8, 4, 9)),
        281,
        269,
        "Patrolling the crossing",
    ),
    (
        Profile("BW-006", "Sage", Personality(6, 5), PhysicalAttributes(7, 7, 7)),
        286,
        259,
        "Mapping the valley",
    ),
]


class Preview:
    def __init__(
        self,
        seed=DEFAULT_SEED,
        controller_factory: Callable[[str, Random], Controller] | None = None,
    ):
        self.controller_factory = controller_factory
        self.land = generate(seed)
        self.tick = 0
        self.minutes = 480
        self.speed = 1
        self.running = True
        self.auto_supply = True
        self.agents: list[Agent] = []
        taken = set()
        for profile, x, y, task in ROSTER:
            # Another survivor's decisions must not consume this one's random draws.
            rng = Random(f"{seed}:{profile.id}")
            # Shift a spawn to nearby dry ground if the river moved with the seed.
            spawn = next(
                p
                for r in range(32)
                for dx in range(-r, r + 1)
                for dy in range(-r, r + 1)
                if max(abs(dx), abs(dy)) == r
                if self.land.walkable(p := Position(x + dx, y + dy)) and p not in taken
            )
            taken.add(spawn)
            controller = (
                controller_factory(profile.name, rng)
                if controller_factory is not None
                else PatrolController(rng)
            )
            self.agents.append(Agent(profile, task, spawn, spawn, controller))
        self.notice = ""

    @property
    def positions(self):
        return [agent.position for agent in self.agents]

    def _plan(
        self,
        agent: Agent,
        action: MoveTo | Wait | TakeNap,
        others: set[Position],
        *,
        manual=False,
    ):
        """The engine validates requests from both controllers and the player."""
        if isinstance(action, TakeNap):
            if not agent.health.incapacitated and not agent.needs.damage:
                agent.sleep = agent.sleep.nap()
            return
        if isinstance(action, Wait):
            return
        if not isinstance(action, MoveTo) or not isinstance(
            action.destination, Position
        ):
            return
        # A redirect finishes the in-flight edge before taking the new route.
        prefix = [agent.path[0]] if agent.progress else []
        origin = prefix[0] if prefix else agent.position
        path = route(self.land, origin, action.destination, others)
        if path is None:
            if manual:
                self.notice = "No walkable route to that location"
            return
        agent.path = deque(prefix + path)
        agent.manual = manual and bool(agent.path)
        if not manual:
            return
        if not agent.path:
            self.notice = "Already there"
            return
        remaining = -agent.progress
        previous = agent.position
        for step in agent.path:
            remaining += hypot(step.x - previous.x, step.y - previous.y)
            previous = step
        ticks = agent.energy.travel_ticks(
            remaining,
            agent.profile.physical.endurance,
            agent.sleep,
            agent.skills.navigation,
        )
        unit = "step" if len(agent.path) == 1 else "steps"
        self.notice = (
            f"{agent.name} · {len(agent.path)} {unit} · {remaining:.2f} units · "
            f"ETA {ticks} tick{'s' if ticks != 1 else ''}"
        )

    def advance(self):
        self.notice = ""
        self.tick += 1
        self.minutes += 1
        occupied = set().union(*(a.reserved() for a in self.agents))
        for agent in self.agents:
            point = agent.position
            # Earlier movements stay reserved for this tick to prevent crossings.
            others = occupied - agent.reserved()
            agent.motion.clear()
            agent.advance_survival(self.tick, self.auto_supply)
            interrupted = agent.health.incapacitated or bool(agent.needs.damage)
            sleeping = agent.sleep.asleep and not interrupted
            agent.sleep = agent.sleep.advance(interrupted=interrupted)
            if sleeping:
                agent.energy = agent.energy.sleeping_tick()
                continue
            # Keep the current edge reserved, including partial diagonal steps.
            endurance = agent.profile.physical.endurance
            if agent.health.incapacitated or agent.energy.resting:
                agent.energy = agent.energy.advance(0, endurance)
                continue
            if not agent.path:
                neighbors = [
                    other
                    for other in self.agents
                    if other is not agent
                    and hypot(other.position.x - point.x, other.position.y - point.y)
                    <= 32
                ]
                unavailable = sum(
                    other.sleep.asleep
                    or other.health.incapacitated
                    or other.energy.resting
                    for other in neighbors
                )
                obs = agent.observe(
                    self.tick,
                    self.minutes,
                    nearby=len(neighbors),
                    unavailable=unavailable,
                )
                action = agent.controller.decide(obs)
                self._plan(agent, action, others)
                if agent.sleep.asleep:
                    continue
            path = agent.path
            budget = agent.energy.speed
            while path and budget > 1e-10:
                if not can_step(self.land, point, path[0], others):
                    goal = path[-1]
                    path.clear()
                    agent.progress = 0
                    path.extend(route(self.land, point, goal, others) or [])
                    if not path:
                        if agent.manual:
                            agent.manual = False
                            self.notice = "Route interrupted by another survivor"
                        break
                end = path[0]
                occupied.update(footprint(point, end))
                dx, dy = end.x - point.x, end.y - point.y
                length = DIAGONAL if dx and dy else 1.0
                distance = min(budget, length - agent.progress)
                budget -= distance
                agent.progress += distance
                fraction = agent.progress / length
                agent.motion.append(
                    dict(x=point.x + fraction * dx, y=point.y + fraction * dy)
                )
                if fraction < 1 - 1e-10:
                    break
                agent.progress = 0.0
                point = agent.position = path.popleft()
            traveled = agent.energy.speed - budget
            agent.finish_movement(traveled)
            if not path and agent.manual:
                agent.manual = False
                self.notice = f"{agent.name} arrived at the marker"

    def command(self, action):
        self.notice = ""
        if action == "toggle":
            self.running = not self.running
        elif action == "step":
            self.running = False
            self.advance()
        elif action in ("1", "2", "4"):
            self.speed = int(action)
        elif action == "reset":
            self.__init__(self.land.seed, self.controller_factory)
        elif action == "clock":
            self.minutes += 360
        elif action == "toggle-supply":
            self.auto_supply = not self.auto_supply
            self.notice = "Automatic supplies " + ("on" if self.auto_supply else "off")
        elif action.startswith(("pack:", "unpack:")):
            command, _, payload = action.partition(":")
            target, _, kind = payload.partition(",")
            agent = next((a for a in self.agents if a.profile.id == target), None)
            if agent is None or kind not in (Item.RATION.value, Item.WATER.value):
                self.notice = "Invalid backpack request"
                return
            item = Item(kind)
            bag = agent.inventory
            if command == "pack" and bag.weight + item.grams > bag.capacity:
                self.notice = f"{agent.name} · Backpack capacity exceeded"
                return
            if command == "unpack" and not bag.count(item):
                self.notice = f"{agent.name} · No {item.value} left"
                return
            agent.inventory = bag.add(item) if command == "pack" else bag.remove(item)
            count = agent.inventory.count(item)
            self.notice = f"{agent.name} · {item.value.title()} × {count}"
        elif action.startswith(
            ("eat:", "drink:", "injure:", "rest:", "sleep:", "wake:")
        ):
            command, _, target = action.partition(":")
            agent = next((a for a in self.agents if a.profile.id == target), None)
            if agent is None:
                self.notice = "Unknown survivor"
                return
            if command == "wake":
                agent.sleep = agent.sleep.wake()
                self.notice = f"{agent.name} · Awake"
                return
            if command == "sleep":
                if agent.health.incapacitated or agent.needs.damage:
                    self.notice = f"{agent.name} needs care before sleeping"
                    return
                agent.sleep = agent.sleep.nap()
                status = "Sleeping" if agent.sleep.asleep else "Fully rested"
                self.notice = f"{agent.name} · {status}"
                return
            if command == "rest":
                if agent.sleep.asleep:
                    self.notice = f"{agent.name} is sleeping"
                    return
                if agent.health.incapacitated:
                    self.notice = f"{agent.name} is incapacitated"
                    return
                agent.energy = agent.energy.rest()
                status = "Resting until full" if agent.energy.resting else "Full energy"
                self.notice = f"{agent.name} · {status}"
                return
            if command in ("eat", "drink"):
                item = Item.RATION if command == "eat" else Item.WATER
                if not agent.inventory.count(item):
                    self.notice = f"{agent.name} · No {item.value} left"
                elif not agent.consume(item):
                    self.notice = f"{agent.name} · Already satisfied"
                else:
                    remaining = agent.inventory.count(item)
                    self.notice = (
                        f"{agent.name} · {item.value.title()} × {remaining} left"
                    )
                return
            before = agent.health.hp
            agent.health = agent.health.damage(25)
            agent.sleep = agent.sleep.wake()
            lost = before - agent.health.hp
            self.notice = (
                f"{agent.name} · Test injury · −{lost} HP · "
                f"{agent.health.hp} HP remaining"
            )
        elif action.startswith("goto:"):
            try:
                target, x, y = action[5:].split(",")
                goal = WORLD.position(int(x), int(y))
                if target.isdecimal():  # Earlier clients sent roster indices.
                    agent = self.agents[int(target)]
                else:
                    agent = next(a for a in self.agents if a.profile.id == target)
            except (ValueError, TypeError, IndexError, StopIteration):
                self.notice = "Invalid destination"
                return
            if agent.health.incapacitated:
                self.notice = f"{agent.name} is incapacitated"
                return
            others = set().union(*(a.reserved() for a in self.agents if a is not agent))
            self._plan(agent, MoveTo(goal), others, manual=True)

    def snapshot(self):
        agents = [a.snapshot() for a in self.agents]
        return dict(
            world=asdict(WORLD),
            seed=self.land.seed,
            minutes=self.minutes,
            tick=self.tick,
            running=self.running,
            auto_supply=self.auto_supply,
            speed=self.speed,
            agents=agents,
            notice=self.notice,
        )

    def metadata(self):
        return dict(
            biomes=BIOMES, features=FEATURES, sites=self.land.sites, chunk=CHUNK
        )
