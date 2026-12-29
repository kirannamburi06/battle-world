"""A seeded island. Each tile occupies six bytes in a row-major array."""

from dataclasses import dataclass
from functools import lru_cache
from random import Random

import numpy as np

from .world import WORLD, Position

SIZE = WORLD.width
CHUNK = 32
DEFAULT_SEED = 731
# These indices also define the compact /api/map wire format.
BIOME, HEIGHT, HEAT, WET, FEATURE, BLOCKED = range(6)
BIOMES = (
    "Ocean",
    "Beach",
    "Grassland",
    "Forest",
    "Desert",
    "Marsh",
    "Highlands",
    "Snow",
    "River",
    "Lake",
    "Badlands",
    "Volcanic",
    "Ruins",
    "Radiation zone",
)
FEATURES = (
    "Open",
    "Pine",
    "Boulder",
    "Cactus",
    "Cabin",
    "Watchtower",
    "Road",
    "Bridge",
    "Ruin",
    "Reeds",
    "Campfire",
    "Palm",
    "Building footprint",
    "City tower",
    "Clinic",
    "Burnt vehicle",
    "Impact crater",
    "Utility pole",
    "Hazard sign",
    "Viaduct pier",
    "Charred tree",
)


@dataclass(frozen=True)
class Landscape:
    seed: int
    tiles: np.ndarray
    sites: tuple
    walls: bytes

    def chunk(self, cx: int, cy: int):
        if not (0 <= cx < SIZE // CHUNK and 0 <= cy < SIZE // CHUNK):
            raise IndexError("Chunk outside map")
        return self.tiles[cy * CHUNK : (cy + 1) * CHUNK, cx * CHUNK : (cx + 1) * CHUNK]

    def walkable(self, p: Position):
        return WORLD.contains(p) and not self.walls[p.y * SIZE + p.x]


def noise(rng, spacing):
    """Interpolate coarse random samples smoothly in both directions."""
    grid = rng.uniform(-1, 1, (SIZE // spacing + 2,) * 2)
    index, t = np.divmod(np.arange(SIZE), spacing)
    t = t / spacing
    blend = t * t * (3 - 2 * t)
    rows = grid[:, index] * (1 - blend) + grid[:, index + 1] * blend
    return rows[index] * (1 - blend[:, None]) + rows[index + 1] * blend[:, None]


@lru_cache(maxsize=4)
def generate(seed: int = DEFAULT_SEED):
    if not 0 <= seed <= 999999:
        raise ValueError("Seed outside supported range")
    rng = np.random.default_rng(seed)
    random = Random(seed)
    y, x = np.indices((SIZE, SIZE))
    broad = noise(rng, 74)
    detail = noise(rng, 19)
    rim = np.hypot((x - 256) / 241, (y - 256) / 238)
    ridge = np.exp(-(((y - 117 - 23 * broad) / 43) ** 2))
    crater = np.hypot(x - 383, y - 353)
    cone = np.maximum(0, 1 - crater / 53)
    # Preserve a gentle, traversable valley around the starting settlement.
    valley = np.clip((np.hypot(x - 256, y - 256) - 38) / 85, 0, 1)
    coast = np.clip((rim - 0.72) * 4, 0, 1.4)
    elevation = (
        19
        + 4 * detail
        + 3 * broad
        + valley * (12 * broad + ridge * (85 + 39 * detail) + cone * 87)
        - coast * 23
    )
    ocean = ((rim > 0.73) & (elevation < 2)) | (rim > 1.02 + broad * 0.05)
    elevation = np.maximum(elevation, 3)
    elevation[ocean] = 0
    temperature = np.clip(9 + y * 0.17 + noise(rng, 65) * 7 - elevation * 0.32, 0, 60)
    moisture = np.clip(
        58 + noise(rng, 54) * 28 + noise(rng, 20) * 8 + 22 * np.sin(x / 62) - y * 0.045,
        0,
        100,
    )
    # A winding channel crosses the valley, feeding a lake and the southern sea.
    phase = random.uniform(-2, 2)
    channel = (
        253
        + 20 * np.sin((y - 256) / 42)
        + 7 * np.sin((y - 256) / 17)
        + 12 * np.sin((y - 256) / 63 + phase)
        - 12 * np.sin(phase)
    )
    # Straight approaches keep the deck and rails aligned across each river bend.
    for crossing in (202, 256, 310):
        channel = np.where(abs(y - crossing) <= 3, channel[crossing, 0], channel)
    distance = np.abs(x - channel)
    lake = ((x - channel) / 31) ** 2 + ((y - 354) / 24) ** 2 + detail * 0.26 < 1
    river = (distance < 5 + 1.6 * detail) & (y >= 138)
    water = (lake | river) & ~ocean
    bank = np.clip(
        np.minimum(distance - 5, np.hypot(x - channel, y - 354) - 26) / 9, 0, 1
    )
    level = np.clip((458 - y) * 0.044, 0, 15)
    taper = np.clip((y - 116) / 22, 0, 1) * (1 - bank)
    elevation = np.where(ocean, 0, elevation * (1 - taper) + (level + 2) * taper)
    elevation[water] = level[water]
    # The river valley is wetter and cooler than the exposed southern plains.
    valley_weight = np.clip(1 - np.hypot(x - 256, y - 256) / 98, 0, 1)
    moisture = np.maximum(moisture, np.minimum(66, 95 * valley_weight))
    temperature -= valley_weight * 12
    moisture = np.where(water, 100, moisture)
    biome = np.full((SIZE, SIZE), 2, dtype=np.uint8)
    biome[moisture > 55] = 3
    biome[(temperature > 32) & (moisture < 41)] = 4
    biome[(temperature > 39) & (moisture < 24)] = 10
    biome[(temperature > 28) & (moisture > 71)] = 5
    biome[elevation > 38] = 6
    biome[temperature < 6] = 7
    biome[crater < 36] = 11
    biome[(rim > 0.74) & (elevation < 7)] = 1
    biome[(np.hypot(x - 141, y - 358) + detail * 6) < 29] = 13
    biome[ocean] = 0
    biome[river & ~ocean] = 8
    biome[lake & ~ocean] = 9
    feature = np.zeros_like(biome)
    walls = ocean | water | (elevation > 65) | (crater < 11)
    # Timber crossings and roads join both halves of the island.
    for row in (202, 256, 310):
        road = (np.abs(y - row) <= 2) & (x >= 161) & (x <= 352) & ~ocean
        feature[road] = 6
        feature[road & water] = 7
        feature[road & (distance <= 8)] = 7
        elevation[road & (distance <= 8)] = level[row, 0] + 2
        walls[road] = False
    sites = []

    def settlement(name, cx, cy, ruined=False):
        sites.append(dict(name=name, x=cx, y=cy))
        if ruined:
            biome[(np.hypot(x - cx, y - cy) < 24) & ~water & ~ocean] = 12
        for dx, dy, kind in [
            (-10, -8, 4),
            (0, -9, 4),
            (11, -10, 5),
            (8, 8, 4),
            (-6, 9, 4),
        ]:
            px, py = cx + dx, cy + dy
            area = np.s_[py - 3 : py + 4, px - 3 : px + 4]
            if walls[area].any() or feature[area].any():
                continue
            elevation[area] = elevation[py, px]
            walls[area] = True
            feature[area] = 12
            feature[py, px] = 8 if ruined else kind

    # Old Meridian has a street grid and a distinct clinic on its east side.
    for ax in range(163, 210, 10):
        for ay in [184, 194, 211, 221]:
            area = np.s_[ay - 3 : ay + 4, ax - 3 : ax + 4]
            if walls[area].any() or feature[area].any():
                continue
            feature[area] = 12
            feature[ay, ax] = (
                14 if (ax, ay) == (203, 211) else (13 if (ax + ay) % 3 else 8)
            )
            elevation[area] = elevation[ay, ax]
            walls[area] = True
    for col in [168, 178, 188, 198]:
        avenue = (abs(x - col) <= 1) & (y >= 181) & (y <= 224) & ~walls
        feature[avenue] = 6
    settlement("Pinefall", 281, 256)
    sites.append(dict(name="Old Meridian", x=183, y=202))
    biome[(abs(x - 183) <= 25) & (abs(y - 202) <= 23) & ~water & ~ocean] = 12
    settlement("Dustfall", 327, 310)
    settlement("Westwatch", 155, 294)
    settlement("Northgate", 343, 177, True)
    for px, py in [(239, 262), (276, 263), (180, 211)]:
        if not walls[py, px]:
            feature[py, px] = 10
            walls[py, px] = True
    # Keep the six initial positions and their local trails clear of props.
    trail = (y >= 240) & (y < 295) & (x > 214) & (x < 299)
    for cy in range(2, SIZE - 2, 4):
        for cx in range(2, SIZE - 2, 4):
            px, py = cx + random.randrange(-1, 2), cy + random.randrange(-1, 2)
            if feature[py, px] or water[py, px] or ocean[py, px] or trail[py, px]:
                continue
            b = int(biome[py, px])
            chance = {
                3: 0.82,
                2: 0.18,
                4: 0.16,
                5: 0.52,
                1: 0.14,
                7: 0.26,
                6: 0.28,
            }.get(b, 0.11)
            if random.random() > chance:
                continue
            kind = {1: 11, 2: 1, 3: 1, 4: 3, 5: 9, 7: 1}.get(b, 2)
            if random.random() < 0.14:
                kind = 2
            feature[py, px] = kind
            if kind != 9:
                walls[py, px] = True
    # Add damage after vegetation so old seeds retain their original layout.
    # A separate stream keeps the destruction independent of patrol randomness.
    damage = np.random.default_rng(seed + 1_000_000)
    burn = noise(damage, 36)
    burned = (feature == 1) & ((burn > -0.22) | (np.hypot(x - 256, y - 256) < 64))
    feature[burned & (damage.random(x.shape) < 0.86)] = 20

    def clear_site(px, py, rx, ry):
        area = np.s_[py - ry : py + ry + 1, px - rx : px + rx + 1]
        return area if not (feature[area].any() or walls[area].any()) else None

    for px, py in [(235, 277), (292, 240), (177, 236), (307, 272), (213, 280)]:
        area = clear_site(px, py, 5, 3)
        if area:
            walls[area] = True
            feature[area] = 12
            feature[py, px] = 15
            elevation[area] = elevation[py, px]

    for px, py in [
        (249, 279),
        (221, 250),
        (293, 271),
        (147, 244),
        (311, 206),
        (242, 297),
    ]:
        radius = 5
        if clear_site(px, py, radius, radius):
            r = np.hypot(x - px, y - py)
            pit = r <= radius
            feature[pit] = 16
            walls[pit] = True
            elevation[pit] = np.maximum(
                1, elevation[py, px] + 3 - 14 * (1 - r[pit] / radius)
            )

    for px, py, kind in [
        (224, 264, 17),
        (220, 244, 17),
        (212, 228, 17),
        (242, 280, 18),
        (228, 243, 20),
        (281, 278, 20),
        (298, 264, 17),
        (302, 239, 17),
        (209, 217, 19),
        (218, 215, 19),
        (227, 213, 19),
        (236, 211, 19),
    ]:
        if not water[py, px] and not ocean[py, px] and feature[py, px] in (0, 1, 2, 20):
            walls[py, px] = True
            feature[py, px] = kind
    tiles = np.stack(
        (biome, np.clip(elevation, 0, 255), temperature, moisture, feature, walls),
        axis=-1,
    ).astype(np.uint8)
    tiles.flags.writeable = False
    return Landscape(seed, tiles, tuple(sites), walls.tobytes())
