# Battle World

A local simulation for studying how six autonomous agents cooperate and compete
for survival in a wasteland.

## Development

Install uv and run these commands from the project root using PowerShell.

```powershell
uv sync --locked
uv run pytest
uv run ruff check .
uv run ruff format --check .
```

The first command creates or updates the local Python 3.12 environment using
the versions in `uv.lock`. Each subsequent command uses that environment
automatically. To apply formatting changes, run `uv run ruff format .`.

## Project layout

- `src/battle_world/` contains the Python package.
- `tests/` contains automated tests. The first test checks package imports.
- `pyproject.toml` defines the project, dependencies and tool settings.
- `.python-version` selects Python 3.12 for local development.
- `.venv/` holds local packages and stays out of Git.

## Phase 0.8 preview

On this configured Windows machine double-click Start Battle World.cmd and
visit http://127.0.0.1:8000. Keep the terminal open. Ctrl+C stops the server.

To rebuild on a new machine or after source changes, run the following
from the repository root with Python 3.12, uv and Node 24 installed.

```powershell
uv sync --locked
cd frontend
npm.cmd ci
npm.cmd run build
cd ..
uv run uvicorn battle_world.api:app --port 8000
```

For live frontend edits leave that API running and run `npm.cmd run dev`
inside frontend in another terminal. Open the URL Vite prints. Its proxy
forwards /ws to Python. To test the built dashboard with Edge, run
`npm.cmd test` inside frontend with the server running on port 8000.

Each tab has its own temporary preview. A tick advances the clock by a minute.
The server sends six scripted positions over /ws. React moves the markers and
shows the last three events. Three.js draws Pinefall Valley with WebGL 2.
Select a name label or survivor card. Zoom in to drag the map. Use the curved arrows to orbit and Fit map to restore the original camera. Step advances
one tick and pauses. Refreshing or reconnecting starts a fresh preview.
The terrain is decorative. Collision rules, autonomous decisions and persistent
history are future work.


## Phase 1.1 · World coordinates

The grid has 512 columns and 512 rows. Position (0, 0) is northwest.
Moving east adds to x and moving south adds to y, even when the camera turns.
The last valid position is (511, 511). One step equals one grid unit.

- `src/battle_world/world.py` checks positions and moves.
- `preview.py` uses those rules for scripted patrols. The API sends the
  dimensions and positions over the WebSocket.
- `frontend/src/coordinates.ts` maps the grid onto the Three.js ground plane.
  One grid unit spans 0.125 scene units. The vertical axis is visual elevation.

Click or tap the ground to mark a location. The marker stays at the same
world position as the view rotates. Picking uses the ground or water surface
beneath scenery. Decorative scenery can extend beyond the valid grid.
The grid defines coordinates only. Tile data and chunks come in phase 1.2.
