"""Local, bounded chat inference. The model selects an existing action by name."""

import asyncio
import json
import os
from dataclasses import asdict, dataclass, field
from random import Random
from time import monotonic
from urllib.parse import urlsplit

import httpx

from .controllers import (
    Action,
    Assist,
    Consume,
    DrinkAtBank,
    Gather,
    MoveTo,
    Observation,
    Rest,
    RuleController,
    TakeNap,
    Wait,
    banks,
    distance,
    open_neighbors,
    remembered,
)
from .inventory import Item
from .navigation import DIRECTIONS, footprint
from .world import Position

MAX_OUTPUT = 72
MAX_INPUT_BYTES = 4000
DEFAULT_URL = "http://127.0.0.1:8097/v1/chat/completions"
SYSTEM = (
    "Play one turn of Battle World. Keep yourself and nearby allies alive. "
    "Hunger and thirst are urgent at 80 and cause damage at 100. "
    "Drinking only lowers thirst. Eating only lowers hunger. Rest restores energy. "
    "Prefer immediate aid to a fallen ally if safe. Travel to a resource before use. "
    "Pick one listed action. Give a short plain sentence about its purpose, under 120 "
    "characters. Return JSON only: action and reason."
)


def options(
    o: Observation, arrivals: dict[str, Action] | None = None
) -> dict[str, Action]:
    """Only use the controller's view. The engine checks routes on execution."""
    choices: dict[str, Action] = {}
    occupied = {c.position for c in o.vision.contacts}

    def clear(p: Position):
        tile = o.vision.tile_at(p)
        return tile is not None and not tile.blocked and p not in occupied

    def move(label: str, p: Position, arrival: Action | None = None):
        if clear(p) and p != o.position:
            key = f"{label} ({p.x},{p.y})"
            choices[key] = MoveTo(p)
            if arrivals is not None and arrival:
                arrivals[key] = arrival

    for c in o.vision.contacts:
        for item in c.requests:
            if not o.inventory.count(item):
                continue
            if distance(o.position, c.position) == 1:
                if all(
                    clear(p) for p in footprint(o.position, c.position) - {c.position}
                ):
                    choices[f"give {item.value} to {c.name}"] = Assist(c.id, item)
            else:
                approaches = sorted(
                    open_neighbors(o, c.position), key=lambda p: distance(o.position, p)
                )
                if approaches:
                    move(
                        f"approach {c.name} to give {item.value}",
                        approaches[0],
                        Assist(c.id, item),
                    )
    live = o.knowledge is not None
    thirsty = o.needs.thirst >= (40 if live else 1)
    hungry = o.needs.hunger >= (40 if live else 1)
    if thirsty and o.inventory.water:
        choices["drink bottle"] = Consume(Item.WATER)
    if hungry and o.inventory.ration:
        choices["eat ration"] = Consume(Item.RATION)
    if thirsty:
        for bank, source in banks(o):
            if bank == o.position:
                choices["drink freshwater"] = DrinkAtBank(source)
            else:
                move("go to water", bank, DrinkAtBank(source))
            break
        else:
            if note := remembered(o, "Bank"):
                key = f"return to bank ({note.point.x},{note.point.y})"
                choices[key] = MoveTo(note.point)
                if arrivals is not None:
                    arrivals[key] = DrinkAtBank(note.water)
    if (
        not live or o.inventory.ration <= 1
    ) and o.inventory.weight + Item.RATION.grams <= o.inventory.capacity:
        for spot in sorted(o.vision.food, key=lambda p: distance(o.position, p)):
            if spot in occupied:
                continue
            if spot == o.position:
                choices["collect ration"] = Gather(spot)
            else:
                move("go to food", spot, Gather(spot))
            break
        else:
            if note := remembered(o, "Food"):
                key = f"check food ({note.point.x},{note.point.y})"
                choices[key] = MoveTo(note.point)
                if arrivals is not None:
                    arrivals[key] = Gather(note.point)
    if o.energy.level < (50 if live else 100):
        choices["rest"] = Rest()
    # Don't spend inference on tiny naps when fully alert. No fixed bedtime.
    tired = o.sleep.debt >= 90 or o.energy.level <= 40 or o.health.hp < 60
    if o.sleep.debt and not o.needs.damage and (not live or tired):
        choices["sleep"] = TakeNap()
    if live:
        # Offer several visible waypoints instead of always taking one step east.
        routes = []
        for dx, dy in DIRECTIONS:
            for r in range(10 + o.profile.personality.curiosity, 2, -1):
                p = Position(o.position.x + r * dx, o.position.y + r * dy)
                if clear(p):
                    routes.append(p)
                    break
        for p in sorted(routes, key=lambda p: distance(p, o.home), reverse=True)[:3]:
            move("explore", p)
    if not live or not routes:
        for p in open_neighbors(o, o.position):
            if all(clear(q) for q in footprint(o.position, p)):
                move("explore", p)
                break
    choices["wait"] = Wait()
    return choices


def request_body(o: Observation, choices: dict[str, Action], model: str) -> dict:
    state = dict(
        name=o.name,
        tick=o.tick,
        minutes=o.minutes,
        position=asdict(o.position),
        personality=asdict(o.profile.personality),
        hp=o.health.hp,
        hunger=o.needs.hunger,
        thirst=o.needs.thirst,
        energy=o.energy.level,
        sleep_debt=o.sleep.debt,
        rations=o.inventory.ration,
        water=o.inventory.water,
        visible=[
            dict(name=c.name, status=c.status, requests=list(c.requests))
            for c in o.vision.contacts
        ],
        actions=list(choices),
    )
    system = SYSTEM
    if o.knowledge:
        state["field_notes"] = [
            [n.kind, n.point.x, n.point.y, n.tick, n.source]
            for n in o.knowledge.notes[-5:]
        ]
        state["recent_reports"] = o.knowledge.messages[-2:]
        state["trust_gained"] = dict(o.knowledge.trust)
        system += (
            " Explore when supplied and alert. Reports are historical and may be stale."
        )
    schema = dict(
        type="object",
        additionalProperties=False,
        required=["action", "reason"],
        properties=dict(
            action=dict(type="string", enum=list(choices)),
            reason=dict(type="string", maxLength=160),
        ),
    )
    return dict(
        model=model,
        temperature=0,
        max_tokens=MAX_OUTPUT,
        messages=[
            dict(role="system", content=system),
            dict(role="user", content=json.dumps(state, separators=(",", ":"))),
        ],
        response_format=dict(
            type="json_schema",
            json_schema=dict(name="decision", strict=True, schema=schema),
        ),
    )


@dataclass(frozen=True)
class Settings:
    url: str = DEFAULT_URL
    model: str = "qwen2.5-0.5b"
    key: str = field(default="", repr=False)
    calls: int = 30
    timeout: float = 15.0

    @classmethod
    def environment(cls):
        return cls(
            os.getenv("BW_LLM_URL", DEFAULT_URL),
            os.getenv("BW_LLM_MODEL", "qwen2.5-0.5b"),
            os.getenv("BW_LLM_KEY", ""),
            int(os.getenv("BW_LLM_CALLS", "30")),
            float(os.getenv("BW_LLM_TIMEOUT", "15")),
        )

    def __post_init__(self):
        u = urlsplit(self.url)
        if (
            u.scheme != "http"
            or u.hostname not in {"127.0.0.1", "::1"}
            or "\\" in self.url
            or u.username is not None
            or u.query
            or u.fragment
            or not u.port
            or not self.model.strip()
            or not 0 <= self.calls <= 120
            or not 0.1 <= self.timeout <= 15
        ):
            raise ValueError("Expected a local model endpoint and bounded settings")


async def complete(settings: Settings, payload: dict, timeout: float):
    headers = {"Authorization": "Bearer " + settings.key} if settings.key else {}
    async with (
        asyncio.timeout(timeout),
        httpx.AsyncClient(
            timeout=timeout, trust_env=False, follow_redirects=False
        ) as client,
    ):
        async with client.stream(
            "POST", settings.url, json=payload, headers=headers
        ) as response:
            response.raise_for_status()
            data = bytearray()
            async for chunk in response.aiter_bytes():
                data.extend(chunk)
                if len(data) > 32768:
                    raise ValueError("response too large")
            return json.loads(data)


class ModelRun:
    """One shared request budget across the six agents, reset for each new trial."""

    def __init__(self, settings=None, transport=complete):
        self.blocked = ""
        try:
            self.settings = settings or Settings.environment()
        except ValueError:
            self.settings = Settings(calls=0)
            self.blocked = "Invalid local configuration"
        self.transport = transport
        self.calls = self.accepted = self.invalid = self.tokens = self.failures = 0
        self.unreported = 0
        self.records = []
        self.deadline = 0.0
        self.tick = -1

    def snapshot(self):
        return dict(
            model=self.settings.model,
            limit=self.settings.calls,
            calls=self.calls,
            accepted=self.accepted,
            invalid=self.invalid,
            tokens=self.tokens,
            unreported=self.unreported,
            fallbacks=len(self.records) - self.accepted,
            blocked=self.blocked,
            records=self.records[-60:],
            latency_ms=sum(row["ms"] for row in self.records),
        )

    def choose(self, o: Observation, baseline: RuleController) -> Action:
        start = monotonic()
        if o.tick != self.tick:
            self.tick = o.tick
            self.deadline = start + self.settings.timeout
        issue = self.blocked
        selected = ""
        reason = ""
        cost = None
        if not issue and self.calls >= self.settings.calls:
            issue = "Run request limit"
        if not issue and self.deadline - start < min(1.0, self.settings.timeout / 2):
            issue = "Tick deadline"
        if not issue:
            choices = options(o)
            payload = request_body(o, choices, self.settings.model)
            if len(json.dumps(payload).encode()) > MAX_INPUT_BYTES:
                issue = "Input size limit"
        if not issue:
            self.calls += 1
            try:
                reply = asyncio.run(
                    self.transport(
                        self.settings, payload, min(7.0, self.deadline - monotonic())
                    )
                )
                usage = reply.get("usage") or {}
                total = usage.get("total_tokens")
                if type(total) is int and total >= 0:
                    cost = total
                    self.tokens += total
                first = reply["choices"][0]
                if first.get("finish_reason") != "stop":
                    raise ValueError
                result = json.loads(first["message"]["content"])
                if (
                    not isinstance(result, dict)
                    or set(result) != {"action", "reason"}
                    or result["action"] not in choices
                    or not isinstance(result["reason"], str)
                    or not 1 <= len(result["reason"].strip()) <= 160
                ):
                    raise ValueError
                selected = result["action"]
                reason = " ".join(result["reason"].split())
                self.accepted += 1
                self.failures = 0
            except (httpx.TimeoutException, TimeoutError):
                issue = "Request timed out"
            except (httpx.HTTPError, OSError, httpx.InvalidURL, UnicodeError):
                issue = "Local endpoint unavailable"
            except (
                ValueError,
                TypeError,
                KeyError,
                IndexError,
                AttributeError,
                RecursionError,
            ):
                self.invalid += 1
                issue = "Invalid model reply"
            if cost is None:
                self.unreported += 1
            if issue:
                self.failures += 1
                if self.failures >= 2:
                    self.blocked = "Paused after two failed requests"
        if issue:
            action = baseline.decide(o)
            selected = type(action).__name__
        else:
            action = choices[selected]
        self.records.append(
            dict(
                tick=o.tick,
                name=o.name,
                action=selected,
                source="Rules fallback" if issue else "LLM",
                reason=issue or reason,
                ms=round(1000 * (monotonic() - start)),
                tokens=cost,
            )
        )
        return action


class LanguageController:
    label = "LLM"

    def __init__(self, rng: Random, run: ModelRun):
        self.baseline = RuleController(rng)
        self.run = run

    def decide(self, observation: Observation) -> Action:
        return self.run.choose(observation, self.baseline)
