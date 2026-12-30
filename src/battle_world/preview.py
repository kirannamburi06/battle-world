"""Per-tab patrols and commands. Shared terrain is immutable."""

from collections import deque
from dataclasses import asdict
from math import ceil, hypot
from random import Random

from .landscape import BIOMES, CHUNK, DEFAULT_SEED, FEATURES, generate
from .navigation import DIAGONAL, can_step, footprint, route
from .world import WORLD, Position

PATROLS = [
    ("Atlas", 244, 256, "Surveying the outpost"),
    ("Nova", 227, 246, "Scouting the ridge"),
    ("Echo", 270, 255, "Checking the ruins"),
    ("Raven", 231, 267, "Searching for supplies"),
    ("Orion", 281, 269, "Patrolling the crossing"),
    ("Sage", 286, 259, "Mapping the valley"),
]


class Preview:
    def __init__(self, seed=DEFAULT_SEED):
        self.land = generate(seed)
        self.tick = 0
        self.minutes = 480
        self.speed = 1
        self.running = True
        self.positions = []
        for _, x, y, _ in PATROLS:
            # Shift a spawn to nearby dry ground if the river moved with the seed.
            spawn = next(
                p
                for r in range(32)
                for dx in range(-r, r + 1)
                for dy in range(-r, r + 1)
                if max(abs(dx), abs(dy)) == r
                if self.land.walkable(p := Position(x + dx, y + dy))
                and p not in self.positions
            )
            self.positions.append(spawn)
        self.homes = self.positions.copy()
        self.paths = [deque() for _ in PATROLS]
        self.progress = [0.0 for _ in PATROLS]
        self.motion = [[] for _ in PATROLS]
        self.manual = set()
        self.rng = Random(seed)
        self.notice = ""

    def reserved(self, i):
        """Keep a partly traversed edge clear until the survivor finishes it."""
        point = self.positions[i]
        if self.progress[i]:
            return footprint(point, self.paths[i][0])
        return {point}

    def advance(self):
        self.notice = ""
        self.tick += 1
        self.minutes += 1
        occupied = set().union(*(self.reserved(i) for i in range(len(PATROLS))))
        for i, point in enumerate(self.positions):
            # Earlier movements stay reserved for this tick to prevent crossings.
            others = occupied - self.reserved(i)
            path = self.paths[i]
            self.motion[i] = []
            if not path:
                home = self.homes[i]
                goal = Position(
                    home.x + self.rng.randint(-6, 6), home.y + self.rng.randint(-5, 5)
                )
                path.extend(route(self.land, point, goal, others) or [])
            budget = 1.0
            while path and budget > 1e-10:
                if not can_step(self.land, point, path[0], others):
                    goal = path[-1]
                    path.clear()
                    self.progress[i] = 0
                    path.extend(route(self.land, point, goal, others) or [])
                    if not path:
                        if i in self.manual:
                            self.manual.remove(i)
                            self.notice = "Route interrupted by another survivor"
                        break
                end = path[0]
                occupied.update(footprint(point, end))
                dx, dy = end.x - point.x, end.y - point.y
                length = DIAGONAL if dx and dy else 1.0
                distance = min(budget, length - self.progress[i])
                budget -= distance
                self.progress[i] += distance
                fraction = self.progress[i] / length
                self.motion[i].append(
                    dict(x=point.x + fraction * dx, y=point.y + fraction * dy)
                )
                if fraction < 1 - 1e-10:
                    break
                self.progress[i] = 0.0
                point = self.positions[i] = path.popleft()
            if not path and i in self.manual:
                self.manual.remove(i)
                self.notice = f"{PATROLS[i][0]} arrived at the marker"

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
            self.__init__(self.land.seed)
        elif action == "clock":
            self.minutes += 360
        elif action.startswith("goto:"):
            try:
                index, x, y = map(int, action[5:].split(","))
                if not 0 <= index < len(PATROLS):
                    raise ValueError
                goal = WORLD.position(x, y)
            except (ValueError, TypeError):
                self.notice = "Invalid destination"
                return
            # A redirect finishes the in-flight edge before taking the new route.
            prefix = [self.paths[index][0]] if self.progress[index] else []
            point = prefix[0] if prefix else self.positions[index]
            others = set().union(
                *(self.reserved(j) for j in range(len(PATROLS)) if j != index)
            )
            path = route(self.land, point, goal, others)
            if path is None:
                self.notice = "No walkable route to that location"
            else:
                path = prefix + path
                self.paths[index] = deque(path)
                if path:
                    self.manual.add(index)
                    unit = "step" if len(path) == 1 else "steps"
                    remaining = -self.progress[index]
                    previous = self.positions[index]
                    for step in path:
                        remaining += hypot(step.x - previous.x, step.y - previous.y)
                        previous = step
                    ticks = ceil(remaining - 1e-10)
                    self.notice = (
                        f"{PATROLS[index][0]} · {len(path)} {unit} · "
                        f"{remaining:.2f} units · ETA "
                        f"{ticks} tick{'s' if ticks != 1 else ''}"
                    )
                else:
                    self.manual.discard(index)
                    self.notice = "Already there"

    def snapshot(self):
        agents = []
        for i, point in enumerate(self.positions):
            name, _, _, task = PATROLS[i]
            if i in self.manual:
                task = f"En route · {len(self.paths[i])} steps"
            agents.append(
                dict(name=name, x=point.x, y=point.y, task=task, motion=self.motion[i])
            )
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
