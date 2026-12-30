from dataclasses import FrozenInstanceError
from math import sqrt

import pytest

from battle_world.energy import Energy
from battle_world.inventory import Inventory
from battle_world.preview import Preview
from battle_world.skills import Skill, Skills
from battle_world.world import Position


@pytest.mark.parametrize("xp", [-1, 376, True, float("nan")])
def test_invalid_xp(xp):
    with pytest.raises(ValueError):
        Skill(xp)


def test_thresholds_and_maximum_bonuses():
    for level, xp in enumerate([0, 25, 75, 150, 250, 375]):
        assert Skill(xp).level == level
        if xp:
            assert Skill(xp - 0.001).level == level - 1
    skills = Skills().practice(1000, 10000)
    assert skills == skills.practice(1, 10000)
    assert skills.extra_capacity == 2500
    assert skills.snapshot()["savings"] == 15
    assert skills.navigation.snapshot()["next"] is None


def test_diagonal_credit_and_no_training_from_stationary_commands():
    sim = Preview()
    atlas = sim.agents[0]
    sim.command("pack:BW-001,water")
    sim.command("unpack:BW-001,water")
    sim.command("goto:BW-001,0,0")
    assert atlas.skills == Skills()
    sim.command("goto:BW-001,245,257")
    sim.advance()
    assert atlas.skills == Skills(Skill(1), Skill(0.325))
    sim.advance()
    assert atlas.skills.navigation.xp == pytest.approx(sqrt(2))
    assert atlas.skills.hauling.xp == pytest.approx(sqrt(2) * 0.325)
    before = atlas.skills
    sim.command("rest:BW-001")
    sim.advance()
    sim.command("sleep:BW-001")
    sim.advance()
    assert atlas.skills == before


def test_load_affects_hauling_only():
    sim = Preview()
    atlas, nova = sim.agents[:2]
    atlas.inventory = Inventory(17000)
    # Use a controlled heavy load to compare identical movement before fatigue.
    nova.inventory = Inventory(nova.inventory.capacity, ration=7, water=14)
    for _ in range(30):
        atlas.finish_movement(1)
        nova.finish_movement(1)
    assert atlas.skills.navigation == nova.skills.navigation
    assert atlas.skills.hauling == Skill()
    assert nova.skills.hauling.level == 1
    assert nova.inventory.capacity == 12500 and nova.inventory.weight == 8750
    assert atlas.inventory.capacity == 17000
    for _ in range(7):
        sim.command("pack:BW-002,water")
    assert nova.inventory.weight == 12250


def test_level_up_changes_eta_without_training_from_preview():
    sim = Preview()
    atlas = sim.agents[0]
    atlas.skills = Skills(navigation=Skill(24))
    atlas.energy = Energy(28.57)
    sim.command("goto:BW-001,247,256")
    assert "ETA 3 ticks" in sim.notice
    assert atlas.skills.navigation.xp == 24
    sim.advance()
    assert atlas.skills.navigation.level == 1
    assert atlas.energy.level == 26.77
    sim.advance()
    assert atlas.energy.level == 25.024
    sim.advance()
    assert atlas.position == Position(247, 256) and not atlas.manual


def test_skills_are_read_only_and_reset():
    sim = Preview()
    for _ in range(109):
        sim.advance()
    obs = sim.agents[0].observe(sim.tick, sim.minutes)
    assert obs.skills.hauling.level == 1 and obs.skills.navigation.level >= 1
    with pytest.raises(FrozenInstanceError):
        obs.skills.navigation.xp = 99
    sim.snapshot()["agents"][0]["skills"]["hauling"]["level"] = 5
    assert sim.agents[0].skills == obs.skills
    sim.command("reset")
    assert all(a.skills == Skills() for a in sim.agents)
    assert sim.agents[0].inventory.capacity == 17000
