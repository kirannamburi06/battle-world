from dataclasses import FrozenInstanceError
from math import sqrt

import pytest

from battle_world.energy import Energy
from battle_world.preview import Preview
from battle_world.world import Position


@pytest.mark.parametrize("level", [-1, 101, True, float("nan")])
def test_bounds(level):
    with pytest.raises(ValueError):
        Energy(level)


def test_endurance_and_distance():
    assert Energy().advance(1, 8).level == 98.2
    assert Energy().advance(1, 5).level == 97.75
    assert Energy(25).speed == 0.5
    assert Energy(25.01).speed == 1
    assert Energy(50).advance(0, 5).level == 52
    sim = Preview()
    sim.command("goto:BW-001,245,257")
    sim.advance()
    sim.advance()
    assert sim.agents[0].energy.level == pytest.approx(100 - sqrt(2) * 1.8)


def test_auto_rest_mid_diagonal_matches_eta_and_preserves_route():
    sim = Preview()
    atlas = sim.agents[0]
    atlas.energy = Energy(0.5)
    sim.command("goto:BW-001,240,252")
    assert "ETA 17 ticks" in sim.notice
    sim.advance()
    assert atlas.progress == 0.5 and atlas.energy == Energy(0, True)
    reserved = atlas.reserved()
    for tick in range(1, 11):
        sim.advance()
        assert atlas.progress == 0.5 and atlas.reserved() == reserved
        assert not atlas.motion and atlas.manual
        assert atlas.energy.level == tick * 10
    for _ in range(5):
        sim.advance()
        assert atlas.manual
    sim.advance()
    assert atlas.position == Position(240, 252) and not atlas.manual


def test_rest_keeps_survival_running_and_reset_clears_fatigue():
    sim = Preview()
    atlas = sim.agents[0]
    atlas.energy = Energy(40)
    sim.command("rest:BW-001")
    sim.command("clock")
    sim.command("4")
    obs = atlas.observe(0, sim.minutes)
    with pytest.raises(FrozenInstanceError):
        obs.energy.level = 100
    assert obs.energy == Energy(40, True)
    assert not sim.agents[1].energy.resting
    sim.command("goto:BW-001,245,256")
    assert "ETA 7 ticks" in sim.notice
    for _ in range(6):
        sim.command("step")
        assert atlas.position == atlas.home
    assert atlas.needs.thirst == 3 and atlas.energy == Energy()
    sim.advance()
    assert atlas.position == Position(245, 256)
    sim.command("reset")
    assert all(a.energy == Energy() for a in sim.agents)


def test_incapacitation_takes_priority_over_rest():
    sim = Preview()
    atlas = sim.agents[0]
    atlas.energy = Energy(60, True)
    sim.command("goto:BW-001,245,256")
    for _ in range(4):
        sim.command("injure:BW-001")
    assert atlas.snapshot()["task"] == "Incapacitated"
    for _ in range(7):
        sim.advance()
        assert atlas.position == atlas.home
    assert atlas.energy == Energy()
    sim.advance()
    assert atlas.position == Position(245, 256)
