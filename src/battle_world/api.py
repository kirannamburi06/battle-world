"""One independent preview per browser tab."""

import asyncio
from pathlib import Path

from fastapi import FastAPI, Response, WebSocket, WebSocketDisconnect
from fastapi.staticfiles import StaticFiles

from .demo import Survival
from .landscape import DEFAULT_SEED, generate
from .preview import Preview

app = FastAPI(title="Battle World")


@app.get("/api/map/{seed}")
def terrain(seed: int):
    if not 0 <= seed <= 999999:
        return Response(status_code=400)
    return Response(
        generate(seed).tiles.tobytes(), media_type="application/octet-stream"
    )


@app.websocket("/ws")
async def stream(
    socket: WebSocket,
    seed: int = DEFAULT_SEED,
    rescue: bool = False,
    survival: str = "",
):
    await socket.accept()
    if not 0 <= seed <= 999999:
        await socket.close(code=1008)
        return
    if survival:
        if survival not in ("Rules", "Random", "LLM") or seed != DEFAULT_SEED or rescue:
            await socket.close(code=1008)
            return
        world = await asyncio.to_thread(Survival, survival)
    else:
        world = await asyncio.to_thread(Preview, seed, relaxed=not rescue)
    if rescue and seed == DEFAULT_SEED:
        world.rescue_trial()
    clock = asyncio.get_running_loop().time
    due = clock() + 1 / world.speed
    try:
        while True:
            await socket.send_json(world.snapshot() | world.metadata())
            try:
                timeout = max(0, due - clock()) if world.running else None
                previous = (world.running, world.speed)
                action = await asyncio.wait_for(socket.receive_text(), timeout)
                if action.startswith("goto:") or survival == "LLM":
                    await asyncio.to_thread(world.command, action)
                else:
                    world.command(action)
                if previous != (world.running, world.speed) or action == "reset":
                    due = clock() + 1 / world.speed
            except TimeoutError:
                if survival == "LLM":
                    await asyncio.to_thread(world.advance)
                else:
                    world.advance()
                due = clock() + 1 / world.speed
    except WebSocketDisconnect:
        return
    finally:
        world.close()


build = Path(__file__).resolve().parents[2] / "frontend" / "dist"
if build.exists():
    app.mount("/", StaticFiles(directory=build, html=True), name="dashboard")
