"""Personal, per-session field notes. Never query terrain or global food here."""

from collections import deque
from dataclasses import asdict, dataclass, field, replace

from .navigation import DIRECTIONS
from .vision import Vision
from .world import Position

MAX_NOTES = 16
MAX_AGE = 240
TALK_RANGE = 8


@dataclass(frozen=True, slots=True)
class Note:
    kind: str
    point: Position
    tick: int
    source: str = "Self"
    water: Position | None = None


@dataclass(frozen=True, slots=True)
class Knowledge:
    notes: tuple[Note, ...] = ()
    trust: tuple[tuple[str, int], ...] = ()
    messages: tuple[str, ...] = ()

    def recall(self, kind):
        return (n for n in self.notes if n.kind == kind)


@dataclass
class Journal:
    notes: dict[tuple[Position, bool], Note] = field(default_factory=dict)
    trust: dict[str, int] = field(default_factory=dict)
    messages: deque = field(default_factory=lambda: deque(maxlen=8))

    def write(self, n):
        key = (n.point, n.kind == "Bank")
        prior = self.notes.get(key)
        if prior and prior.tick > n.tick:
            return
        self.notes.pop(key, None)
        self.notes[key] = n
        if len(self.notes) > MAX_NOTES:
            del self.notes[min(self.notes, key=lambda p: self.notes[p].tick)]

    def observe(self, view: Vision, tick: int):
        while self.messages and tick - self.messages[0][0] > MAX_AGE:
            self.messages.popleft()
        for key, n in list(self.notes.items()):
            p = n.point
            if tick - n.tick > MAX_AGE:
                del self.notes[key]
            elif n.kind == "Food" and view.tile_at(p) and p not in view.food:
                self.write(Note("Depleted", p, tick))
        for p in view.food:
            self.write(Note("Food", p, tick))
        here = view.tile_at(view.origin)
        if here and here.feature != "Bridge":
            for dx, dy in DIRECTIONS[:4]:
                source = Position(view.origin.x + dx, view.origin.y + dy)
                t = view.tile_at(source)
                if t and t.biome in ("River", "Lake") and t.feature != "Bridge":
                    self.write(Note("Bank", view.origin, tick, water=source))
                    break

    def hear(self, speaker, view, tick):
        p = speaker.position
        if max(abs(p.x - view.origin.x), abs(p.y - view.origin.y)) > TALK_RANGE:
            return
        contact = next((c for c in view.contacts if c.id == speaker.profile.id), None)
        if not contact or contact.status == "sleeping":
            return
        if contact.requests:
            message = f"{contact.name} needs " + " and ".join(contact.requests)
            if not self.messages or not self.messages[-1][1].endswith(message):
                self.messages.append((tick, f"T{tick} · {message}"))
        if contact.status == "incapacitated":
            return
        for n in reversed(tuple(speaker.journal.notes.values())):
            old = self.notes.get((n.point, n.kind == "Bank"))
            if (
                n.source != "Self"
                or tick - n.tick > MAX_AGE
                or view.tile_at(n.point)
                or (old and (old.kind == n.kind or old.tick >= n.tick))
            ):
                continue
            self.write(replace(n, source=contact.name))
            self.messages.append(
                (
                    tick,
                    f"T{tick} · {contact.name} reported {n.kind.lower()} "
                    f"at {n.point.x}, {n.point.y}",
                )
            )
            break

    def thank(self, name, tick):
        self.trust[name] = min(5, self.trust.get(name, 0) + 1)
        self.messages.append((tick, f"T{tick} · Received aid from {name}"))

    def read(self):
        return Knowledge(
            tuple(self.notes.values()),
            tuple(self.trust.items()),
            tuple(m for _, m in self.messages),
        )

    def snapshot(self):
        return dict(
            notes=[asdict(n) for n in reversed(tuple(self.notes.values()))],
            trust=self.trust.copy(),
            messages=[m for _, m in self.messages],
        )
