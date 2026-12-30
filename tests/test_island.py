"""Regression checks for the whole island and a connected simulation."""

import numpy as np
import pytest
from fastapi.testclient import TestClient

from battle_world.api import app
from battle_world.landscape import BIOMES, CHUNK, SIZE, generate
from battle_world.navigation import DIAGONAL, can_step, route
from battle_world.preview import Preview
from battle_world.world import Position


def test_grid_chunks_climate_and_seed():
    first = generate(731)
    assert first.tiles.shape == (SIZE, SIZE, 6)
    assert set(np.unique(first.tiles[:, :, 0])) == set(range(len(BIOMES)))
    assert first.tiles[:, :, 3].max() <= 100
    assert first.chunk(15, 15).shape == (CHUNK, CHUNK, 6)
    assert np.shares_memory(first.chunk(0, 0), first.tiles)
    assert not first.tiles.flags.writeable
    with pytest.raises(IndexError):
        first.chunk(16, 0)
    assert generate(731) is first
    assert first.tiles.tobytes() == generate.__wrapped__(731).tiles.tobytes()
    assert first.tiles.tobytes() != generate(456).tiles.tobytes()


def test_astar_crosses_bridge():
    island = generate()
    a, b = Position(235, 256), Position(272, 256)
    path = route(island, a, b)
    assert len(path) == 37
    assert path[-1] == b
    assert all(island.walkable(p) for p in path)
    assert any(island.tiles[p.y, p.x, 4] == 7 for p in path)
    assert route(island, a, Position(253, 260)) is None
    assert route(island, a, Position(-1, 0)) is None
    assert route(island, a, b, [b]) is None
    detour = route(island, a, b, [Position(240, 256)])
    previous = [a, *detour[:-1]]
    distance = sum(
        DIAGONAL if p.x != q.x and p.y != q.y else 1
        for p, q in zip(previous, detour, strict=True)
    )
    assert distance == pytest.approx(35 + 2 * DIAGONAL)
    assert Position(240, 256) not in detour


@pytest.mark.parametrize("seed", [0, 731, 999999])
def test_patrol_collisions(seed):
    sim = Preview(seed)
    for _ in range(160):
        old = sim.positions.copy()
        sim.advance()
        assert len(set(sim.positions)) == 6
        for a, b in zip(old, sim.positions, strict=True):
            assert sim.land.walkable(b)
            assert a == b or can_step(sim.land, a, b, set(old) - {a})


def test_map_api_and_manual_route():
    with TestClient(app) as client:
        assert client.get("/api/map/731").content == generate().tiles.tobytes()
        assert client.get("/api/map/1000000").status_code == 400
        with client.websocket_connect("/ws?seed=731") as ws:
            first = ws.receive_json()
            assert first["seed"] == 731
            ws.send_text("toggle")
            assert not ws.receive_json()["running"]
            ws.send_text("goto:0,0,0")
            assert "No walkable" in ws.receive_json()["notice"]
            ws.send_text("goto:0,245,256")
            assert "1 step" in ws.receive_json()["notice"]
            ws.send_text("step")
            assert ws.receive_json()["agents"][0]["x"] == 245
            ws.send_text("clock")
            state = ws.receive_json()
            assert state["minutes"] == 841 and state["tick"] == 1
            ws.send_text("reset")
            assert ws.receive_json() == first


def test_wasteland_obstacles_and_bridge():
    land = generate(731)
    for x, y, kind in [(235, 277, 15), (249, 279, 16), (224, 264, 17), (242, 280, 18)]:
        assert land.tiles[y, x, 4] == kind
        assert not land.walkable(Position(x, y))
    assert np.all(land.tiles[256, 245:262, 4] == 7)
    assert all(land.walkable(Position(x, 256)) for x in range(245, 262))
