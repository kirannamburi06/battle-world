# Battle World

A local simulation for studying how six autonomous agents cooperate and compete
for survival in a wasteland.

[Project roadmap](ROADMAP.md) · [Changelog](CHANGELOG.md)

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

## Phase 1 — Explore the island

Each browser tab runs an independent preview. Refreshing starts the default
seed (731). Enter an integer from 0 through 999999 and press **Generate** to
start fresh. The same seed recreates the same island with this generator version.
Restart keeps the selected seed. Neither option saves progress.

| Control | Effect |
| --- | --- |
| Drag or WASD | Pan relative to the current camera angle |
| Wheel or + and − | Zoom |
| Curved map arrows | Orbit the camera |
| Fit map | Return to the starting view |
| World map | Expand the minimap. Select a settlement or click anywhere to jump |
| Survivor card | Select and follow a survivor |
| Name above a survivor | Select without changing zoom |
| Click terrain | Inspect the ground or water beneath the scenery |
| Send | Request a route for the selected survivor. Resume playback if paused |
| +6h | Shift lighting and the clock six hours without simulating missed turns |

**Try this experiment.** Pause, select Atlas, and choose a grass tile across
the river. Send Atlas, then step one tick at a time. He can only cross on a
bridge. A blocked destination disables Send. A disconnected destination
returns a message. After arrival the scripted patrol resumes.

## How it works

1. **Grid and chunks.** The northwest corner is (0, 0). East adds to x and
   south adds to y. The opposite corner is (511, 511). Each of the 256 chunks
   covers 32 × 32 cells. Python exposes read-only array slices without copying.
2. **Terrain.** `src/battle_world/landscape.py` blends seeded random fields
   with a ridge, volcanic cone and coastline. Temperature depends on latitude
   and elevation. Moisture and temperature drive biome choices. A designed
   river corridor, roads and named settlements keep the island navigable.
   Elevation is a relative height. Climate values are illustrative.
3. **Transport.** GET `/api/map/{seed}` supplies 1,572,864 bytes once per
   session. Row-major cells contain six unsigned bytes in order of biome ID,
   elevation, temperature (°C), moisture (%), feature ID and blocked flag.
   The WebSocket supplies the names, locations, clock and survivor updates.
4. **Rendering.** `frontend/src/island.ts` builds 256 terrain meshes and
   batches repeated props by shape and region. Three.js skips distant chunks
   and meshes outside the camera view. The browser holds the whole island in
   memory. This is a bounded island without network streaming. One grid step
   equals 0.125 scene units. Grid y maps to scene z, leaving scene y for height.
5. **Navigation.** `navigation.py` uses eight-way A* and octile distance.
   A tick grants one unit of travel. An axial step costs 1 and a diagonal costs
   √2. A survivor can finish a step and start another in the same tick.
   Both side tiles of a diagonal must be free. Water, peaks, buildings, solid
   props and other survivors can block a route. Bridges allow river crossings.
   A redirect finishes any step already in progress. Arrival estimates assume
   the route stays clear. Climate and radiation do not yet damage survivors.
   The engine checks each step after straightening a route. The viewer rounds
   bends within a shared tile and rotates the model along the shorter arc.
6. **Time.** `terrain.ts` varies light direction, sky, fog and brightness
   over a 24-hour cycle. Real AI, persistent history and survival stats are
   later phases.

Run `uv run pytest -q` for generator, pathfinding and WebSocket checks.
With the built server running on port 8000, run `npm.cmd test` inside
`frontend` to exercise Edge at desktop and mobile widths.


## Phase 2.1 · How a survivor chooses a destination

Select a survivor, pause and send them to another walkable tile. The card
switches from **Patrol** to **Manual** and shows the destination. Resume or
step until arrival. The next time the survivor needs a route, patrol resumes.

- [Agent](src/battle_world/agent.py) keeps one survivor's state together.
- [Controller](src/battle_world/controllers.py) defines `decide(observation)`.
  The observation contains the survivor's name, last position, home, tick and
  simulated minutes. The controller proposes `MoveTo(destination)` or `Wait()`.
- [Preview](src/battle_world/preview.py) asks for a decision when the route is
  empty. It checks the proposal against the map and reservations before moving.
  A manual order goes through the same routing checks.

To experiment with a different controller in Python, pass
`controller_factory(name, rng)` to `Preview`. The factory returns one controller
per survivor and runs again on reset. See the [controller tests](tests/test_agents.py)
for a survivor that waits while the others patrol. The dashboard still uses
scripted patrols. Learning policies, personalities and vision are later milestones.
