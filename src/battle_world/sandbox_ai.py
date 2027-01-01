"""Continuous play. Only the simulation thread applies a proposal."""

from collections import deque
from concurrent.futures import Future, ThreadPoolExecutor
from dataclasses import dataclass
from random import Random

from .controllers import (
    Assist,
    DrinkAtBank,
    Gather,
    MoveTo,
    Observation,
    RuleController,
    freshwater,
    remembered,
)
from .inventory import Item
from .llm import ModelRun, options
from .needs import SUPPLY_AT

# One local CPU inference at a time across all sandbox tabs.
_WORKER = ThreadPoolExecutor(max_workers=1, thread_name_prefix="sandbox-model")


def infer(run: ModelRun, obs: Observation):
    # Sandbox requests each have a deadline, even when queued on the same tick.
    run.tick = -1
    baseline = RuleController(Random(f"{obs.profile.id}:{obs.tick}"))
    action = run.choose(obs, baseline)
    return action, run.records[-1].copy()


def emergencies(o):
    flags = {(c.id, item) for c in o.vision.contacts for item in c.requests}
    for item, need in [(Item.WATER, o.needs.thirst), (Item.RATION, o.needs.hunger)]:
        flags.update(
            (threshold, item) for threshold in (SUPPLY_AT, 100) if need >= threshold
        )
    return flags


@dataclass
class Objective:
    record: dict
    original: Observation
    choice: str
    move: MoveTo
    arrival: Gather | Assist | DrinkAtBank | None

    def valid(self, now):
        if emergencies(now) - emergencies(self.original):
            return False
        goal = self.move.destination
        if any(c.position == goal for c in now.vision.contacts):
            return False
        action = self.arrival
        if isinstance(action, Gather):
            return (
                goal in now.vision.food
                or (note := remembered(now, "Food")) is not None
                and note.point == goal
            ) and now.inventory.weight + Item.RATION.grams <= now.inventory.capacity
        if isinstance(action, DrinkAtBank):
            return now.needs.thirst > 0 and (
                freshwater(now.vision, action.source)
                or (note := remembered(now, "Bank")) is not None
                and note.point == goal
            )
        if isinstance(action, Assist):
            return now.inventory.count(action.item) and any(
                c.id == action.target and action.item in c.requests
                for c in now.vision.contacts
            )
        return True


class SandboxAI:
    def __init__(self, run=None):
        self.run = run or ModelRun()
        self.pending: dict[str, tuple[Observation, Future]] = {}
        self.goals: dict[str, Objective] = {}
        self.history = deque(maxlen=60)
        self.fallbacks = 0

    def cancel(self, agent):
        key = agent.profile.id
        job = self.pending.pop(key, None)
        if job:
            job[1].cancel()
        goal = self.goals.pop(key, None)
        if goal:
            goal.record["outcome"] += " · Interrupted"
        if goal and not agent.manual:
            # Finish an already reserved edge before choosing another route.
            while len(agent.path) > int(bool(agent.progress)):
                agent.path.pop()

    def close(self):
        for _, job in self.pending.values():
            job.cancel()
        self.pending.clear()

    def status(self, agent):
        key = agent.profile.id
        job = self.pending.get(key)
        goal = self.goals.get(key)
        state = ""
        if job:
            future = job[1]
            state = (
                "Ready"
                if future.done()
                else "Thinking"
                if future.running()
                else "Queued"
            )
        fallback = ""
        if (
            agent.controller.label == "LLM"
            and not agent.manual
            and not job
            and not goal
        ):
            row = next(
                (r for r in reversed(self.history) if r["name"] == agent.name), None
            )
            if row and row["source"] == "Rules fallback":
                fallback = row["reason"]
        return dict(thinking=state, goal=goal.choice if goal else "", fallback=fallback)

    def snapshot(self):
        return self.run.snapshot() | dict(
            records=list(self.history), fallbacks=self.fallbacks
        )

    def step(self, agent, now, execute):
        key = agent.profile.id
        goal = self.goals.get(key)
        if goal:
            if not goal.valid(now) or (
                not agent.path and now.position != goal.move.destination
            ):
                self.cancel(agent)
                agent.decision = "Objective interrupted"
            elif agent.path:
                return
            else:
                del self.goals[key]
                if goal.arrival:
                    execute(goal.arrival)
                    goal.record["outcome"] += f" · {agent.decision} at tick {now.tick}"
                    return
                goal.record["outcome"] += f" · Arrived at tick {now.tick}"
        if agent.path:
            return
        job = self.pending.get(key)
        if job:
            old, future = job
            if not future.done():
                if emergencies(now) - emergencies(old):
                    self.cancel(agent)
                    agent.decision = "Reconsidering an emergency"
                return
            del self.pending[key]
            action, record = future.result()
            record["reviewed"] = now.tick
            self.history.append(record)
            if record["source"] == "LLM":
                arrivals = {}
                label = record["action"]
                choices = options(now, arrivals)
                if (
                    old.position != now.position
                    or old.inventory != now.inventory
                    or emergencies(now) != emergencies(old)
                    or choices.get(label) != action
                ):
                    record["outcome"] = agent.decision = "Discarded stale choice"
                    return
                execute(action)
                record["outcome"] = agent.decision
                if isinstance(action, MoveTo) and agent.path:
                    self.goals[key] = Objective(
                        record, now, label, action, arrivals.get(label)
                    )
                return
            # A delayed fallback must also use current needs and contacts.
        elif self.run.blocked or self.run.calls >= self.run.settings.calls:
            record = dict(
                tick=now.tick,
                name=now.name,
                source="Rules fallback",
                reason=self.run.blocked or "Run request limit",
                ms=0,
                tokens=None,
            )
            self.history.append(record)
        else:
            self.pending[key] = (now, _WORKER.submit(infer, self.run, now))
            return
        self.fallbacks += 1
        action = agent.controller.baseline.decide(now)
        record["action"] = type(action).__name__
        execute(action)
        record["outcome"] = agent.decision
