"""Per-tab patrols and commands. Shared terrain is immutable."""

from collections import deque
from collections.abc import Callable
from dataclasses import asdict
from math import ceil, hypot
from random import Random

from .agent import Agent
from .controllers import Controller, MoveTo, PatrolController, Wait
from .landscape import BIOMES, CHUNK, DEFAULT_SEED, FEATURES, generate
from .navigation import DIAGONAL, can_step, footprint, route
from .world import WORLD, Position

ROSTER = [
    ("Atlas", 244, 256, "Surveying the outpost"),
    ("Nova", 227, 246, "Scouting the ridge"),
    ("Echo", 270, 255, "Checking the ruins"),
    ("Raven", 231, 267, "Searching for supplies"),
    ("Orion", 281, 269, "Patrolling the crossing"),
    ("Sage", 286, 259, "Mapping the valley"),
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
        self.agents: list[Agent] = []
        taken = set()
        rng = Random(seed)
        for name, x, y, task in ROSTER:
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
                controller_factory(name, rng)
                if controller_factory is not None
                else PatrolController(rng)
            )
            self.agents.append(Agent(name, task, spawn, spawn, controller))
        self.notice = ""

    @property
    def positions(self):
        return [agent.position for agent in self.agents]

    def _plan(
        self,
        agent: Agent,
        action: MoveTo | Wait,
        others: set[Position],
        *,
        manual=False,
    ):
        """The engine validates requests from both controllers and the player."""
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
        ticks = ceil(remaining - 1e-10)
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
            if not agent.path:
                action = agent.controller.decide(agent.observe(self.tick, self.minutes))
                self._plan(agent, action, others)
            path = agent.path
            budget = 1.0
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
        elif action.startswith("goto:"):
            try:
                index, x, y = map(int, action[5:].split(","))
                if not 0 <= index < len(self.agents):
                    raise ValueError
                goal = WORLD.position(x, y)
            except (ValueError, TypeError):
                self.notice = "Invalid destination"
                return
            agent = self.agents[index]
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
            speed=self.speed,
            agents=agents,
            notice=self.notice,
        )

    def metadata(self):
        return dict(
            biomes=BIOMES, features=FEATURES, sites=self.land.sites, chunk=CHUNK
        )
