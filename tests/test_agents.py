from dataclasses import FrozenInstanceError, replace
from random import Random

import pytest

from battle_world.controllers import MoveTo, PatrolController, Wait
from battle_world.preview import Preview
from battle_world.profiles import Personality, PhysicalAttributes
from battle_world.world import Position


class FixedController:
    label = "Test"

    def __init__(self, action):
        self.action = action
        self.seen = []

    def decide(self, observation):
        self.seen.append(observation)
        return self.action


def test_immutable_observations_and_independent_state():
    sim = Preview()
    a, b = sim.agents[:2]
    observation = a.observe(0, 480)
    with pytest.raises(FrozenInstanceError):
        observation.position = Position(0, 0)
    with pytest.raises(FrozenInstanceError):
        observation.position.x = 1
    sim.command("goto:0,245,256")
    assert a.path and not b.path
    sim.advance()
    assert observation.position == Position(244, 256)
    assert a.position == Position(245, 256)
    sim.snapshot()["agents"][0]["motion"].clear()
    assert a.motion and a.motion is not b.motion


def test_custom_controller_and_reset():
    def factory(name, rng):
        if name == "Atlas":
            return FixedController(Wait())
        return PatrolController(rng)

    sim = Preview(controller_factory=factory)
    atlas = sim.agents[0]
    initial_view = sim.vision(atlas)
    sim.advance()
    assert atlas.position == atlas.home
    assert atlas.controller.seen == [atlas.observe(1, 481, vision=initial_view)]
    assert isinstance(sim.agents[1].controller, PatrolController)
    sim.command("goto:0,246,256")
    frame = sim.snapshot()["agents"][0]
    assert frame["controller"] == "Manual"
    assert frame["destination"] == {"x": 246, "y": 256}
    sim.advance()
    sim.advance()
    assert len(atlas.controller.seen) == 1
    assert sim.snapshot()["agents"][0]["controller"] == "Test"
    sim.advance()
    assert len(atlas.controller.seen) == 2
    assert atlas.position == Position(246, 256)
    sim.command("reset")
    assert sim.agents[0].controller.seen == []
    assert sim.agents[0].position == atlas.home


@pytest.mark.parametrize("goal", [Position(-1, 0), Position(0, 0), Position(227, 246)])
def test_controller_cannot_bypass_bounds_terrain_or_other_survivors(goal):
    sim = Preview()
    atlas = sim.agents[0]
    atlas.controller = FixedController(MoveTo(goal))
    sim.advance()
    assert not atlas.path and atlas.position == atlas.home


def test_move_proposal_uses_normal_navigation():
    sim = Preview()
    atlas = sim.agents[0]
    atlas.controller = FixedController(MoveTo(Position(240, 252)))
    for _ in range(6):
        sim.advance()
    assert len(atlas.controller.seen) == 1
    assert atlas.position == Position(240, 252)
    assert not atlas.manual


def test_profiles_survive_reset_and_world_changes():
    sim = Preview(731)
    profiles = [a.profile for a in sim.agents]
    assert len({p.id for p in profiles}) == len({p.personality for p in profiles}) == 6
    assert profiles == [a.profile for a in Preview(42).agents]
    with pytest.raises(FrozenInstanceError):
        sim.agents[0].observe(0, 480).profile.personality.caution = 10
    sim.snapshot()["agents"][0]["personality"]["caution"] = 0
    frames = []
    for _ in range(30):
        sim.advance()
        frames.append(sim.snapshot())
    sim.command("reset")
    assert profiles == [a.profile for a in sim.agents]
    for expected in frames:
        sim.advance()
        assert sim.snapshot() == expected


@pytest.mark.parametrize("score", [0, 11, True, 2.5])
def test_invalid_traits(score):
    with pytest.raises(ValueError):
        Personality(score, 5)
    with pytest.raises(ValueError):
        Personality(5, score)


def test_id_order_survives_reordering_and_rename():
    sim = Preview()
    atlas = sim.agents[0]
    atlas.profile = replace(atlas.profile, name="Renamed")
    sim.agents.reverse()
    sim.command("goto:BW-999,245,256")
    assert not any(a.manual for a in sim.agents)
    sim.command("goto:BW-001,245,256")
    assert atlas.manual and not sim.agents[0].manual


def test_independent_patrol_streams():
    a, b = Preview(), Preview()
    a.agents[0].controller.decide(a.agents[0].observe(1, 481))
    for _ in range(20):
        left, right = a.agents[1], b.agents[1]
        assert left.controller.decide(left.observe(1, 481)) == right.controller.decide(
            right.observe(1, 481)
        )


def test_traits_change_proposals_for_same_draws():
    obs = Preview().agents[0].observe(1, 481)

    def proposals(curiosity, caution):
        controller = PatrolController(Random(731))
        profile = replace(obs.profile, personality=Personality(curiosity, caution))
        return [controller.decide(replace(obs, profile=profile)) for _ in range(100)]

    def reach(actions):
        return max(
            max(abs(a.destination.x - obs.home.x), abs(a.destination.y - obs.home.y))
            for a in actions
            if isinstance(a, MoveTo)
        )

    assert reach(proposals(1, 1)) == 3
    assert reach(proposals(10, 1)) == 12
    assert proposals(5, 10).count(Wait()) > proposals(5, 1).count(Wait())


@pytest.mark.parametrize("field", ["strength", "agility", "endurance"])
@pytest.mark.parametrize("bad", [0, 11, True, 5.5, "7"])
def test_physical_score_bounds(field, bad):
    base = PhysicalAttributes(1, 5, 10)
    with pytest.raises(ValueError):
        replace(base, **{field: bad})


def test_physical_profiles_in_observations_and_snapshots():
    sim = Preview()
    assert len({a.profile.physical for a in sim.agents}) == 6
    atlas = sim.agents[0]
    observed = atlas.observe(0, 480).profile.physical
    assert observed == PhysicalAttributes(9, 4, 8)
    with pytest.raises(FrozenInstanceError):
        observed.agility = 1
    frame = atlas.snapshot()["physical"]
    assert frame == {"strength": 9, "agility": 4, "endurance": 8}
    frame["strength"] = 1
    assert atlas.profile.physical.strength == 9


def test_endurance_changes_energy_before_it_changes_speed():
    original, modified = Preview(), Preview()
    agent = modified.agents[0]
    agent.profile = replace(agent.profile, physical=PhysicalAttributes(1, 10, 1))
    for sim in (original, modified):
        sim.command("goto:BW-001,240,252")
    assert original.notice == modified.notice
    for _ in range(30):
        original.advance()
        modified.advance()
        assert original.positions == modified.positions
        assert original.agents[0].motion == agent.motion
    assert original.agents[0].energy.level > agent.energy.level
