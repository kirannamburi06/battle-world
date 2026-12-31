"""Tile-centred line of sight. Keep hidden terrain out of observations."""

from dataclasses import dataclass
from functools import lru_cache
from typing import TYPE_CHECKING, NamedTuple

import numpy as np

from .energy import TIRED
from .inventory import Item
from .landscape import BIOMES, FEATURE, FEATURES, HEIGHT, Landscape
from .needs import SUPPLY_AT
from .world import Position

if TYPE_CHECKING:
    from .agent import Agent

OPAQUE = frozenset(
    {
        "Pine",
        "Boulder",
        "Cabin",
        "Watchtower",
        "Ruin",
        "Palm",
        "Building footprint",
        "City tower",
        "Clinic",
        "Burnt vehicle",
        "Viaduct pier",
    }
)
BLOCKS = np.array([name in OPAQUE for name in FEATURES])
HIDDEN = 255


class Tile(NamedTuple):
    biome: str
    elevation: int
    feature: str
    blocked: bool


@dataclass(frozen=True, slots=True)
class Contact:
    id: str
    name: str
    position: Position
    status: str
    requests: tuple[Item, ...] = ()


@dataclass(frozen=True, slots=True)
class Vision:
    origin: Position
    radius: int = 0
    cells: bytes = b""
    contacts: tuple[Contact, ...] = ()
    food: tuple[Position, ...] = ()

    def tile_at(self, point: Position) -> Tile | None:
        dx, dy = point.x - self.origin.x, point.y - self.origin.y
        r = self.radius
        if not r or max(abs(dx), abs(dy)) > r:
            return None
        offset = ((dy + r) * (2 * r + 1) + dx + r) * 6
        biome, height, _, _, feature, blocked = self.cells[offset : offset + 6]
        if biome == HIDDEN:
            return None
        return Tile(BIOMES[biome], height, FEATURES[feature], bool(blocked))

    def snapshot(self) -> dict:
        # One binary digit per tile in the local square, north to south.
        visible = np.frombuffer(self.cells, dtype=np.uint8)[::6] != HIDDEN
        return dict(
            radius=self.radius,
            distress=[
                dict(
                    id=c.id,
                    name=c.name,
                    items=list(c.requests),
                    adjacent=max(
                        abs(c.position.x - self.origin.x),
                        abs(c.position.y - self.origin.y),
                    )
                    == 1,
                )
                for c in self.contacts
                if c.requests
            ],
            mask=(visible.astype(np.uint8) + 48).tobytes().decode("ascii"),
            count=int(visible.sum()),
            contacts=[c.name for c in self.contacts],
        )


def _interior(x: int, y: int):
    """Cross grid boundaries in order, checking both flanks at exact corners."""
    ax, ay = abs(x), abs(y)
    sx, sy = (1 if x > 0 else -1), (1 if y > 0 else -1)
    u = v = 0
    while u != ax or v != ay:
        delta = (2 * u + 1) * ay - (2 * v + 1) * ax
        if delta == 0:
            yield (u + 1) * sx, v * sy
            yield u * sx, (v + 1) * sy
        u += delta <= 0
        v += delta >= 0
        if u != ax or v != ay:
            yield u * sx, v * sy


@lru_cache(maxsize=16)
def _rays(radius: int):
    """Cache geometry only. A blocking destination can itself be seen."""
    side = 2 * radius + 1
    center = radius * side + radius
    paths, targets = [], []
    for y in range(-radius, radius + 1):
        for x in range(-radius, radius + 1):
            if x * x + y * y <= radius * radius:
                paths.append([center + dy * side + dx for dx, dy in _interior(x, y)])
                targets.append(center + y * side + x)
    indices = np.full((len(paths), max(map(len, paths))), center, dtype=np.int32)
    for row, path in enumerate(paths):
        indices[row, : len(path)] = path
    return np.asarray(targets), indices


def field(land: Landscape, origin: Position, radius: int) -> Vision:
    if radius == 0:
        return Vision(origin)
    side = 2 * radius + 1
    left, top = origin.x - radius, origin.y - radius
    x, y = max(0, left), max(0, top)
    patch = land.tiles[y : top + side, x : left + side]
    cells = np.full((side, side, 6), HIDDEN, dtype=np.uint8)
    cells[y - top : y - top + patch.shape[0], x - left : x - left + patch.shape[1]] = (
        patch
    )
    opaque = np.ones((side, side), dtype=bool)
    valid = cells[:, :, 0] != HIDDEN
    opaque[valid] = BLOCKS[cells[:, :, FEATURE][valid]] | (
        cells[:, :, HEIGHT][valid] > 65
    )
    opaque[radius, radius] = False
    targets, rays = _rays(radius)
    visible = np.zeros(side * side, dtype=bool)
    visible[targets] = ~opaque.ravel()[rays].any(axis=1)
    cells[~visible.reshape(side, side)] = HIDDEN
    return Vision(origin, radius, cells.tobytes())


def perceive(
    land: Landscape, observer: "Agent", agents: list["Agent"], minutes: int
) -> Vision:
    if observer.health.incapacitated or observer.sleep.asleep:
        return Vision(observer.position)
    radius = 24 + observer.skills.navigation.level
    if observer.energy.level <= TIRED:
        radius -= 4
    if not 360 <= minutes % 1440 < 1080:
        radius //= 2
    view = field(land, observer.position, radius)
    contacts = []
    for other in agents:
        if other.dead or other is observer or view.tile_at(other.position) is None:
            continue
        status = "active"
        if other.health.incapacitated:
            status = "incapacitated"
        elif other.sleep.asleep:
            status = "sleeping"
        elif other.energy.resting:
            status = "resting"
        requests = []
        if other.health.incapacitated:
            if other.needs.thirst >= SUPPLY_AT:
                requests.append(Item.WATER)
            if other.needs.hunger >= SUPPLY_AT:
                requests.append(Item.RATION)
        contacts.append(
            Contact(
                other.profile.id, other.name, other.position, status, tuple(requests)
            )
        )
    return Vision(view.origin, radius, view.cells, tuple(contacts))
