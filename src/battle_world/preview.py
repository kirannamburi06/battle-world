"""Per-tab patrols and commands. Shared terrain is immutable."""

from collections import deque
from collections.abc import Callable
from dataclasses import asdict, replace
from math import hypot
from random import Random

from .agent import Agent
from .controllers import (
    POLICIES,
    Action,
    Assist,
    Consume,
    Controller,
    DrinkAtBank,
    Gather,
    MoveTo,
    PatrolController,
    Rest,
    TakeNap,
    Wait,
    Wake,
    banks,
    freshwater,
)
from .health import Health
from .inventory import Item
from .landscape import BIOMES, CHUNK, DEFAULT_SEED, FEATURES, generate
from .llm import LanguageController
from .memory import Journal, Note
from .navigation import DIAGONAL, DIRECTIONS, can_step, footprint, route
from .needs import Needs
from .profiles import Personality, PhysicalAttributes, Profile
from .sandbox_ai import SandboxAI
from .vision import perceive
from .world import WORLD, Position

ROSTER = [
    (
        Profile(
            "BW-001",
            "Atlas",
            Personality(
                curiosity=5,
                caution=6,
                empathy=7,
                generosity=6,
                aggression=4,
                loyalty=9,
                selfishness=4,
                trust=6,
                intelligence=7,
                creativity=5,
            ),
            PhysicalAttributes(9, 4, 8),
        ),
        244,
        256,
        "Surveying the outpost",
    ),
    (
        Profile(
            "BW-002",
            "Nova",
            Personality(
                curiosity=10,
                caution=2,
                empathy=9,
                generosity=9,
                aggression=2,
                loyalty=8,
                selfishness=2,
                trust=8,
                intelligence=8,
                creativity=9,
            ),
            PhysicalAttributes(4, 10, 7),
        ),
        227,
        246,
        "Scouting the ridge",
    ),
    (
        Profile(
            "BW-003",
            "Echo",
            Personality(
                curiosity=7,
                caution=8,
                empathy=5,
                generosity=4,
                aggression=3,
                loyalty=6,
                selfishness=6,
                trust=3,
                intelligence=9,
                creativity=7,
            ),
            PhysicalAttributes(6, 7, 8),
        ),
        270,
        255,
        "Checking the ruins",
    ),
    (
        Profile(
            "BW-004",
            "Raven",
            Personality(
                curiosity=8,
                caution=4,
                empathy=3,
                generosity=2,
                aggression=9,
                loyalty=4,
                selfishness=9,
                trust=2,
                intelligence=6,
                creativity=8,
            ),
            PhysicalAttributes(7, 9, 5),
        ),
        231,
        267,
        "Searching for supplies",
    ),
    (
        Profile(
            "BW-005",
            "Orion",
            Personality(
                curiosity=3,
                caution=9,
                empathy=6,
                generosity=5,
                aggression=7,
                loyalty=9,
                selfishness=5,
                trust=4,
                intelligence=7,
                creativity=3,
            ),
            PhysicalAttributes(8, 4, 9),
        ),
        281,
        269,
        "Patrolling the crossing",
    ),
    (
        Profile(
            "BW-006",
            "Sage",
            Personality(
                curiosity=6,
                caution=5,
                empathy=10,
                generosity=8,
                aggression=1,
                loyalty=7,
                selfishness=3,
                trust=9,
                intelligence=10,
                creativity=6,
            ),
            PhysicalAttributes(7, 7, 7),
        ),
        286,
        259,
        "Mapping the valley",
    ),
]


class Preview:
    permanent_death = False
    continuous = True

    def __init__(
        self,
        seed=DEFAULT_SEED,
        controller_factory: Callable[[str, Random], Controller] | None = None,
        *,
        relaxed=False,
    ):
        self.relaxed = relaxed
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
        self.ai = SandboxAI() if self.continuous else None
        if self.continuous:
            self._seed_food()
            for agent in self.agents:
                agent.journal = Journal()

    def _seed_food(self):
        self.food = set()
        rng = Random(f"food:{self.land.seed}")
        for a in self.agents:
            for _ in range(2):
                for _ in range(100):
                    p = Position(
                        a.position.x + rng.randint(-9, 9),
                        a.position.y + rng.randint(-9, 9),
                    )
                    if (
                        self.land.walkable(p)
                        and p not in self.positions
                        and p not in self.food
                    ):
                        self.food.add(p)
                        break

    def close(self):
        if self.ai:
            self.ai.close()

    @property
    def positions(self):
        return [agent.position for agent in self.agents]

    def rescue_trial(self):
        """A paused teaching example in a fresh tab on the default map."""
        target, helper = self.agents[:2]
        self.running = False
        self.auto_supply = False
        target.needs = Needs(thirst=100)
        target.health = Health(10, 3)
        for dx, dy in DIRECTIONS:
            point = Position(target.position.x + dx, target.position.y + dy)
            if can_step(
                self.land,
                target.position,
                point,
                set(self.positions) - {target.position},
            ):
                helper.position = helper.home = point
                break
        self.command(f"policy:{helper.profile.id},Rules")
        self.notice = "Rescue trial · Step once to let Nova decide"

    def _assist(self, agent: Agent, action: Assist) -> str:
        if not isinstance(action.item, Item):
            return "Unknown supply"
        contact = next(
            (c for c in self.vision(agent).contacts if c.id == action.target), None
        )
        if not contact or contact.status != "incapacitated":
            return "No visible incapacitated survivor"
        if agent.progress or not can_step(self.land, agent.position, contact.position):
            return "Move beside the survivor first"
        item = action.item
        if item not in contact.requests:
            return "No matching urgent need"
        if not agent.inventory.count(item):
            return f"No {item.value} left"
        target = next(a for a in self.agents if a.profile.id == contact.id)
        agent.inventory = agent.inventory.remove(item)
        target.needs = (
            target.needs.drink() if item is Item.WATER else target.needs.eat()
        )
        agent.signal("give-" + item.value)
        target.signal("receive-" + item.value)
        if target.journal:
            target.journal.thank(agent.name, self.tick)
        target.decision = f"Received {item.value} from {agent.name}"
        return f"Gave {item.value} to {target.name}"

    def execute(self, agent: Agent, action: Action, *, manual=False, others=None):
        """Recheck live state. Controller proposals carry no mutable agent objects."""
        if manual and self.ai:
            self.ai.cancel(agent)
        result = self._apply(agent, action, manual, others)
        agent.decision = result
        if manual or result.startswith("Gave "):
            self.notice = f"{agent.name} · {result}"

    def _apply(
        self, agent: Agent, action: Action, manual: bool, others: set[Position] | None
    ) -> str:
        if agent.dead:
            return "Dead"
        if isinstance(action, Gather):
            if (
                agent.dead
                or agent.health.incapacitated
                or agent.energy.resting
                or agent.sleep.asleep
                or agent.progress
                or action.position != agent.position
                or action.position not in self.vision(agent).food
            ):
                return "No food within reach"
            if agent.inventory.weight + Item.RATION.grams > agent.inventory.capacity:
                return "Backpack full"
            agent.inventory = agent.inventory.add(Item.RATION)
            self.food.remove(action.position)
            if agent.journal:
                agent.journal.write(Note("Depleted", action.position, self.tick))
            return "Gathered a ration"
        if isinstance(action, Wake):
            agent.sleep = agent.sleep.wake()
            return "Awake"
        # Manual supplies are a spectator intervention even for a fallen survivor.
        if isinstance(action, Consume) and (
            manual or not (agent.health.incapacitated or agent.sleep.asleep)
        ):
            item = action.item
            if not isinstance(item, Item):
                return "Unknown supply"
            if not agent.inventory.count(item):
                return f"No {item.value} left"
            if not agent.consume(item):
                return "Already satisfied"
            return f"{item.value.title()} × {agent.inventory.count(item)} left"
        if isinstance(action, TakeNap):
            if agent.health.incapacitated or agent.needs.damage:
                return "needs care before sleeping"
            agent.sleep = agent.sleep.nap()
            return "Sleeping" if agent.sleep.asleep else "Fully rested"
        if agent.health.incapacitated:
            return "is incapacitated"
        if agent.sleep.asleep and not (manual and isinstance(action, MoveTo)):
            return "is sleeping"
        if isinstance(action, Rest):
            agent.energy = agent.energy.rest()
            return "Resting until full" if agent.energy.resting else "Full energy"
        if isinstance(action, DrinkAtBank):
            source = action.source
            if (
                not isinstance(source, Position)
                or agent.energy.resting
                or agent.progress
                or abs(source.x - agent.position.x) + abs(source.y - agent.position.y)
                != 1
            ):
                return "Move to the bank first"
            view = self.vision(agent)
            here = view.tile_at(agent.position)
            if not here or here.feature == "Bridge" or not freshwater(view, source):
                return "No visible freshwater"
            if not agent.needs.thirst:
                return "Already satisfied"
            agent.needs = agent.needs.drink()
            agent.signal("drink")
            return "Drank from the bank"
        if isinstance(action, Assist):
            if agent.energy.resting:
                return "Resting"
            return self._assist(agent, action)
        if isinstance(action, Wait):
            return "Waiting"
        if not isinstance(action, MoveTo) or not isinstance(
            action.destination, Position
        ):
            return "Invalid action"
        if others is None:
            others = set().union(*(a.reserved() for a in self.agents if a is not agent))
        return self._route(agent, action, others, manual=manual)

    def _route(
        self,
        agent: Agent,
        action: MoveTo,
        others: set[Position],
        *,
        manual=False,
    ):
        # A redirect finishes the in-flight edge before taking the new route.
        prefix = [agent.path[0]] if agent.progress else []
        origin = prefix[0] if prefix else agent.position
        path = route(self.land, origin, action.destination, others)
        if path is None:
            return "No walkable route to that location"
        agent.path = deque(prefix + path)
        agent.manual = manual and bool(agent.path)
        if not agent.path:
            return "Already there"
        if not manual:
            return f"Walk to {action.destination.x}, {action.destination.y}"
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
        return (
            f"{len(agent.path)} {unit} · {remaining:.2f} units · "
            f"ETA {ticks} tick{'s' if ticks != 1 else ''}"
        )

    def advance(self):
        self.notice = ""
        self.tick += 1
        self.minutes += 1
        occupied = set().union(*(a.reserved() for a in self.agents))
        for agent in self.agents:
            if agent.dead:
                continue
            point = agent.position
            # Earlier movements stay reserved for this tick to prevent crossings.
            others = occupied - agent.reserved()
            agent.motion.clear()
            agent.advance_survival(self.tick, self.auto_supply, relaxed=self.relaxed)
            if agent.journal:
                view = self.vision(agent)
                agent.journal.observe(view, self.tick)
                for peer in self.agents:
                    if peer is not agent and not peer.dead:
                        agent.journal.hear(peer, view, self.tick)
            if self.permanent_death and not agent.health.hp:
                if self.ai:
                    self.ai.cancel(agent)
                agent.dead = True
                agent.decision = "Died"
                agent.path.clear()
                agent.progress = 0
                continue
            interrupted = agent.health.incapacitated or bool(agent.needs.damage)
            sleeping = agent.sleep.asleep and not interrupted
            agent.sleep = agent.sleep.advance(interrupted=interrupted)
            if self.ai and (
                sleeping or agent.health.incapacitated or agent.energy.resting
            ):
                self.ai.cancel(agent)
            if sleeping:
                agent.energy = agent.energy.sleeping_tick()
                continue
            # Keep the current edge reserved, including partial diagonal steps.
            endurance = agent.profile.physical.endurance
            if agent.health.incapacitated or agent.energy.resting:
                agent.energy = agent.energy.advance(0, endurance)
                continue
            live = (
                self.ai
                and isinstance(agent.controller, LanguageController)
                and not agent.manual
            )
            if not agent.path or live:
                obs = agent.observe(self.tick, self.minutes, vision=self.vision(agent))
                if live:
                    self.ai.step(
                        agent,
                        obs,
                        lambda action, a=agent, occupied_by_others=others: self.execute(
                            a, action, others=occupied_by_others
                        ),
                    )
                else:
                    action = agent.controller.decide(obs)
                    self.execute(agent, action, others=others)
                if agent.sleep.asleep or agent.energy.resting:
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
            self.close()
            self.__init__(self.land.seed, self.controller_factory, relaxed=self.relaxed)
        elif action == "toggle-pace":
            self.relaxed = not self.relaxed
        elif action == "toggle-death":
            self.permanent_death = not self.permanent_death
            self.notice = "Permanent death " + ("on" if self.permanent_death else "off")
        elif action == "clock":
            self.minutes += 360
        elif action == "toggle-supply":
            self.auto_supply = not self.auto_supply
            self.notice = "Automatic supplies " + ("on" if self.auto_supply else "off")
        elif action.startswith(("policy:", "assist:")):
            command, _, payload = action.partition(":")
            target, _, value = payload.partition(",")
            agent = next((a for a in self.agents if a.profile.id == target), None)
            if agent is None:
                self.notice = "Unknown survivor"
                return
            if command == "policy":
                if agent.dead:
                    self.notice = "Dead"
                    return
                if value not in POLICIES and value != "LLM":
                    self.notice = "Unknown controller"
                    return
                if value != agent.controller.label:
                    rng = Random(f"{self.land.seed}:{target}:{value}:{self.tick}")
                    self.ai.cancel(agent)
                    if not agent.manual:
                        while len(agent.path) > int(bool(agent.progress)):
                            agent.path.pop()
                    agent.controller = (
                        LanguageController(rng, self.ai.run)
                        if value == "LLM"
                        else POLICIES[value](rng)
                    )
                    agent.decision = f"{value} selected"
                self.notice = f"{agent.name} · {value} on next decision"
            else:
                recipient, _, kind = value.partition(",")
                if kind not in ("ration", "water"):
                    self.notice = "Invalid aid request"
                    return
                self.execute(agent, Assist(recipient, Item(kind)), manual=True)
        elif action.startswith(("pack:", "unpack:")):
            command, _, payload = action.partition(":")
            target, _, kind = payload.partition(",")
            agent = next((a for a in self.agents if a.profile.id == target), None)
            if (
                agent is None
                or agent.dead
                or kind not in (Item.RATION.value, Item.WATER.value)
            ):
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
            (
                "gather:",
                "bank:",
                "eat:",
                "drink:",
                "injure:",
                "rest:",
                "sleep:",
                "wake:",
            )
        ):
            command, _, target = action.partition(":")
            agent = next((a for a in self.agents if a.profile.id == target), None)
            if agent is None:
                self.notice = "Unknown survivor"
                return
            if agent.dead:
                self.notice = "Dead"
                return
            if command == "bank":
                obs = agent.observe(self.tick, self.minutes, vision=self.vision(agent))
                source = next((s for p, s in banks(obs) if p == agent.position), None)
                if not source:
                    self.notice = "Move to a freshwater bank first"
                    return
                self.execute(agent, DrinkAtBank(source), manual=True)
                return
            if command != "injure":
                proposals = {
                    "gather": Gather(agent.position),
                    "wake": Wake(),
                    "sleep": TakeNap(),
                    "rest": Rest(),
                    "eat": Consume(Item.RATION),
                    "drink": Consume(Item.WATER),
                }
                self.execute(agent, proposals[command], manual=True)
                return
            self.ai.cancel(agent)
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
            self.execute(agent, MoveTo(goal), manual=True)

    def vision(self, agent):
        view = perceive(self.land, agent, self.agents, self.minutes)
        food = tuple(
            p
            for p in sorted(self.food, key=lambda p: (p.x, p.y))
            if view.tile_at(p) is not None
        )
        return replace(view, food=food)

    def snapshot(self):
        agents = [
            a.snapshot()
            | (self.ai.status(a) if self.ai else {})
            | {"vision": self.vision(a).snapshot()}
            for a in self.agents
        ]
        return dict(
            food=[asdict(p) for p in sorted(self.food, key=lambda p: (p.x, p.y))],
            permanent_death=self.permanent_death,
            relaxed=self.relaxed,
            inference=self.ai.snapshot()
            if self.ai
            and (
                self.ai.history or any(a.controller.label == "LLM" for a in self.agents)
            )
            else None,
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
