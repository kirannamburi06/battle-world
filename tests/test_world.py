import pytest

from battle_world.preview import Preview
from battle_world.world import WORLD, Position, World


def test_axes_and_edges():
    world = World(5, 3)
    origin = world.position(0, 0)
    assert world.move(origin, 4, 2) == Position(4, 2)
    assert world.move(Position(4, 2), -4, -2) == origin
    assert WORLD.position(511, 511) == Position(511, 511)


@pytest.mark.parametrize("x,y", [(-1, 0), (0, -1), (512, 0), (0, 512)])
def test_reject_crossing_boundary(x, y):
    with pytest.raises(ValueError):
        WORLD.move(Position(0, 0), x, y)


@pytest.mark.parametrize("value", [True, 1.2, "2"])
def test_integer_coordinates(value):
    with pytest.raises(TypeError):
        WORLD.position(value, 1)


def test_empty_world():
    with pytest.raises(ValueError):
        World(0, 10)


def test_full_patrol_cycle():
    simulation = Preview()
    for tick in range(48):
        simulation.tick = tick
        snapshot = simulation.snapshot()
        assert snapshot["world"] == {"width": 512, "height": 512}
        for agent in snapshot["agents"]:
            assert WORLD.contains(Position(agent["x"], agent["y"]))
