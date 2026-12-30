from dataclasses import FrozenInstanceError

import pytest

from battle_world.health import Health
from battle_world.needs import Needs
from battle_world.preview import Preview


@pytest.mark.parametrize("score", [-1, 101, True, 0.5])
def test_invalid_needs(score):
    with pytest.raises(ValueError):
        Needs(score, 0)
    with pytest.raises(ValueError):
        Needs(0, score)


def test_simulation_time_and_independent_supplies():
    sim = Preview()
    sim.command("toggle")
    sim.command("clock")
    sim.command("4")
    atlas, nova = sim.agents[:2]
    assert atlas.needs == Needs()
    for _ in range(8):
        sim.command("step")
    obs = atlas.observe(sim.tick, sim.minutes)
    assert obs.needs == Needs(2, 4)
    with pytest.raises(FrozenInstanceError):
        obs.needs.thirst = 1
    sim.snapshot()["agents"][0]["needs"]["hunger"] = 0
    sim.command("drink:BW-999")
    assert atlas.needs == obs.needs
    sim.command("drink:BW-001")
    assert atlas.needs == Needs(2, 0)
    sim.command("eat:BW-001")
    assert atlas.needs == Needs()
    assert nova.needs == obs.needs == Needs(2, 4)


def test_auto_supplies_and_reset():
    sim = Preview()
    for _ in range(320):
        sim.advance()
    assert all(a.needs == Needs(30, 60) and a.health == Health() for a in sim.agents)
    sim.command("toggle-supply")
    assert not sim.snapshot()["auto_supply"]
    sim.command("reset")
    assert sim.auto_supply and all(a.needs == Needs() for a in sim.agents)


def test_unsupplied_survivor_can_be_rescued():
    sim = Preview()
    sim.command("toggle-supply")
    atlas = sim.agents[0]
    for _ in range(199):
        sim.advance()
    assert atlas.needs == Needs(49, 99) and atlas.health == Health()
    sim.advance()
    assert atlas.needs == Needs(50, 100) and atlas.health.hp == 98
    for _ in range(49):
        sim.advance()
    assert atlas.health.hp == 0
    sim.command("drink:BW-001")
    assert atlas.needs.thirst == 50
    for _ in range(8):
        sim.advance()
    assert atlas.health.hp == 25 and not atlas.health.incapacitated
    assert sim.agents[1].health.hp == 0


def test_combined_damage_and_resupply():
    sim = Preview()
    sim.command("toggle-supply")
    atlas = sim.agents[0]
    atlas.needs = Needs(100, 100)
    sim.advance()
    assert atlas.health.hp == 97 and atlas.needs == Needs(100, 100)
    sim.command("drink:BW-001")
    sim.advance()
    assert atlas.health.hp == 96
    sim.command("toggle-supply")
    sim.advance()
    assert atlas.needs == Needs(50, 51) and atlas.health.hp == 96
