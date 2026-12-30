from dataclasses import FrozenInstanceError

import pytest

from battle_world.inventory import Inventory, Item
from battle_world.needs import Needs
from battle_world.preview import Preview


@pytest.mark.parametrize("bad", [-1, 0.5, True, "1"])
def test_invalid_quantity(bad):
    with pytest.raises(ValueError):
        Inventory(1000, ration=bad)


def test_exact_capacity_and_empty_stack():
    bag = Inventory(750).add(Item.RATION).add(Item.WATER)
    assert bag.weight == bag.capacity
    with pytest.raises(ValueError):
        bag.add(Item.RATION)
    with pytest.raises(ValueError):
        Inventory(750).remove(Item.WATER)


def test_profile_capacity_and_isolated_snapshots():
    sim = Preview()
    atlas, nova = sim.agents[:2]
    assert atlas.inventory.capacity == 17000
    assert nova.inventory.capacity == 12000
    obs = atlas.observe(0, 480)
    with pytest.raises(FrozenInstanceError):
        obs.inventory.water = 0
    sim.snapshot()["agents"][0]["inventory"]["items"]["water"]["count"] = 0
    sim.command("unpack:BW-001,water")
    assert atlas.inventory.water == 2
    assert nova.inventory.water == obs.inventory.water == 3
    sim.command("reset")
    assert sim.agents[0].inventory == obs.inventory


def test_preview_limits_and_invalid_commands():
    sim = Preview()
    nova = sim.agents[1]
    for _ in range(17):
        sim.command("pack:BW-002,water")
    assert nova.inventory.weight == 11750
    sim.command("pack:BW-002,water")
    assert "capacity" in sim.notice
    sim.command("pack:BW-002,ration")
    assert nova.inventory.weight == 12000
    before = sim.snapshot()["agents"]
    for command in (
        "pack:BW-999,water",
        "pack:BW-002,capacity",
        "unpack:BW-002,water,99",
    ):
        sim.command(command)
        assert sim.snapshot()["agents"] == before


def test_use_requires_both_need_and_stock():
    sim = Preview()
    a = sim.agents[0]
    sim.command("eat:BW-001")
    sim.command("drink:BW-001")
    assert a.inventory.weight == 3250
    a.needs = Needs(1, 90)
    sim.command("eat:BW-001")
    sim.command("drink:BW-001")
    assert a.needs == Needs(0, 40)
    assert a.inventory.weight == 2500
    a.inventory = Inventory(a.inventory.capacity)
    sim.command("drink:BW-001")
    sim.command("unpack:BW-001,ration")
    assert a.needs.thirst == 40 and a.inventory.weight == 0


def test_water_runs_out_before_food_and_resupply_stops_damage():
    sim = Preview()
    assert all(a.inventory.water == 3 and a.inventory.ration == 7 for a in sim.agents)
    for tick in range(1, 501):
        sim.advance()
        if tick in (160, 260, 360):
            expected = {160: 2, 260: 1, 360: 0}[tick]
            assert all(a.inventory.water == expected for a in sim.agents)
        if tick == 499:
            assert all(a.health.hp == 100 for a in sim.agents)
    assert all(
        a.inventory.water == 0 and a.inventory.ration == 6 and a.health.hp == 98
        for a in sim.agents
    )
    sim.command("pack:BW-001,water")
    sim.advance()
    assert sim.agents[0].needs.thirst == 50
    assert sim.agents[0].inventory.water == 0
    assert sim.agents[1].health.hp == 96
