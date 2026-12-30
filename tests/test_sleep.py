from dataclasses import FrozenInstanceError, replace

import pytest

from battle_world.controllers import TakeNap
from battle_world.energy import Energy
from battle_world.needs import Needs
from battle_world.preview import Preview
from battle_world.sleep import MAX_DEBT, Sleep
from battle_world.world import Position


def test_night_patrol_overlaps_sleep_and_survivors_wake():
    sim = Preview(731)
    # Isolate sleep decisions from dehydration over a full day.
    for agent in sim.agents:
        agent.inventory = replace(agent.inventory, water=14)
    slept, woke = set(), set()
    overlap = False
    for _ in range(1440):
        sim.advance()
        for a in sim.agents:
            if a.sleep.asleep:
                slept.add(a.name)
            elif a.name in slept:
                woke.add(a.name)
        if not 360 <= sim.minutes % 1440 < 1080:
            overlap |= any(a.sleep.asleep for a in sim.agents) and any(
                a.motion for a in sim.agents
            )
    assert overlap
    assert len(woke) == 6


def test_same_survivor_same_time_different_conditions():
    sim = Preview()
    atlas = sim.agents[0]
    view = sim.vision(atlas)
    assert len(view.contacts) == 2
    obs = replace(atlas.observe(840, 1320, vision=view), sleep=Sleep(840))
    sleeping = tuple(replace(c, status="sleeping") for c in view.contacts)
    decide = atlas.controller.decide
    assert isinstance(decide(obs), TakeNap)
    for changed in (
        replace(obs, vision=replace(view, contacts=sleeping)),
        replace(obs, sleep=Sleep(30)),
        replace(obs, needs=Needs(95, 90)),
    ):
        assert not isinstance(decide(changed), TakeNap)
    daylight = replace(obs, minutes=720)
    assert not isinstance(decide(daylight), TakeNap)
    assert isinstance(decide(replace(daylight, energy=Energy(20))), TakeNap)


def test_debt_is_bounded_without_imposing_bedtime():
    assert Sleep(MAX_DEBT).advance() == Sleep(MAX_DEBT)
    with pytest.raises(ValueError):
        Sleep(-1)
    with pytest.raises(ValueError):
        Sleep(MAX_DEBT + 1)


def test_rest_is_not_sleep_and_clock_does_not_add_debt():
    sim = Preview()
    atlas = sim.agents[0]
    atlas.energy = Energy(50)
    sim.command("rest:BW-001")
    sim.command("clock")
    assert atlas.sleep == Sleep()
    for _ in range(5):
        sim.command("step")
    assert atlas.energy == Energy() and atlas.sleep == Sleep(5)
    sim.command("sleep:BW-001")
    obs = atlas.observe(sim.tick, sim.minutes)
    with pytest.raises(FrozenInstanceError):
        obs.sleep.debt = 0
    sim.command("step")
    assert atlas.sleep == Sleep(3, True)
    assert sim.agents[1].sleep == Sleep(6)
    sim.command("wake:BW-001")
    assert atlas.sleep == Sleep(3)
    sim.command("reset")
    assert sim.agents[0].sleep == Sleep()


def test_nap_mid_diagonal_keeps_route_and_needs():
    sim = Preview()
    atlas = sim.agents[0]
    sim.command("goto:BW-001,240,252")
    sim.advance()
    reserved = atlas.reserved()
    atlas.sleep = Sleep(6)
    atlas.energy = Energy(60)
    sim.command("sleep:BW-001")
    for _ in range(3):
        sim.advance()
        assert atlas.progress == 1 and atlas.reserved() == reserved
        assert atlas.manual and not atlas.motion
    assert atlas.energy == Energy(90)
    assert atlas.needs == Needs(1, 2)
    for _ in range(5):
        sim.advance()
    assert atlas.position == Position(240, 252)


def test_queue_during_sleep_includes_remaining_nap_in_eta():
    sim = Preview()
    sim.minutes = 1319
    atlas = sim.agents[0]
    atlas.sleep = Sleep(719, True)
    sim.command("goto:BW-001,245,256")
    assert "ETA 361 ticks" in sim.notice
    for _ in range(360):
        sim.advance()
    assert atlas.position == atlas.home
    sim.advance()
    assert atlas.position == Position(245, 256)


def test_damage_interrupts_sleep():
    sim = Preview()
    atlas = sim.agents[0]
    atlas.sleep = Sleep(80, True)
    sim.command("injure:BW-001")
    assert atlas.sleep == Sleep(80)
    sim.command("toggle-supply")
    sim.command("sleep:BW-001")
    atlas.needs = Needs(0, 100)
    sim.advance()
    assert not atlas.sleep.asleep and atlas.health.hp == 73
    sim.command("sleep:BW-001")
    assert not atlas.sleep.asleep
