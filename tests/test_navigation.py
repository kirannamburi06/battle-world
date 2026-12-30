"""Phase 1.16 navigation checks on small controlled sections of the world."""

from dataclasses import replace
from heapq import heappop, heappush
from math import hypot
from random import Random

import pytest

from battle_world.landscape import SIZE, generate
from battle_world.navigation import DIAGONAL, can_step, octile, route, smooth_path
from battle_world.preview import Preview
from battle_world.world import Position as P


def arena(blocks=()):
    walls = bytearray([1]) * (SIZE * SIZE)
    for y in range(12):
        for x in range(12):
            walls[y * SIZE + x] = int(P(x, y) in blocks)
    return replace(generate(), walls=bytes(walls))


def distance(start, path):
    return sum(
        hypot(a.x - b.x, a.y - b.y) for a, b in zip([start, *path], path, strict=False)
    )


def test_eight_directions_and_no_wrapping():
    land = arena()
    origin = P(5, 5)
    for x in (-1, 0, 1):
        for y in (-1, 0, 1):
            goal = P(5 + x, 5 + y)
            assert route(land, origin, goal) == ([goal] if x or y else [])
    assert route(land, P(0, 0), P(-1, 1)) is None
    assert octile(5, 3) == pytest.approx(2 + 3 * DIAGONAL)


@pytest.mark.parametrize("flank", [P(1, 0), P(0, 1)])
def test_one_blocked_flank_prevents_corner_cutting(flank):
    a, b = P(0, 0), P(1, 1)
    assert len(route(arena([flank]), a, b)) == 2
    assert len(route(arena(), a, b, [flank])) == 2
    assert route(arena([P(1, 0)]), a, b, [P(0, 1)]) is None


def test_smoothing_tracks_the_line_and_preserves_detours():
    a, b = P(0, 0), P(10, 4)
    bent = [P(i, min(i, 4)) for i in range(1, 11)]
    direct = smooth_path(arena(), a, bent)
    assert all(abs(p.y - p.x * 0.4) <= 0.5 for p in direct)
    assert direct[-1] == b
    assert distance(a, direct) == pytest.approx(distance(a, bent))
    blocked = P(5, 2)
    detour = smooth_path(arena(), a, bent, [blocked])
    assert blocked not in detour and detour[-1] == b


def test_partial_diagonal_and_midstep_redirect():
    sim = Preview()
    sim.land = arena()
    for agent, point in zip(
        sim.agents, [P(1, 1)] + [P(i, 11) for i in range(5)], strict=True
    ):
        agent.position = agent.home = point
    for i in range(1, 6):
        sim.agents[i].path.append(P(i, 10))
    sim.command("goto:0,4,4")
    sim.advance()
    assert sim.positions[0] == P(1, 1)
    assert sim.agents[0].progress == pytest.approx(1)
    assert sim.agents[0].motion[-1]["x"] == pytest.approx(1 + 1 / DIAGONAL)
    sim.command("goto:0,3,2")
    sim.advance()
    assert sim.positions[0] == P(2, 2)
    assert sim.agents[0].progress == pytest.approx(2 - DIAGONAL)
    sim.advance()
    assert sim.positions[0] == P(3, 2) and sim.agents[0].progress == 0


def test_crossing_edges_are_reserved():
    sim = Preview()
    sim.land = arena()
    for agent, point in zip(
        sim.agents,
        [P(2, 2), P(4, 3), P(1, 10), P(3, 10), P(5, 10), P(7, 10)],
        strict=True,
    ):
        agent.position = agent.home = point
    sim.agents[0].path.append(P(3, 3))
    sim.agents[1].path.append(P(3, 3))
    sim.advance()
    assert sim.agents[0].progress > 0 and sim.positions[1] == P(4, 3)
    sim.command("goto:1,3,2")
    assert "No walkable" in sim.notice
    sim.advance()
    assert sim.positions[0] == P(3, 3)
    assert sim.positions[1] != P(3, 3)


def reference_cost(blocked):
    # Dijkstra with no heuristic, using coordinate pairs instead of flat indices.
    queue = [(0, 0, 0)]
    visited = set()
    while queue:
        cost, x, y = heappop(queue)
        if (x, y) == (11, 11):
            return cost
        if (x, y) in visited:
            continue
        visited.add((x, y))
        for u in range(max(x - 1, 0), min(12, x + 2)):
            for v in range(max(y - 1, 0), min(12, y + 2)):
                if (u, v) in visited or any(
                    p in blocked for p in (P(u, v), P(x, v), P(u, y))
                ):
                    continue
                heappush(queue, (cost + hypot(u - x, v - y), u, v))
    return None


def test_smoothed_routes_match_reference_costs():
    rng = Random(731)
    a, b = P(0, 0), P(11, 11)
    for _ in range(32):
        blocks = {
            P(x, y) for y in range(12) for x in range(12) if rng.random() < 0.21
        } - {a, b}
        land = arena(blocks)
        path = route(land, a, b)
        expected = reference_cost(blocks)
        if expected is None:
            assert path is None
        else:
            assert path[-1] == b
            assert distance(a, path) == pytest.approx(expected)
            for source, dest in zip([a, *path], path, strict=False):
                assert can_step(land, source, dest)


def test_pinefall_diagonal_time_and_distance():
    sim = Preview(731)
    sim.command("goto:0,240,252")
    assert "4 steps · 5.66 units · ETA 6 ticks" in sim.notice
    previous = (244, 256)
    for tick in range(1, 7):
        sim.advance()
        current = sim.agents[0].motion[-1]
        x, y = current["x"], current["y"]
        assert hypot(x - previous[0], y - previous[1]) == pytest.approx(
            min(1, 4 * DIAGONAL - (tick - 1))
        )
        assert (sim.agents[0].manual) == (tick < 6)
        previous = x, y
    assert sim.positions[0] == P(240, 252)
