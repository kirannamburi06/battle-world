"""Scripted patrols, independent of the web server and renderer."""

from dataclasses import asdict

from .world import WORLD

ROUTES = [
    ("Atlas", 230, 259, "Surveying the outpost"),
    ("Nova", 157, 183, "Scouting the ridge"),
    ("Echo", 355, 183, "Checking the ruins"),
    ("Raven", 143, 317, "Searching for supplies"),
    ("Orion", 323, 328, "Patrolling the crossing"),
    ("Sage", 382, 255, "Mapping the valley"),
]


class Preview:
    def __init__(self):
        self.tick = 0
        self.speed = 1
        self.running = True

    def command(self, action):
        if action == "toggle":
            self.running = not self.running
        elif action == "step":
            self.running = False
            self.tick += 1
        elif action in ("1", "2", "4"):
            self.speed = int(action)
        elif action == "reset":
            self.__init__()

    def snapshot(self):
        agents = []
        for i, (name, x, y, task) in enumerate(ROUTES):
            phase = (self.tick + i * 7) % 48
            point = WORLD.move(
                WORLD.position(x, y),
                12 - abs(phase - 24),
                6 - abs((phase + 12) % 48 - 24) // 2,
            )
            agents.append(dict(name=name, x=point.x, y=point.y, task=task))
        return dict(
            world=asdict(WORLD),
            tick=self.tick,
            running=self.running,
            speed=self.speed,
            agents=agents,
        )
