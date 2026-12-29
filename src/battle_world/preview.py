"""Per-tab patrols and commands. Shared terrain is immutable."""

from collections import deque
from dataclasses import asdict
from random import Random

from .landscape import BIOMES, CHUNK, DEFAULT_SEED, FEATURES, generate
from .navigation import route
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
        self.manual = set()
        self.rng = Random(seed)
        self.notice = ""

    def advance(self):
        self.notice = ""
        self.tick += 1
        self.minutes += 1
        occupied = set(self.positions)
        for i, point in enumerate(self.positions):
            path = self.paths[i]
            if not path:
                x, y = self.homes[i].x, self.homes[i].y
                goal = Position(
                    x + self.rng.randint(-6, 6), y + self.rng.randint(-5, 5)
                )
                path.extend(route(self.land, point, goal, occupied - {point}) or [])
            if path and path[0] in occupied:
                goal = path[-1]
                path.clear()
                path.extend(route(self.land, point, goal, occupied - {point}) or [])
                if not path and i in self.manual:
                    self.manual.remove(i)
                    self.notice = "Route interrupted by another survivor"
            if path:
                occupied.remove(point)
                self.positions[i] = path.popleft()
                occupied.add(self.positions[i])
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
            point = self.positions[index]
            path = route(self.land, point, goal, set(self.positions) - {point})
            if path is None:
                self.notice = "No walkable route to that location"
            else:
                self.paths[index] = deque(path)
                if path:
                    self.manual.add(index)
                    unit = "step" if len(path) == 1 else "steps"
                    self.notice = (
                        f"{PATROLS[index][0]} · {len(path)} {unit} to destination"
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
            agents.append(dict(name=name, x=point.x, y=point.y, task=task))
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
