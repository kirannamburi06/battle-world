from dataclasses import FrozenInstanceError

import pytest

from battle_world.health import Health
from battle_world.preview import Preview
from battle_world.world import Position


@pytest.mark.parametrize("value", [-1, True, 1.5, "10"])
def test_invalid_damage(value):
    with pytest.raises(ValueError):
        Health().damage(value)


def test_health_bounds_and_repeat_hits():
    with pytest.raises(ValueError):
        Health(101)
    assert Health(99).advance() == Health()
    assert Health().damage(999) == Health(0, 3)
    hurt = Health().damage(20).advance()
    assert hurt.damage(0) == hurt
    assert hurt.damage(10) == Health(70, 3)


def test_only_ticks_heal_and_reset_restores_all():
    sim = Preview()
    sim.command("toggle")
    sim.command("injure:BW-002")
    nova = sim.agents[1]
    observed = nova.observe(sim.tick, sim.minutes)
    with pytest.raises(FrozenInstanceError):
        observed.health.hp = 100
    sim.snapshot()["agents"][1]["health"]["hp"] = 99
    sim.command("clock")
    sim.command("4")
    assert nova.health == Health(75, 3)
    assert sim.agents[0].health == Health()
    for expected in [75, 75, 75, 80, 85, 90, 95, 100, 100]:
        sim.command("step")
        assert nova.health.hp == expected
    assert observed.health.hp == 75
    sim.command("injure:BW-999")
    assert all(a.health == Health() for a in sim.agents)
    sim.command("injure:BW-002")
    sim.command("reset")
    assert sim.agents[1].health == Health()


def test_incapacitation_preserves_diagonal_route():
    sim = Preview()
    atlas = sim.agents[0]
    sim.command("goto:BW-001,240,252")
    sim.advance()
    assert atlas.progress > 0
    reserved = atlas.reserved()
    for _ in range(4):
        sim.command("injure:BW-001")
    assert atlas.health.hp == 0
    assert atlas.snapshot()["task"] == "Incapacitated"
    sim.command("goto:BW-001,245,256")
    assert "incapacitated" in sim.notice
    for _ in range(7):
        sim.advance()
        assert not atlas.motion and atlas.reserved() == reserved
        assert atlas.manual and atlas.path[-1] == Position(240, 252)
    sim.advance()
    assert atlas.health.hp == 25 and atlas.motion
    for _ in range(4):
        sim.advance()
    assert atlas.position == Position(240, 252)
    assert not atlas.manual
