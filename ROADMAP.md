# Battle World roadmap

*Autonomous Agents. One Dying World.*

**Target release** · v1.0.0

**Current milestone** · Phase 2.5 complete · hunger and thirst

**Next** · Phase 2.6, energy and fatigue

Battle World is a local-first simulation for studying how six survivors cooperate,
compete and build communities in a damaged world. The engine enforces the rules.
Today, scripted patrols and player commands choose destinations. For v1.0,
we plan to compare rule-based decisions, reinforcement learning (RL),
multi-agent reinforcement learning (MARL), large language models (LLMs)
and hybrid LLM + RL control. All controllers propose actions through the
same interface. The simulation engine decides which actions are valid.

See the [setup and controls](README.md) and [change history](CHANGELOG.md).

## Completed foundations

| Phase | Delivered | How to verify |
| --- | --- | --- |
| 0 · Development | Python 3.12, uv, Git, locked dependencies, Ruff, pytest and a Windows launcher | Run the checks in the README |
| 0.8 · Application | React, TypeScript, Vite, Three.js, FastAPI, WebSockets and Playwright | Open the dashboard and pause or step the simulation |
| 1.1–1.2 · Map | Bounded coordinates, 512 × 512 tiles and 256 chunks of 32 × 32 tiles | Click the ground and inspect a position |
| 1.3–1.8 · Landscape | Elevation, climate, 14 terrain classes, waterways, vegetation, buildings and five named places | Visit Pinefall and Old Meridian from the world map |
| 1.9–1.11 · Viewer | 3D rendering, camera controls, survivor following, minimap and tile inspector | Follow a survivor, orbit the camera and jump to another region |
| 1.12 · Movement | Initial A* routing, obstacle checks, bridge crossings, occupied cells and manual destinations | Send a survivor to walkable ground across the river |
| 1.13–1.15 · Time and generation | Daylight cycle, repeatable seeds, terrain caching, rendering optimizations and integration tests | Compare seeds 731 and 42, then regenerate 731 |
| 1.16 · Advanced movement | Eight-way A* with octile distance, distance-based travel time, corner checks, path smoothing, smooth rotation and camera tracking | On seed 731, send Atlas from (244, 256) to (240, 252). Four diagonal steps take six ticks on the clear route |
| Phase 1 visual update | Ruins, wrecks, craters, burned trees, smoke and a cinematic view | Press H to hide the dashboard and Esc to return |

**Current limits.** Terrain damage is generated at startup. Climate and radiation
do not affect health yet. Each tab has temporary state. A seed recreates the
starting terrain for a given generator version. Reloading loses progress.

## Phase 2 · Agent system

Each step should have a visible effect in the dashboard or a test that
demonstrates the new rule. Track completed steps here as they land.

- [x] **2.1** Each survivor owns its state. A controller receives a read-only observation and proposes movement or waiting. The engine validates routes and the dashboard shows the current controller and destination.
- [x] **2.2** Survivors have stable IDs and visible personality scores. Curiosity shapes patrol range and caution affects pauses between routes.
- [x] **2.3** Each survivor has strength, agility and endurance scores from 1 to 10. Controllers can read them and the dashboard displays them.
- [x] **2.4** Track HP, apply test injuries and recover over time. Incapacitated survivors pause and resume their route. The dashboard shows health and recovery status. Survivors sit below 25 HP with pulsing red labels. Red and green flashes show damage and healing.
- [x] **2.5** Track hunger and thirst each tick, warn at 80% and apply damage at 100%. The dashboard offers individual meals and water plus optional automatic supplies for all survivors.
- [ ] **2.6** Connect movement and activity to energy and fatigue.
- [ ] **2.7** Add sleep and recovery.
- [ ] **2.8** Give each survivor an inventory.
- [ ] **2.9** Introduce skills and abilities.
- [ ] **2.10** Limit observations by vision and perception.
- [ ] **2.11** Display fog of war from each survivor’s perspective.
- [ ] **2.12** Validate and execute actions through the simulation engine. Implement random and rule-based controllers as baselines.
- [ ] **2.13** Improve models and animate survivor actions.
- [ ] **2.14** Show needs, equipment and actions in an agent inspector.
- [ ] **2.15** Test interactions between needs, actions, perception and the UI.

## Remaining v1 milestones

The following milestones are planned. Each row pairs the engineering work with
a behavior we should be able to demonstrate.

| Phase | Planned capabilities | Demonstration |
| --- | --- | --- |
| 3 · Resources and economy | Food, water, loot, scavenging, hunting, fishing, farming, gathering, purification, cooking, crafting, carrying limits, ownership, durability, depletion, regeneration and barter | A survivor finds water, purifies it and trades a surplus |
| 4 · Persistence and replay | SQLite, multiple worlds, manual saves, autosaves, snapshots, action and event logs, experiment settings, seeds, controller versions, decision logs and timeline controls | Resume a closed world and reconstruct a recorded run from its decisions |
| 4.5 · RL environment | Run the engine without graphics. Define seeded resets, per-agent observations, valid actions, rewards and episode endings | Run an entire episode from a fixed seed and verify that each agent sees only its permitted observations |
| 4.6 · Single-agent RL | Train one survivor on survival tasks, track rewards and save policy checkpoints | Load a trained policy in the 3D viewer and compare survival against random and rule-based controllers on unseen seeds |
| 4.7 · MARL | Train six survivors in one world with shared resources. Compare individual rewards with team rewards | Measure survival, resource sharing and competition under both reward schemes |
| 5 · LLM integration | Local and hosted model adapters, per-agent prompts and models, observations, goals, planning, structured actions, validation, scheduling, failure handling, latency and token costs | An agent chooses a destination from its observations and the engine checks the action |
| 5.5 · Hybrid LLM + RL | An LLM sets goals. A trained RL policy chooses tactical actions. The engine validates actions and uses A* for movement | Trace a goal such as finding water through action selection and execution. Compare the outcome with RL-only and LLM-only runs |
| 6 · Memory and relationships | Short- and long-term memory, spatial and social knowledge, retrieval, summarization, forgetting, trust, reputation, fear, gratitude and rivalries | A past rescue influences a later decision and can be inspected |
| 7 · Communication | Proximity, private and group dialogue, help, negotiation, promises, threats, deception, rumors, radios and transcripts | Trace who heard a claim and how it spread |
| 8 · Combat and death | Attack, defense, equipment, injuries, healing, escape, surrender, theft, group combat, permanent death, looting and cause tracking | Reconstruct an injury or death from the event log |
| 9 · Social dynamics | Cooperation, alliances, betrayal, factions, leadership, loyalty, shared resources, collective planning, conflict resolution, beliefs and norms | Inspect how a group's relationships and territory changed |
| 10 · Civilization | Construction, repair, storage, farming, settlements, ownership, labor, trade networks, elections, voting, laws, taxation, enforcement and collapse | Observe a settlement form and track its institutions over time |
| 11 · Environment | Weather, seasons, drought, storms, floods, fire, earthquakes, radiation, temperature effects, shortages, destruction and recovery | Follow a disaster from terrain changes to survivor responses |
| 12 · Research | Configurable rules and personalities, repeated runs, model comparisons, statistics, dashboards, reproducibility reports, CSV and JSON exports | Compare models across matched seeds and inspect outcomes and costs |
| 13 · Release | Profiling, memory and rendering improvements, animation, original audio, recording, reliability, security, CI/CD, Docker, cross-platform installation, licensing, contributor and research documentation, demo and GitHub release | Install from a clean checkout and reproduce a documented experiment |

## Training and evaluation

- Train without the 3D viewer. Keep training seeds separate from evaluation seeds.
- Evaluate fixed policy checkpoints on the same held-out worlds with the same
  starting resources, observation limits and time budgets. Record any runs
  with online learning separately.
- Compare random, rule-based, RL, MARL, LLM and hybrid controllers. Track
  survival time and group outcomes alongside rewards, inference cost and latency.
- Record reward definitions, checkpoints and model settings with each run.
  Preserve actions for replay because a seed alone cannot reproduce LLM output.

## Research questions

Keep separate records of the actual event, what each agent observed, what it
believed and what it chose to do. These questions are hypotheses to investigate.

- Does cooperation emerge when only individual survival earns rewards?
- Does hybrid control improve survival enough to justify its cost on unseen maps?
- Can survivors distinguish deliberate harm from an accident?
- How do false beliefs spread, and can misinformation provoke conflict?
- When does scarcity encourage cooperation, and when does it prompt violence?
- Can trust recover after betrayal?
- Can institutions and knowledge outlast their founders?

Record the generator version, seeds, configuration, model versions and actions
for comparisons. Review prior research before making novelty claims.

## Updating this plan

When a milestone changes, update its status, next step and current limits here.
Record the observable change under [Unreleased](CHANGELOG.md#unreleased) in
the same change set. Keep future ideas in this roadmap until implemented.
