"""A seeded survival challenge, shared by the UI and headless runner."""

from dataclasses import replace

from .controllers import POLICIES
from .health import Health
from .llm import LanguageController, ModelRun
from .needs import Needs
from .preview import Preview
from .world import Position

DURATION = 90


class Survival(Preview):
    permanent_death = True
    continuous = False

    def __init__(self, policy="Rules"):
        self.model_run = ModelRun() if policy == "LLM" else None

        def factory(_, rng):
            if self.model_run:
                return LanguageController(rng, self.model_run)
            return POLICIES[policy](rng)

        super().__init__(controller_factory=factory)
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
        self._seed_food()
        self.history = []
        self.drinks = 0
        self.harvests = 0
        self.aid = 0

    def log(self, message):
        self.history.append(dict(tick=self.tick, message=message))

    def execute(self, agent, action, *, manual=False, others=None):
        super().execute(agent, action, manual=manual, others=others)
        if self.model_run and self.model_run.records:
            last = self.model_run.records[-1]
            if last["tick"] == self.tick and last["name"] == agent.name:
                last["outcome"] = agent.decision

    def _apply(self, agent, action, manual, others):
        before = agent.sequence
        result = super()._apply(agent, action, manual, others)
        if result == "Gathered a ration":
            self.harvests += 1
            self.log(f"{agent.name} gathered a ration")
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
            inference=self.model_run.snapshot() if self.model_run else None,
            events=self.history.copy(),
        )


if __name__ == "__main__":
    import argparse
    import json

    parser = argparse.ArgumentParser(description="Run the Last Water trial")
    parser.add_argument("--policy", choices=("Rules", "Random", "LLM"))
    args = parser.parse_args()
    for policy in [args.policy] if args.policy else ("Rules", "Random"):
        sim = Survival(policy)
        while not sim.finished:
            sim.advance()
        if sim.model_run:
            print(
                json.dumps(
                    dict(
                        summary=sim.summary(),
                        decisions=sim.model_run.records,
                        metrics={
                            k: v
                            for k, v in sim.model_run.snapshot().items()
                            if k != "records"
                        },
                        events=sim.history,
                    )
                )
            )
            continue
        print(sim.summary())
        for event in sim.history:
            print(event["tick"], event["message"])
