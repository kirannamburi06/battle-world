from dataclasses import FrozenInstanceError, replace

import pytest

from battle_world.energy import Energy
from battle_world.health import Health
from battle_world.landscape import BLOCKED, FEATURE, FEATURES, HEIGHT, generate
from battle_world.preview import Preview
from battle_world.skills import Skill, Skills
from battle_world.sleep import Sleep
from battle_world.vision import field
from battle_world.world import Position as P


def flat_map():
    land = generate()
    tiles = land.tiles.copy()
    tiles[:, :, :] = (2, 10, 20, 20, 0, 0)
    return replace(land, tiles=tiles)


@pytest.mark.parametrize(
    "feature", ["Building footprint", "Ruin", "City tower", "Pine", "Boulder"]
)
def test_obstacle_visible_but_not_what_is_behind_it(feature):
    land = flat_map()
    land.tiles[10, 12, FEATURE] = FEATURES.index(feature)
    view = field(land, P(10, 10), 6)
    assert view.tile_at(P(12, 10)).feature == feature
    assert view.tile_at(P(13, 10)) is None
    assert view.tile_at(P(10, 16)) is not None
    assert view.tile_at(P(11, 16)) is None


def test_peaks_and_corner_block_vision_but_water_is_transparent():
    land = flat_map()
    land.tiles[10, 11, BLOCKED] = 1
    land.tiles[10, 11, 0] = 8
    assert field(land, P(10, 10), 5).tile_at(P(12, 10)) is not None
    land.tiles[10, 11, HEIGHT] = 70
    view = field(land, P(10, 10), 5)
    assert view.tile_at(P(11, 10)).elevation == 70
    assert view.tile_at(P(12, 10)) is None
    assert view.tile_at(P(11, 11)) is None


@pytest.mark.parametrize("origin", [P(0, 0), P(511, 511), P(0, 511), P(511, 0)])
def test_mask_matches_perception_at_world_edges(origin):
    view = field(flat_map(), origin, 4)
    wire = view.snapshot()
    assert wire["count"] == 17
    for i, value in enumerate(wire["mask"]):
        pos = P(origin.x + i % 9 - 4, origin.y + i // 9 - 4)
        assert (value == "1") == (view.tile_at(pos) is not None)
        if value == "1":
            assert 0 <= pos.x < 512 and 0 <= pos.y < 512


def test_view_changes_without_a_tick():
    sim = Preview(731)
    atlas = sim.agents[0]
    visible = sim.vision(atlas)
    assert visible.radius == 24
    assert visible.snapshot()["contacts"] == ["Nova", "Raven"]
    atlas.skills = Skills(navigation=Skill(75))
    assert sim.vision(atlas).radius == 26
    atlas.energy = Energy(20)
    assert sim.vision(atlas).radius == 22
    sim.command("clock")
    sim.command("clock")
    assert sim.vision(atlas).radius == 11 and not sim.vision(atlas).contacts
    atlas.sleep = Sleep(20, True)
    assert sim.vision(atlas).snapshot()["count"] == 0
    atlas.sleep = Sleep()
    atlas.health = Health(24)
    assert sim.vision(atlas).snapshot()["mask"] == ""
    assert visible.snapshot()["contacts"] == ["Nova", "Raven"]


def test_unseen_survivor_cannot_influence_counts_or_reveal_private_data():
    sim = Preview()
    sim.land = flat_map()
    atlas, nova = sim.agents[:2]
    atlas.position = P(20, 20)
    nova.position = P(24, 20)
    nova.sleep = Sleep(10, True)
    obs = atlas.observe(0, 480, vision=sim.vision(atlas))
    assert obs.nearby == obs.unavailable == 1
    contact = obs.vision.contacts[0]
    assert contact.name == "Nova" and contact.status == "sleeping"
    assert not hasattr(contact, "inventory")
    with pytest.raises(FrozenInstanceError):
        contact.name = "Changed"
    sim.land.tiles[20, 22, FEATURE] = FEATURES.index("Cabin")
    hidden = atlas.observe(0, 480, vision=sim.vision(atlas))
    assert hidden.nearby == hidden.unavailable == 0
    assert hidden.vision.tile_at(nova.position) is None
    assert obs.vision.tile_at(nova.position) is not None
