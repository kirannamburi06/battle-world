from dataclasses import replace

import pytest

from battle_world.controllers import Assist, DrinkAtBank, Gather, MoveTo
from battle_world.demo import DURATION, Survival
from battle_world.inventory import Inventory, Item
from battle_world.landscape import BIOMES, FEATURES
from battle_world.needs import Needs
from battle_world.world import Position


@pytest.mark.parametrize(
    "biome,feature,expected",
    [
        ("River", "Open", 40),
        ("Lake", "Open", 40),
        ("Ocean", "Open", 90),
        ("River", "Bridge", 90),
        ("Forest", "Open", 90),
    ],
)
def test_only_visible_adjacent_freshwater(biome, feature, expected):
    sim = Survival()
    agent = sim.agents[2]
    agent.position = Position(10, 10)
    tiles = sim.land.tiles.copy()
    tiles[9:13, 9:13] = (2, 10, 20, 20, 0, 0)
    tiles[10, 11:13] = (BIOMES.index(biome), 10, 20, 20, FEATURES.index(feature), 1)
    sim.land = replace(sim.land, tiles=tiles)
    before = agent.inventory
    sim.execute(agent, DrinkAtBank(Position(12, 10)))
    assert agent.needs.thirst == 90
    sim.execute(agent, DrinkAtBank(Position(11, 10)))
    assert agent.needs.thirst == expected and agent.inventory == before
    tiles[10, 10, 4] = FEATURES.index("Bridge")
    sim.execute(agent, DrinkAtBank(Position(11, 10)))
    assert agent.needs.thirst == expected


def test_collection_is_local_finite_and_capacity_checked():
    sim = Survival()
    a = sim.agents[2]
    spot = a.position
    far = Position(25, 25)
    sim.food = {spot, far}
    assert sim.vision(a).food == (spot,)
    sim.execute(a, Gather(far))
    assert sim.food == {spot, far}
    a.inventory = Inventory(250, ration=1)
    sim.execute(a, Gather(spot))
    assert spot in sim.food
    a.inventory = Inventory(500)
    sim.execute(a, Gather(spot))
    sim.execute(a, Gather(spot))
    assert sim.food == {far} and sim.harvests == 1 and a.inventory.ration == 1


def test_same_conditions_no_manual_assistance_and_reset():
    sim = Survival()
    other = Survival("Random")
    assert sim.positions == other.positions and sim.food == other.food
    start = sim.snapshot()
    assert len(sim.food) == 12
    for cmd in (
        "pack:BW-001,water",
        "drink:BW-001",
        "toggle-supply",
        "policy:BW-001,Random",
    ):
        sim.command(cmd)
    assert sim.snapshot() == start
    sim.command("toggle")
    for _ in range(DURATION):
        sim.advance()
    assert sim.finished and not sim.running
    assert sim.summary()["alive"] == 6
    assert sim.aid == 1 and sim.harvests == 4 and sim.drinks == 7
    assert len(sim.food) + sim.harvests == 12
    assert any(e["message"] == "Atlas recovered" for e in sim.history)
    assert all(a.needs.hunger < 80 for a in sim.agents)
    sim.command("step")
    assert sim.tick == DURATION
    sim.command("reset")
    assert sim.snapshot() == start


def test_death_cannot_be_undone_by_recovery_or_aid():
    sim = Survival("Random")
    a, n = sim.agents[:2]
    for _ in range(9):
        sim.advance()
    assert a.dead and not a.reserved()
    a.needs = Needs()
    sim.execute(n, Assist(a.profile.id, Item.WATER))
    sim.execute(a, MoveTo(Position(240, 252)))
    assert a.decision == "Dead"
    while not sim.finished:
        sim.advance()
    assert a.dead and a.health.hp == 0 and sim.summary()["alive"] == 2
    assert sum(e["message"] == "Atlas died" for e in sim.history) == 1
