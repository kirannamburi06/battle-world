# Battle World

A local simulation for studying how six autonomous agents cooperate and compete
for survival in a wasteland.

[MVP roadmap](MVP_ROADMAP.md) · [Full roadmap](ROADMAP.md) · [Changelog](CHANGELOG.md)

## Try Last Water in under a minute

Start the local app using the [setup instructions](#phase-08-preview).
Open [Rules](http://127.0.0.1:8000/?survival=Rules) and click **Start trial**.
The challenge runs for 90 simulated minutes at 4× by default, about 23 seconds
plus rendering time. Select a survivor to follow, use the eye to highlight
their sight and check the field log for decisions. Then switch to
[Random](http://127.0.0.1:8000/?survival=Random) for the same starting state.

![Last Water survival trial](docs/last-water.png)

Atlas starts down with 18 HP. Nova has the only bottle. Four hungry,
thirsty survivors must find freshwater and food. Twelve gold crates each
contain a single ration. Agents see local resources, propose actions and
travel using eight-way A*. Python checks visibility, distance, stock and
capacity. FastAPI streams each tick over WebSockets to React and Three.js.

| Seed 731 · tick 90 | Alive | Group HP | River drinks | Rations collected | Aid given |
| --- | ---: | ---: | ---: | ---: | ---: |
| Rules | 6/6 | 600/600 | 7 | 4 | 1 |
| Random | 2/6 | 157/600 | 3 | 0 | 0 |

These are two deterministic runs of one deliberately difficult scenario.
They demonstrate mechanics and cannot establish general policy performance.
Run `uv run python -m battle_world.demo` from the project root for both
summaries and event histories without a browser.

**Scope.** The challenge disables player interventions and automatic
supplies. At zero HP death is permanent until reset. The ordinary sandbox
keeps its injury and recovery rules by default. Rules can seek visible river and lake
banks when bottled water runs out. The MVP treats freshwater as safe and
unlimited. Disease, water treatment and multi-seed evaluation
remain planned.

## Continuous sandbox

Open the [sandbox](http://127.0.0.1:8000/), select Atlas and set **Inspector → Controller**
to **LLM**. Use the [Windows setup](#windows-x64-setup) for local inference.
Try Rules on Nova and leave the other four on Patrol. Turn **Auto supplies**
off to let controllers handle consumption. **Gather ration** works on a
crate and **Drink at bank** works beside visible freshwater. **Permanent
death** is off by default. Deaths persist until restart even if switched off.

One worker serves sandbox model requests across tabs. Queued survivors wait
their turn while other survivors continue moving. Time and needs advance
during inference. Pausing freezes simulation time. A reply can finish in
the background and is reviewed on the next simulation step. The arrow in
the model history connects the request tick to the review tick. Manual orders
and controller changes can supersede a pending request. In-flight calls
still count toward the budget. The panel is hidden in fog mode.

A model can choose a destination and purpose together. The engine handles
travel and attempts the pickup, drink or transfer on the next eligible tick
after arrival. Changed needs, lost targets or new distress can interrupt a
plan. Restart resets the request budget. Use Last Water for comparisons
because faster machines can complete more decisions per sandbox minute.

### Memory and communication

Open **Inspector → Field journal** in the sandbox. Each survivor remembers
up to 16 locations and eight messages for up to 240 ticks. Notes mark the
tick and original observer. A survivor records freshwater when standing on
a bank and food when in sight. An emptied crate stays in another survivor's
memory until observed, corrected by a report or forgotten.

A visible survivor within eight tiles can share a first-hand location.
Reports retain their observation tick and cannot be forwarded again.
Fallen survivors signal urgent needs. Receiving aid increases the recipient's
trust in the helper by one, up to five points. Rules uses this bonus when
weighing future assistance. The local model gets a short summary, including
the five most recent notes and two recent messages. These are structured
signals. Try the [rescue example](http://127.0.0.1:8000/?rescue=1), step
once and inspect Atlas's journal to see his trust in Nova.

The browser sandbox starts with **Hunger & thirst** at half speed.
Hunger increases every eight ticks and thirst every four. Select **Normal**
to reproduce the earlier survival examples below. Energy costs are unchanged.
Sandbox model choices include up to three scouting destinations. Eating
and drinking become options at 40% need, collecting food at one ration
or less, and naps after 90 minutes of sleep debt or earlier with fatigue
or injury. These are tuning choices for the sandbox.

A Rules fallback keeps the LLM selection and shows the reason in the
Inspector. The default 30 model requests are shared across the world.
Reconnecting a socket starts a fresh world and restores your explicit
controller selections in the same page. Reloading, generating a new seed
or restarting clears the selections. Field journals live only in that world.
Last Water keeps its original pace and has no journal.

## Local LLM trial

Open [Last Water · LLM](http://127.0.0.1:8000/?survival=LLM) after starting
the app and the local model. Press **Step one minute** first. Select a
survivor and scroll below the map to inspect the choice, model explanation,
engine result and latency. **Recent decisions** shows up to 60 entries.
Generation adds wall-clock time. A turn with multiple decisions can take
up to 15 seconds by default. Model explanations may be inaccurate.

### Example of a complete local run

[Seed 731 decision trace](docs/llm-seed-731.json) records a 90-tick Qwen
trial with `BW_LLM_CALLS=120` and the default timeout. All 108 decisions
were schema-valid model choices with zero Rules fallbacks. The engine
rejected four movement requests because no route was available. The run
used 33,898 reported tokens and about 271 seconds of decision time.
Five survivors remained alive with 328 combined HP. They drank 49 times
and collected no rations. Nova headed toward Atlas on tick 1, changed
her destination at tick 6 and never handed over the water. This is one
observed trial, not an estimate of average performance.

### Windows x64 setup

1. Complete the [app setup](#phase-08-preview). Keep the app on port 8000.
2. In a separate PowerShell window at the project root, run
   `.\.venv\Scripts\python.exe local_model.py --install` once. This downloads
   about 519 MB, verifies SHA-256 digests and starts the server on
   127.0.0.1 port 8097. Keep the window open while playing. Ctrl+C stops it.
3. On later runs use **Start Local Model.cmd** and **Start Battle World.cmd**.
   The local model is optional. Rules and Random never request inference.

The helper pins [Qwen2.5 0.5B Instruct Q4_K_M](https://huggingface.co/Qwen/Qwen2.5-0.5B-Instruct-GGUF)
and [llama.cpp b13852](https://github.com/ggml-org/llama.cpp/releases/tag/b13852).
Files stay under the ignored `.venv/local-llm` directory. Recreating the
environment removes them. Use a trusted local machine. The default local
model endpoint has no authentication. Set the optional key in both processes
before starting them if authentication is needed.

### Server configuration

The adapter accepts local HTTP Chat Completions endpoints supporting a strict
JSON schema and a non-streaming response. Configure the app process before
launch. Use a numeric loopback address with an explicit port. Remote URLs
and redirects are disabled. The included setup uses local compute only.

| Environment variable | Default | Purpose |
| --- | --- | --- |
| `BW_LLM_URL` | `http://127.0.0.1:8097/v1/chat/completions` | Local endpoint |
| `BW_LLM_MODEL` | `qwen2.5-0.5b` | Model name or alias |
| `BW_LLM_KEY` | unset | Optional server-only bearer token |
| `BW_LLM_CALLS` | 30 | Requests shared by six survivors per run, 0–120 |
| `BW_LLM_TIMEOUT` | 15 | Trial tick or sandbox request deadline in seconds, 0.1–15 |

A controller receives its survivor’s state, visible contacts and a compact
menu of permitted choices. No global map, event history or other agents’
inventories enter the prompt. A* checks routes at execution. Each request
is capped at 4,000 serialized input bytes and 72 output tokens with a
seven-second request timeout and no retries. Invalid choices, service errors
and exhausted budgets trigger a labeled Rules fallback. Two consecutive
failures stop requests until reset. Restarting creates a fresh budget.
A valid model choice is distinct from successful execution.

### Capture a run

With the model server running, use PowerShell from the repository root.

```powershell
uv run python -m battle_world.demo --policy LLM | Set-Content -Encoding utf8 .venv/trial.json
```

The report includes the outcome, events and every decision with its source.
Reported token totals exclude requests with missing usage. Always report how
many decisions used Rules, especially when comparing controllers. Timeouts,
model sampling and hardware can affect outcomes even on the same seed.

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
returns a message. After arrival the selected controller resumes.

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
   A rested survivor can travel one unit per tick. An axial step costs 1 and a diagonal costs
   √2. A survivor can finish a step and start another in the same tick.
   Both side tiles of a diagonal must be free. Water, peaks, buildings, solid
   props and other survivors can block a route. Bridges allow river crossings.
   A redirect finishes any step already in progress. Arrival estimates assume
   the route stays clear. Climate and radiation do not yet damage survivors.
   The engine checks each step after straightening a route. The viewer rounds
   bends within a shared tile and rotates the model along the shorter arc.
6. **Time.** `terrain.ts` varies light direction, sky, fog and brightness
   over a 24-hour cycle. Learned policies and persistent history are
   later phases.

Run `uv run pytest -q` for generator, pathfinding and WebSocket checks.
With the built server running on port 8000, run `npm.cmd test` inside
`frontend` to exercise Edge at desktop and mobile widths.


## Phase 2.1 · How a survivor chooses a destination

Select a survivor, pause and send them to another walkable tile. The card
switches from **Patrol** to **Manual** and shows the destination. Resume or
step until arrival. The next time the survivor needs a route, the selected controller resumes.

- [Agent](src/battle_world/agent.py) keeps one survivor's state together.
- [Controller](src/battle_world/controllers.py) defines `decide(observation)`.
  The observation contains the survivor's profile, last position, home, tick and
  simulated minutes. The default Patrol controller proposes `MoveTo(destination)`, `Wait()` or `TakeNap()`.
- [Preview](src/battle_world/preview.py) asks for a decision when the route is
  empty. It checks the proposal against the map and reservations before moving.
  A manual order goes through the same routing checks.

To experiment with a different controller in Python, pass
`controller_factory(name, rng)` to `Preview`. The factory returns one controller
per survivor and runs again on reset. See the [controller tests](tests/test_agents.py)
for a survivor that waits while the others patrol. The dashboard offers Patrol, Random and Rules. Learning policies are a later milestone.

## Phase 2.2 · Survivor profiles

Select **Nova** and **Orion** in the survivor list to compare their profiles.
Each [profile](src/battle_world/profiles.py) has a permanent ID, display name
and two fixed scores from 1 to 10. The [roster](src/battle_world/preview.py)
keeps the same profiles across world seeds. The dashboard addresses orders by
ID, so changing a display name or list order keeps the intended recipient.

When patrol needs a new route, the [controller](src/battle_world/controllers.py)
uses the following rules.

- **Caution** gives a `caution × 5%` chance of waiting one tick before deciding again.
- **Curiosity** sets the maximum offset from home on each axis to
  `2 + curiosity` tiles. The controller samples a target inside that square.
  The engine checks the route as usual.

Nova can target up to 12 tiles from home on each axis and pauses 10% of the
time at decision points. Orion has a 5-tile limit and a 45% pause chance.
Neither trait changes movement speed or interrupts a manual order.

Each survivor has a separate random stream seeded with the world seed and
survivor ID. Resetting and repeating the same commands at the same ticks
reproduces the run. Other survivors can still block a route. Patrols differ
from Phase 2.1 even when the terrain seed is unchanged.

## Phase 2.3 · Physical attributes

Select a survivor to see their three base scores. Compare Atlas and Nova.
Atlas has more strength (9 versus 4) and Nova has more agility (10 versus 4).
Each starting survivor has 21 points split across the three attributes.
That total is a roster design choice. The validation rule applies to each
score individually, accepting only integers from 1 through 10.

| Attribute | What it represents |
| --- | --- |
| Strength | Ability to exert force or carry a load |
| Agility | Ability to maneuver quickly and precisely |
| Endurance | Ability to sustain effort over time |

The [profile](src/battle_world/profiles.py) keeps these ratings separate
from personality and changing conditions such as health or fatigue. A
controller can read `observation.profile.physical.endurance`. The dashboard
receives a copy in each survivor's `physical` field.

These are fixed base scores. They stay the same across resets and seeds.
Endurance now affects the energy spent walking. Strength sets base backpack
capacity. Agility remains available for future actions.

## Phase 2.4 · Health, damage and recovery

Pause, select Nova and click **Test injury −25 HP**. Her health drops from
100 to 75. Use **Advance one tick and pause** three times. Health stays
at 75 while the delay counts down. The fourth tick raises health to 80.
After eight ticks she is back at 100. Restarting restores all survivors.

- [Health](src/battle_world/health.py) caps HP between 0 and 100. Each hit
  that removes HP restarts the three-tick delay. Recovery adds 5 HP per
  tick after that delay, even while moving. Changing lighting alone has no effect.
- Below 25 HP, survivors are incapacitated. They hold their current position
  and route, skip controller decisions and reject new movement orders. They
  can resume at 25 HP once any energy break is complete. Four test hits while paused let you
  try this from full health. Zero HP is temporary. Permanent death is planned
  for Phase 8.
- Controllers can read `observation.health.hp` without modifying it. The
  [engine](src/battle_world/preview.py) updates health before movement.
  The test button only affects the selected survivor in the current preview.
  Combat and environmental hazards are still future work.


In the 3D view, losing HP triggers a red flash and an expanding ring. Each
healing tick produces a green pulse. Below 25 HP the survivor sits down and
their name pulses red beside a cross. They stand again at 25 HP. With reduced
motion enabled, labels stay steady, pose changes are immediate and the rings
stay the same size.


## Phase 2.5 · Hunger and thirst

Select a survivor to see **Hunger** and **Thirst**. Both start at 0%.
Higher values mean greater need. One tick represents one simulated minute.
Pausing stops both meters. The +6h lighting control does not simulate ticks.

The following timings assume **Normal** hunger and thirst from tick zero.

| Need | Increase | Warning | Damage at 100% | Manual aid |
| --- | --- | --- | --- | --- |
| Hunger | 1 point every 4 ticks | 80% | 1 HP per tick | Eat |
| Thirst | 1 point every 2 ticks | 80% | 2 HP per tick | Drink |

**Auto supplies** starts on for the entire roster. Each tick, the simulation
raises needs, supplies anyone at or above 80% if enabled, then applies damage
or recovery before movement. A portion removes up to 50 points. The buttons
work while paused and can help incapacitated survivors. Both automatic and manual
aid draw from the survivor's backpack. Empty stacks provide no relief.

To see dehydration, restart, switch off auto supplies before tick 160 and
run at 4×. Without intervention, thirst reaches 100% on tick 200. A survivor
at 100 HP drops to 98 HP. Pause and use **Drink** to lower that survivor's
thirst to 50%. Turn auto supplies on again to help everyone on the next tick.
Restart restores the default settings.

At maximum hunger and thirst the combined loss is 3 HP per tick. Ongoing
damage prevents healing. Once both meters fall below 100%, normal health
recovery resumes after the injury delay. See [Needs](src/battle_world/needs.py)
and [the survival tests](tests/test_needs.py). Controllers can read
`observation.needs.hunger` and `observation.needs.thirst`.


## Phase 2.6 · Energy and fatigue

Restart seed 731 with automatic supplies on and let patrols run without
orders. Select Raven and watch **Energy**. She first rests at tick 58, Atlas
at 77 and Orion at 97. Routes and idle time also affect these timings.
Click **Rest** after a survivor has moved to try an earlier break. Their
marker shows **REST** and they sit upright until their energy is full.
Energy gains during rest or idle ticks produce a gold glow and a rising ring.
During simultaneous HP changes, the body shows the health color and the ring
remains gold. With reduced motion enabled the ring stays at a fixed height.

All survivors start with 100 energy. The [energy model](src/battle_world/energy.py)
charges `distance × (3 − 0.15 × endurance)` before Navigation discounts.
At level 0 Atlas spends 1.8
points per unit. A diagonal costs him about 2.55 points across its partial steps.
Controllers can read `observation.energy.level`, `.speed` and `.resting`.

| State at the start of a tick | Effect |
| --- | --- |
| Above 25 energy and active | Travel up to 1 unit |
| 25 energy or less and active | Travel up to 0.5 units |
| No movement outside a rest break | Recover 2 points |
| Exhausted at 0 or resting by request | Recover 10 points per tick until full |

The survivor keeps their route and reserves the current step during a break.
Movement can resume the tick after reaching 100. Hunger, thirst and health
continue to change. Incapacitation takes priority over the resting pose and
stops movement even at full energy. The +6h shortcut changes the clock and lighting without running the skipped ticks.

Arrival estimates include fatigue, breaks and any sleep already in progress.
New orders, extra breaks, injuries and blocked paths can change the outcome.
See the [energy tests](tests/test_energy.py) for examples.


## Phase 2.7 · Sleep and recovery

Let a survivor walk for 20 ticks, pause, select **Sleep** and step the
simulation. The survivor lies down with a purple **Zzz** label. After 10
sleeping ticks they wake up. Select **Wake** to interrupt a nap early.
The **Sleepy** meter shows accumulated sleep debt as a percentage of 18 hours.

- Each awake tick adds one minute of debt, including seated rest. A sleeping
  tick clears two minutes of debt and restores up to 10 energy. Sleep ends
  when debt reaches zero. Waking early preserves the remaining debt.
- At each patrol decision the [controller](src/battle_world/controllers.py)
  weighs sleep debt, physical fatigue, injury and darkness against hunger,
  thirst and the fraction of nearby survivors who cannot patrol. If others
  are asleep, resting or incapacitated, staying awake becomes more attractive.
  Only survivors currently in sight count as neighbors.
- The scripted controller can propose `TakeNap()` between routes. Its weights
  are tuning choices. No names, assigned shifts or clock times determine who
  sleeps. At 18 hours the meter stops rising. The controller still chooses
  when to sleep. A +6h lighting change affects darkness without simulating
  six hours of debt or recovery.
- To isolate sleep behavior on seed 731 at **Normal** pace, pause at the start and add 11
  extra bottles to each backpack for a full day of supplies. Leave
  automatic supplies on and patrols uninterrupted. At 22:00 on day one only Orion and Sage are awake.
  At midnight Atlas is awake and can see Echo and Raven sleeping. These outcomes can change with
  different conditions. The policy does not guarantee an overnight watch.
- Sleep pauses decisions and movement. Survivors keep their routes and reserve
  any unfinished step. New destinations can be queued during sleep. Hunger,
  thirst and health still change. Damage wakes a sleeper. Incapacitation or
  damage from unmet needs prevents sleep until the condition clears.

See the [sleep rules](src/battle_world/sleep.py) and [overnight tests](tests/test_sleep.py).
Controllers can read `observation.sleep.debt` and `observation.sleep.asleep`.


## Phase 2.8 · Survivor backpacks

Select a survivor and look below the map. Each starts with 7 rations at
250 g each and 3 bottles of water at 500 g each, for a load of 3.25 kg.
The starting limit in kilograms is `8 + strength`. Atlas can carry 17 kg and Nova
can carry 12 kg. The simulation uses integer grams for all weight checks.

- **Eat** spends a ration and **Drink** spends a bottle. Each removes up to
  50 points of the corresponding need. A zero need never consumes an item.
- **Auto supplies** uses the same stock at 80% hunger or thirst. It never
  refills a backpack. The roster warns when a stack runs out.
- **− / +** remove or add one item for testing, even when paused. Adding an
  item must respect capacity. Removing an item discards it. Scavenging is future work. Reset restores starting stock.

Try adding 17 bottles to Nova's starting pack. At 11.75 kg she has room for
one more ration. An eighteenth extra bottle would exceed her 12 kg limit.

On Patrol with **Normal** pace and automatic supplies enabled, survivors drink at
ticks 160, 260 and 360. The third drink uses the last bottle at 14:00.
Dehydration costs 2 HP per tick starting at tick 500 (16:20). Use the
backpack **+** control to replenish water during longer experiments.
The Rules controller can seek a visible bank after bottled supplies run
out. Finding rare sealed bottles is planned for Phase 3.

Controllers receive a read-only `observation.inventory` with item counts,
weight and capacity. See [Inventory](src/battle_world/inventory.py) and the
[inventory tests](tests/test_inventory.py).


## Phase 2.9 · Skills and abilities

Select Atlas on seed 731 and run at 4× without issuing orders. Watch the
skill cards below the backpack. Atlas reaches Navigation level 1 at tick 29
and Hauling level 1 at tick 109. His load stays at 3.25 kg while capacity
increases from 17 to 17.5 kg. World Events records level changes.

| Skill | XP earned while moving | Benefit per level | Level 5 benefit |
| --- | --- | --- | --- |
| Navigation | 1 XP per unit traveled | 3% less walking energy | 15% less |
| Hauling | Distance × load in kg ÷ 10 | 0.5 kg more capacity | 2.5 kg more |

Each skill starts at level 0. Levels 1 through 5 require 25, 75, 150, 250
and 375 total XP. The number on a card shows cumulative XP toward the next
threshold. The bar shows progress within the current level. Reset clears XP.

Patrols and manual routes both count, including partial diagonal steps.
Waiting, sleeping, adjusting stock and planning a route earn no XP. An
empty backpack earns no Hauling XP. The engine charges energy using the
level at the start of the tick, then grants XP for distance covered. Route
estimates account for Navigation improvements along the way.

Controllers can inspect `observation.skills.navigation` and
`observation.skills.hauling`. Each exposes `xp` and `level`. See
[skill rules](src/battle_world/skills.py) and [tests](tests/test_skills.py).


## Phase 2.10 · Vision and perception

On seed 731, select Atlas and turn on **Vision** beside **Follow**. At 08:00
the mint overlay covers 1,755 tiles. Atlas can see Nova and Raven. Switch
survivors to compare their views. While paused, press **+6h** twice to reach
20:00 and watch Atlas’s range drop from 24 tiles to 12.

- Sight extends in all directions from the last tile reached. Each Navigation
  level adds one tile to the base range of 24. Energy at or below 25% costs
  four tiles. From 18:00 until 06:00, halve the result and round down.
- The first obstacle on a sight line is visible. Cabins, trees, boulders
  and high ground can hide tiles beyond them. Water lets you see across it.
- Sleeping and incapacitated survivors cannot see. Awake survivors can
  still see while resting.

Controllers use `observation.vision.tile_at(position)` for visible terrain
and `observation.vision.contacts` for visible survivors. Hidden tiles return
`None`. The spectator still sees the whole map and A* still uses the full
terrain for routing. Turn on **Fog of war** to restrict the display.

See the [vision rules](src/battle_world/vision.py) and [tests](tests/test_vision.py).


## Phase 2.11 · Fog of war

Select Atlas on seed 731 and enable **Fog of war** beside **Vision**. The
camera follows Atlas. Only terrain in his current sight and survivors he
can see remain on the map. Switch to Echo in the roster to compare views.
Use **Fit map** to return to the selected survivor after panning.

- **Vision** adds a mint highlight. **Fog of war** hides unseen areas.
  You can use both together. Disable fog to restore the spectator view.
- Hidden ground cannot be inspected or selected as a destination. The world
  map, global event feed and other survivors’ private details are hidden.
- Sleeping or incapacitated observers remain visible for orientation while
  their surroundings disappear. Previously seen tiles fade out of view as
  soon as sight is lost. The viewer keeps no exploration history.

This display uses the same visibility mask as the agent’s observations.
The browser still receives the full simulation state for spectator mode.
Routing and decision rules are unchanged.

## Phases 2.12–2.17 · Decisions, personality and assistance

Select a survivor and scroll to **Inspector**. The controller dropdown sets
the next autonomous decision. Manual routes finish first. Autonomous routes yield after any partial step. The inspector
shows activity, the last decision, needs, backpack contents and ten traits.
Reset returns the standard preview to Patrol and initial supplies.

| Controller | How a survivor decides |
| --- | --- |
| LLM | Choose from local actions with the configured model and fall back to Rules if needed. |
| Patrol | Explore near home, wait or sleep based on current conditions. |
| Random | Sample local moves, waiting, personal care and adjacent aid with a seeded generator. |
| Rules | Address personal needs, consider approaching or helping a fallen survivor, then rest or patrol. |

Automatic supplies remains a separate convenience setting. Turn it off to
compare controller choices. Rules can still choose to eat or drink.
The engine rechecks actions against current state, including route
reservations, inventory and line of sight. Manual Eat and Drink still allow
the spectator to care for a fallen survivor using their own backpack.

### Try a rescue

1. Open the [rescue trial](http://127.0.0.1:8000/?rescue=1) in a separate tab.
   It starts paused on seed 731 with automatic supplies off. Nova uses Rules.
2. Advance one tick. Atlas takes two damage from dehydration, then Nova gives
   him water. Her supply falls from 3 to 2. His thirst drops from 100 to 50.
3. Select Atlas and advance through tick 8. After a three-tick recovery delay,
   he reaches 28 HP and can move again. Reload the trial to repeat it.
4. Compare a different controller before stepping, or choose **Give water**
   in Nova’s inspector to intervene while paused.

A visible incapacitated survivor signals hunger or thirst at 80% or more.
The helper must be awake, active, within one clear step of the recipient
and carrying the right item. A portion relieves 50 points of the matching
need. It adds no HP. Any remaining critical need can still prevent healing.
Characters lift a ration or water bottle and reach out to offer supplies.
Close figures are spaced apart visually. The simulation uses grid positions.

### What the traits do

Rules weighs empathy, generosity, loyalty and trust against selfishness,
aggression, caution, travel distance, personal need and the cost of giving
away the last portion. Intelligence influences when survivors eat or drink.
Creativity changes how many nearby approach tiles they consider. Trait scores
are fixed initial tuning values. Individual relationships and learned policies
are future work.

See the [controllers](src/battle_world/controllers.py), [engine](src/battle_world/preview.py)
and [action tests](tests/test_actions.py).
