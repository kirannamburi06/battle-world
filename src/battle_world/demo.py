"""A deterministic survival challenge, shared by the UI and headless runner."""

from dataclasses import asdict, replace
from random import Random

from .controllers import POLICIES, Gather
from .health import Health
from .inventory import Item
from .needs import Needs
from .preview import Preview
from .world import Position

DURATION = 90


class Survival(Preview):
    permanent_death = True

    def __init__(self, policy="Rules"):
        super().__init__(controller_factory=lambda _, rng: POLICIES[policy](rng))
        self.policy = policy
        self.auto_supply = False
        self.running = False
        self.speed = 4
        atlas, nova, *others = self.agents
        atlas.health = Health(18, 3)
        atlas.needs = Needs(thirst=100)
        nova.position = nova.home = Position(238, 256)
        nova.needs = Needs(thirst=46)
        for agent in others:
            agent.needs = Needs(hunger=88, thirst=90)
            agent.health = Health(80)
        for agent in self.agents:
            agent.inventory = replace(
                agent.inventory, ration=0, water=int(agent is nova)
            )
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
        self.history = []
        self.drinks = 0
        self.harvests = 0
        self.aid = 0

    def vision(self, agent):
        view = super().vision(agent)
        food = tuple(
            p
            for p in sorted(self.food, key=lambda p: (p.x, p.y))
            if view.tile_at(p) is not None
        )
        return replace(view, food=food)

    def log(self, message):
        self.history.append(dict(tick=self.tick, message=message))

    def _apply(self, agent, action, manual, others):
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
            self.harvests += 1
            self.log(f"{agent.name} gathered a ration")
            return "Gathered a ration"
        before = agent.sequence
        result = super()._apply(agent, action, manual, others)
        if agent.sequence != before:
            if agent.gesture.startswith("give-"):
                self.aid += 1
                self.log(f"{agent.name} {result[0].lower()}{result[1:]}")
            elif agent.gesture == "drink":
                if result == "Drank from the bank":
                    self.drinks += 1
                    self.log(f"{agent.name} drank at the bank")
                else:
                    self.log(f"{agent.name} used a bottle")
            elif agent.gesture == "eat":
                self.log(f"{agent.name} ate a ration")
        return result

    @property
    def finished(self):
        return self.tick >= DURATION or all(a.dead for a in self.agents)

    def advance(self):
        if self.finished:
            return
        prior = [(a.dead, a.health.incapacitated) for a in self.agents]
        super().advance()
        for a, (dead, down) in zip(self.agents, prior, strict=True):
            if a.dead and not dead:
                self.log(f"{a.name} died")
            elif not a.dead and down != a.health.incapacitated:
                self.log(a.name + (" collapsed" if not down else " recovered"))
        if self.finished:
            self.running = False

    def command(self, action):
        if action == "reset":
            self.__init__(self.policy)
        elif not self.finished and action in ("step", "toggle", "1", "2", "4"):
            super().command(action)

    def summary(self):
        return dict(
            policy=self.policy,
            duration=DURATION,
            finished=self.finished,
            alive=sum(not a.dead for a in self.agents),
            active=sum(not a.health.incapacitated for a in self.agents),
            hp=sum(a.health.hp for a in self.agents),
            drinks=self.drinks,
            gathered=self.harvests,
            aid=self.aid,
        )

    def snapshot(self):
        return super().snapshot() | dict(
            survival=self.summary(),
            events=self.history.copy(),
            food=[asdict(p) for p in sorted(self.food, key=lambda p: (p.x, p.y))],
        )


if __name__ == "__main__":
    for policy in ("Rules", "Random"):
        sim = Survival(policy)
        while not sim.finished:
            sim.advance()
        print(sim.summary())
        for event in sim.history:
            print(event["tick"], event["message"])
