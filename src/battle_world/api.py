"""One independent preview per browser tab."""

import asyncio
from pathlib import Path

from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.staticfiles import StaticFiles

app = FastAPI(title="Battle World")
ROUTES = [
    ("Atlas", 208, 168, "Surveying the outpost"),
    ("Nova", 116, 98, "Scouting the ridge"),
    ("Echo", 364, 98, "Checking the ruins"),
    ("Raven", 99, 221, "Searching for supplies"),
    ("Orion", 324, 231, "Patrolling the crossing"),
    ("Sage", 398, 164, "Mapping the valley"),
]


class Preview:
    def __init__(self):
        self.tick = 0
        self.speed = 1
        self.running = True

    def command(self, action):
        if action == "toggle":
            self.running = not self.running
        elif action == "step":
            self.running = False
            self.tick += 1
        elif action in ("1", "2", "4"):
            self.speed = int(action)
        elif action == "reset":
            self.__init__()

    def snapshot(self):
        agents = []
        for i, (name, x, y, task) in enumerate(ROUTES):
            phase = (self.tick + i * 7) % 48
            agents.append(
                dict(
                    name=name,
                    x=x + 12 - abs(phase - 24),
                    y=y + 6 - abs((phase + 12) % 48 - 24) // 2,
                    task=task,
                )
            )
        return dict(
            tick=self.tick, running=self.running, speed=self.speed, agents=agents
        )


@app.websocket("/ws")
async def stream(socket: WebSocket):
    await socket.accept()
    world = Preview()
    try:
        while True:
            await socket.send_json(world.snapshot())
            try:
                timeout = 1 / world.speed if world.running else None
                action = await asyncio.wait_for(socket.receive_text(), timeout)
                world.command(action)
            except TimeoutError:
                world.tick += 1
    except WebSocketDisconnect:
        return


build = Path(__file__).resolve().parents[2] / "frontend" / "dist"
if build.exists():
    app.mount("/", StaticFiles(directory=build, html=True), name="dashboard")
