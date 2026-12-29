# Battle World roadmap

*Autonomous Agents. One Dying World.*

**Target release** · v1.0.0

**Current milestone** · Phase 1 complete for the interactive preview

**Next** · Phase 2.1, agent architecture and data models

Battle World is a local-first simulation for studying how six survivors cooperate,
compete and build communities in a damaged world. The engine enforces the rules.
Today, scripted patrols and player commands choose destinations. In Phase 5,
autonomous agents will propose actions from their own observations.

See the [setup and controls](README.md) and [change history](CHANGELOG.md).

## Completed foundations

| Phase | Delivered | How to verify |
| --- | --- | --- |
| 0 · Development | Python 3.12, uv, Git, locked dependencies, Ruff, pytest and a Windows launcher | Run the checks in the README |
| 0.8 · Application | React, TypeScript, Vite, Three.js, FastAPI, WebSockets and Playwright | Open the dashboard and pause or step the simulation |
| 1.1–1.2 · Map | Bounded coordinates, 512 × 512 tiles and 256 chunks of 32 × 32 tiles | Click the ground and inspect a position |
| 1.3–1.8 · Landscape | Elevation, climate, 14 terrain classes, waterways, vegetation, buildings and five named places | Visit Pinefall and Old Meridian from the world map |
| 1.9–1.11 · Viewer | 3D rendering, camera controls, survivor following, minimap and tile inspector | Follow a survivor, orbit the camera and jump to another region |
| 1.12 · Movement | Four-way A*, obstacle checks, bridge crossings, occupied cells and manual destinations | Send a survivor to walkable ground across the river |
| 1.13–1.15 · Time and generation | Daylight cycle, repeatable seeds, terrain caching, rendering optimizations and integration tests | Compare seeds 731 and 42, then regenerate 731 |
| Phase 1 visual update | Ruins, wrecks, craters, burned trees, smoke and a cinematic view | Press H to hide the dashboard and Esc to return |

**Current limits.** Terrain damage is generated at startup. Climate and radiation
do not affect health yet. Each tab has temporary state. A seed recreates the
starting terrain for a given generator version. Reloading loses progress.

## Phase 2 · Agent system

Each step should have a visible effect in the dashboard or a test that
demonstrates the new rule. Track completed steps here as they land.

- [ ] **2.1** Define the agent model and separate agent state from the preview loop.
- [ ] **2.2** Assign stable identities and individual personalities.
- [ ] **2.3** Define physical attributes and valid ranges.
- [ ] **2.4** Implement health, damage and recovery rules.
- [ ] **2.5** Track hunger and thirst over simulated time.
- [ ] **2.6** Connect movement and activity to energy and fatigue.
- [ ] **2.7** Add sleep and recovery.
- [ ] **2.8** Give each survivor an inventory.
- [ ] **2.9** Introduce skills and abilities.
- [ ] **2.10** Limit observations by vision and perception.
- [ ] **2.11** Display fog of war from each survivor’s perspective.
- [ ] **2.12** Validate and execute actions through the simulation engine.
- [ ] **2.13** Improve models and animate survivor actions.
- [ ] **2.14** Show needs, equipment and actions in an agent inspector.
- [ ] **2.15** Test interactions between needs, actions, perception and the UI.

## Remaining v1 milestones

The following milestones are planned. Each row pairs the engineering work with
a behavior we should be able to demonstrate.

| Phase | Planned capabilities | Demonstration |
| --- | --- | --- |
| 3 · Resources and economy | Food, water, loot, scavenging, hunting, fishing, farming, gathering, purification, cooking, crafting, carrying limits, ownership, durability, depletion, regeneration and barter | A survivor finds water, purifies it and trades a surplus |
| 4 · Persistence and replay | SQLite, multiple worlds, manual saves, autosaves, snapshots, action and event logs, experiment settings and timeline controls | Resume a closed world and reconstruct a recorded run from its decisions |
| 5 · AI integration | Local and hosted model adapters, per-agent prompts and models, observations, goals, planning, structured actions, validation, scheduling, failure handling, latency and token costs | An agent chooses a destination from its observations and the engine checks the action |
| 6 · Memory and relationships | Short- and long-term memory, spatial and social knowledge, retrieval, summarization, forgetting, trust, reputation, fear, gratitude and rivalries | A past rescue influences a later decision and can be inspected |
| 7 · Communication | Proximity, private and group dialogue, help, negotiation, promises, threats, deception, rumors, radios and transcripts | Trace who heard a claim and how it spread |
| 8 · Combat and death | Attack, defense, equipment, injuries, healing, escape, surrender, theft, group combat, permanent death, looting and cause tracking | Reconstruct an injury or death from the event log |
| 9 · Social dynamics | Cooperation, alliances, betrayal, factions, leadership, loyalty, shared resources, collective planning, conflict resolution, beliefs and norms | Inspect how a group's relationships and territory changed |
| 10 · Civilization | Construction, repair, storage, farming, settlements, ownership, labor, trade networks, elections, voting, laws, taxation, enforcement and collapse | Observe a settlement form and track its institutions over time |
| 11 · Environment | Weather, seasons, drought, storms, floods, fire, earthquakes, radiation, temperature effects, shortages, destruction and recovery | Follow a disaster from terrain changes to survivor responses |
| 12 · Research | Configurable rules and personalities, repeated runs, model comparisons, statistics, dashboards, reproducibility reports, CSV and JSON exports | Compare models across matched seeds and inspect outcomes and costs |
| 13 · Release | Profiling, memory and rendering improvements, animation, original audio, recording, reliability, security, CI/CD, Docker, cross-platform installation, licensing, contributor and research documentation, demo and GitHub release | Install from a clean checkout and reproduce a documented experiment |

## Research questions

Keep separate records of the actual event, what each agent observed, what it
believed and what it chose to do. These questions are hypotheses to investigate.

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
