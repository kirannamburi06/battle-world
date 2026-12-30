from dataclasses import FrozenInstanceError

import pytest

from battle_world.controllers import MoveTo, PatrolController, Wait
from battle_world.preview import Preview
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
    sim.advance()
    assert atlas.position == atlas.home
    assert atlas.controller.seen == [atlas.observe(1, 481)]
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
