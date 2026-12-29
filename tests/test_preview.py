from fastapi.testclient import TestClient

from battle_world.api import app


def test_preview_controls():
    with TestClient(app).websocket_connect("/ws") as socket:
        start = socket.receive_json()
        assert len(start["agents"]) == 6
        socket.send_text("toggle")
        assert not socket.receive_json()["running"]
        socket.send_text("step")
        frame = socket.receive_json()
        assert frame["tick"] == 1
        assert frame["agents"] != start["agents"]
        socket.send_text("4")
        assert socket.receive_json()["speed"] == 4
        socket.send_text("reset")
        assert socket.receive_json() == start
