"""One independent preview per browser tab."""

import asyncio
from pathlib import Path

from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.staticfiles import StaticFiles

from .preview import Preview

app = FastAPI(title="Battle World")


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
