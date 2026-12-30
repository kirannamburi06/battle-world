# Battle World roadmap

*Autonomous Agents. One Dying World.*

**Target release** · v1.0.0

**Current milestone** · Phase 2 complete · survivor actions, traits and assistance

**Next** · Phase 3.1, river and lake access

Battle World is a local-first simulation for studying how six survivors cooperate,
compete and build communities in a damaged world. The engine enforces the rules.
Patrol, Random and Rules controllers make decisions alongside manual orders. For v1.0,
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
Players and automatic supplies use finite backpack stock. Nearby survivors can aid an incapacitated peer who needs a ration or water.
They cannot yet change the map or invent tools.

## Phase 2 · Agent system

Each step should have a visible effect in the dashboard or a test that
demonstrates the new rule. Track completed steps here as they land.

- [x] **2.1** Each survivor owns its state. A controller receives a read-only observation and proposes movement or waiting. The engine validates routes and the dashboard shows the current controller and destination.
- [x] **2.2** Survivors have stable IDs and visible personality scores. Curiosity shapes patrol range and caution affects pauses between routes.
- [x] **2.3** Each survivor has strength, agility and endurance scores from 1 to 10. Controllers can read them and the dashboard displays them.
- [x] **2.4** Track HP, apply test injuries and recover over time. Incapacitated survivors pause and resume their route. The dashboard shows health and recovery status. Survivors sit below 25 HP with pulsing red labels. Red and green flashes show damage and healing.
- [x] **2.5** Track hunger and thirst each tick, warn at 80% and apply damage at 100%. The dashboard offers individual meals and water plus optional automatic supplies for all survivors.
- [x] **2.6** Charge energy by distance and endurance. Fatigued agents slow down and exhausted agents sit until rested. Display energy, allow manual rest and account for breaks in route estimates. Show energy gains with a gold pulse.
- [x] **2.7** Track sleep debt separately from energy. Let controllers choose sleep from current needs, darkness and nearby activity. Support manual naps, waking on damage, sleeping animations and route resumption.
- [x] **2.8** Each survivor carries finite rations and water. Strength limits total weight. Show counts, weight and stock controls. Manual and automatic consumption share the same backpack.
- [x] **2.9** Earn Navigation and Hauling XP through travel. Reduce walking energy costs and increase carrying capacity with practice. Show levels, bonuses and progress for each survivor.
- [x] **2.10** Limit terrain and survivor observations by line of sight, daylight, energy and Navigation. Show the selected survivor’s view on the map.
- [x] **2.11** Display fog of war from each survivor’s perspective. Limit terrain inspection, destination selection and visible contacts to current sight.
- [x] **2.12** Validate and execute actions through the simulation engine. Implement random and rule-based controllers as baselines.
- [x] **2.13** Add field gear and articulated arms. Animate eating, drinking and offering aid.
- [x] **2.14** Show needs, equipped backpack, current action, controller and last decision in an agent inspector.
- [x] **2.15** Test interactions between needs, actions, perception and the UI.
- [x] **2.16** Add empathy, generosity, aggression, loyalty, selfishness, trust, intelligence and creativity. Test how these traits influence choices under the same conditions.
- [x] **2.17** Let a survivor offer food or water to a nearby incapacitated agent. Check perception, reach and inventory. Consume one portion and relieve the matching need so normal health recovery can resume.

Try the [rescue trial](http://127.0.0.1:8000/?rescue=1) on the local server.
Phase 2 uses fixed trait scores and explicit decision rules. Learning, relationships
that change over time and medical treatment remain future work.

## Phase 3 · Resources and economy

**Planned · 0 of 23 steps implemented.** The goal is to let six survivors
live off the island, change it through work and exchange surplus supplies.
Keep each step small enough to try from the dashboard. The checks below
describe proposed behavior. Quantities, timings and controller weights are
tuning choices to measure during implementation.

### A · Find freshwater and decide when to drink

Rivers are the primary water source. Lakes provide a second freshwater
option. Start the first trial near Pinefall with a thirsty survivor, an
empty pack and a river in sight. No bottled loot is required. Normal
survivors now start with three clean portions each. Until direct drinking
lands, longer runs need manual resupply.

- [ ] **3.1 · River and lake access.** Use the seeded terrain to identify freshwater and walkable banks. Highlight reachable interaction points in the tile inspector. Test a river bend, a blocked bank and a lake. Ocean tiles are saltwater and cannot satisfy freshwater requests.
- [ ] **3.2 · Water perception.** Expose visible sources and bank tiles through read-only observations. Respect terrain occlusion, darkness and fog. Compare two survivors on opposite sides of a cabin. Neither can use spectator map data to locate hidden water.
- [ ] **3.3 · Drink directly.** Add a drink action at the bank, a button and a drinking animation. Check sight, reach, thirst and ability to act. Confirm thirst falls without a bottle, the survivor stays on land and a distant request fails. Label untreated water clearly.
- [ ] **3.4 · Water quality.** Track source contamination separately from what survivors can observe. Use seeded variation and visible clues. Keep raw, treated and sealed supplies distinct. Show uncertainty in the inspector and test that unknown contamination stays hidden.
- [ ] **3.5 · Illness and recovery.** Model exposure, possible delayed illness and recovery in simulation ticks. Test reproducible outcomes, thirst or energy costs and interruption of work. Keep untreated water out of automatic supplies and emergency aid.
- [ ] **3.6 · Autonomous water seeking.** Give Random local water actions. Let Rules compare thirst, remaining supplies, travel effort, visible risks and alternatives. Choose a reachable bank and recheck conditions on arrival. Compare an urgent and a well-supplied survivor under matching conditions. Avoid fixed destinations and drinking schedules.

**Checkpoint A.** With automatic supplies off and zero bottles, observe a
survivor discover a river, approach the bank and drink. Repeat with a
blocked bank, a safer alternative and a hidden source. Record the decision,
time to first drink, exposure and health outcome.

### B · Collect, purify and scavenge

- [ ] **3.7 · Containers and collection.** Extend the item catalog with material, capacity, uses and mass. Separate empty vessels, raw water and clean water. Fill a vessel at a reachable bank, carry it and empty it. Account for the full 500 g starter portion and prevent mixing, duplication or overloading.
- [ ] **3.8 · Fire and purification.** Start a trial with fuel, a suitable vessel and access to a campfire. Turn collected water into a clean portion using time and fuel. Show progress and test interruption, drinking and aid. Connect fuel gathering in 3.11.
- [ ] **3.9 · Ground items and competition.** Give dropped items IDs, positions, type and quantity. Add visible models, pickup and drop, weight and sight checks. Resolve simultaneous claims on the last item once using reproducible rotating priority. Test with reversed roster order.
- [ ] **3.10 · Search ruins and find rare loot.** Search abandoned buildings, clinics, wrecks and shelters over time. Sealed water bottles are rare, finite finds in suitable locations. Never scatter them along ordinary paths or guarantee one near spawn. Use a separate seeded loot stream, check rarity across seeds and prevent repeat searches from creating stock. Let Rules scavenge visible opportunities and reassess if another survivor gets there first.
- [ ] **3.11 · Gather materials.** Collect branches, loose stone, reeds and edible plants. Display yield and remaining stock. Apply time, energy and carrying limits. Use gathered fuel for purification. Verify that only one survivor receives the last unit.
- [ ] **3.12 · Cooking.** Show available recipes, ingredients and outputs. Cook gathered food and compare hunger relief with a ration. Test missing inputs, limited space and two survivors using the same fire.

**Checkpoint B.** Start without clean supplies or bottled loot. Collect
river water, gather fuel, purify it and give a clean portion to a fallen
survivor. Compare with direct drinking under the same conditions. Measure
time, effort, illness and recovery. A rare sealed find can save time.

Rain collection can follow weather in Phase 11. Ponds and desalination
are possible extensions once the freshwater cycle works.

### C · Tools, work and a changing landscape

- [ ] **3.13 · Craft and equip.** Combine known quantities of wood, stone and fiber into basic tools. Add equipment slots and recipe previews. Confirm equipped items still count toward total load and crafting consumes ingredients once.
- [ ] **3.14 · Durability and repair.** Wear tools through successful work. Show condition and repair costs. Verify a broken tool loses its benefit and repair consumes the specified materials.
- [ ] **3.15 · Change the terrain.** Let an equipped survivor fell a tree or mine a rock. Replace the obstacle, spawn measured outputs and update the mesh, sight, walkability and A* routes together. Verify the change stays local to one world. Reset must restore the seeded map.
- [ ] **3.16 · Depletion and renewal.** Define which resources replenish, at what rate and under which conditions. Show depleted patches and regrowth. Step the clock through growth using simulation ticks. A lighting shortcut must not grow crops or restock ruins.
- [ ] **3.17 · Fishing.** Add a rod, bait and finite fishing sites. Show the cast and catch. Verify an exhausted site yields nothing until replenished. Cook a catch using the existing food system.
- [ ] **3.18 · Hunting.** Introduce visible wildlife, movement, escape and a basic hunting action. Verify lost sight interrupts targeting, successful hunts reduce the local population and meat enters the cooking system.
- [ ] **3.19 · Farming.** Prepare a valid tile, plant seeds, water it and harvest after growth. Display stages on the map. Compare watered and neglected plots and prevent repeated harvesting of one crop.

**Checkpoint C.** Compare gathering, fishing, hunting and farming by time,
energy, food produced and remaining stocks. Demonstrate that removing a
tree changes both a route and a sight line without changing another tab.

### D · Ownership, exchange and evaluation

- [ ] **3.20 · Ownership and storage.** Distinguish unclaimed ground items, personal packs and shared or private caches. Show owner, capacity and permissions. Test depositing, withdrawing and refusal of unauthorized access.
- [ ] **3.21 · Gifts and barter.** Support voluntary transfers and a two-sided offer with acceptance, refusal and expiry. Recheck proximity, ownership, quantity and both resulting weights at acceptance. Apply both transfers together or neither. Keep emergency aid separate.
- [ ] **3.22 · Economic decisions.** Let Rules consider shortages, spare stock, travel effort and its own survival reserve. Add valid local choices to Random. Show why an offer was accepted or declined. Compare the same offer under surplus and scarcity without assigning fixed jobs or prices.
- [ ] **3.23 · End-to-end trials.** Run six survivors on matched seeds with finite stocks, automatic supplies off and no manual stock edits. Compare Patrol, Random and Rules across multiple simulated days. Track survival, stockouts, first safe drink, rescues, trades and failed actions. Check that observers cannot inspect hidden resources and that rendering stays responsive.

**Phase 3 exit demonstration.** A survivor collects river water, purifies it, keeps
a personal reserve and exchanges a surplus clean portion for food. Trace each item
from source to destination. Repeat with an exhausted source or an overweight
buyer and explain the different outcome from recorded actions.

### Implementation decisions to revisit as we learn

- Keep the cached seeded landscape immutable. Store resource quantities,
  changed tiles and work in progress separately in each simulation. Send
  changes to the viewer only for affected items and terrain chunks.
- Keep time, effort and item transfers in the engine. Validate a proposed
  action when it starts and when it completes. Define what gets consumed
  on interruption. Record actor, tick, inputs, outputs and failure reason.
- Keep the existing preview stock controls available for debugging. Mark
  edited runs and exclude them from comparisons. Preserve spectator access
  while limiting agent observations and survivor views to visible facts.
- Keep the seed, starting stock and settings fixed when testing one decision.
  Use small isolated examples first, then run all six agents together.
  Update tests, the README and changelog with each completed step.
- Phase 4 will save and replay world changes. Phases 4.5–5.5 will add
  learning and LLM control. Phase 6 will add long-term memory. Phase 7
  will add dialogue around structured offers. Phase 10.5 will extend known
  recipes into experimental invention and teaching.

## Remaining v1.0 milestones

The table summarizes Phase 3 and subsequent milestones. Each row pairs the engineering work with
a behavior we should be able to demonstrate.

| Phase | Planned capabilities | Demonstration |
| --- | --- | --- |
| 3 · Resources and economy | River and lake access, untreated water, illness, rare sealed loot, food, scavenging, hunting, fishing, farming, gathering, purification, cooking, crafting, carrying limits, ownership, durability, depletion, regeneration, barter, mutable terrain, material properties and resource transformation | A survivor draws river water, purifies it and trades a surplus |
| 4 · Persistence and replay | SQLite, multiple worlds, manual saves, autosaves, snapshots, action and event logs, experiment settings, seeds, controller versions, decision logs timeline controls and persistent environmental changes | Resume a closed world and reconstruct a recorded run from its decisions |
| 4.5 · RL environment | Run the engine without graphics. Define seeded resets, per-agent observations, valid actions, rewards and episode endings | Run an entire episode from a fixed seed and verify that each agent sees only its permitted observations |
| 4.6 · Single-agent RL | Train one survivor on survival tasks, track rewards and save policy checkpoints | Load a trained policy in the 3D viewer and compare survival against random and rule-based controllers on unseen seeds |
| 4.7 · MARL | Train six survivors in one world with shared resources. Compare individual and team rewards in cooperative rescue and resource-sharing experiments | Measure survival, competition and how often a survivor shares their last water ration with a fallen ally |
| 5 · LLM integration | Local and hosted model adapters, per-agent prompts and models, observations, goals, problem-solving, invention proposals, structured actions, validation, scheduling, failure handling, latency and token costs | Compare an LLM’s choice to sleep or explore with scripted decisions under identical conditions. Validate proposals in the engine |
| 5.5 · Hybrid LLM + RL | An LLM sets goals. A trained RL policy chooses tactical actions. The engine validates actions and uses A* for movement | Trace a goal such as finding water through action selection and execution. Compare the outcome with RL-only and LLM-only runs |
| 6 · Memory and relationships | Short- and long-term memory, spatial and social knowledge, retrieval, summarization, forgetting, discovery records, knowledge retention, trust, reputation, fear, gratitude and rivalries | A past rescue influences a later decision and can be inspected |
| 7 · Communication | Proximity, private and group dialogue, help, negotiation, promises, threats, deception, rumors, radios, transcripts, teaching, knowledge transfer and cultural transmission | Trace who heard a claim and whether a taught technique spreads beyond the original group |
| 8 · Combat and death | Attack, defense, equipment, injuries, healing, first aid, carrying injured survivors to safety, medical treatment, escape, surrender, theft, group combat, permanent death, looting and cause tracking | Reconstruct an injury or death from the event log |
| 9 · Social dynamics | Cooperation, trust, altruism, moral decisions under scarcity, alliances, betrayal, factions, leadership, loyalty, shared resources, collective planning, conflict resolution, beliefs and norms | Inspect how a group's relationships and territory changed |
| 10 · Civilization | Construction, repair, technological discovery, storage, farming, settlements, ownership, labor, trade networks, elections, voting, laws, taxation, enforcement and collapse | Study whether settlements emerge and how their institutions change over time |
| 10.5 · Invention, technology and knowledge evolution | Design, build, test, refine and teach inventions under simulated material and physical constraints | Follow a raft from a failed prototype to a usable design that another group can reproduce |
| 11 · Environment | Weather, seasons, drought, storms, floods, fire, earthquakes, radiation, temperature effects, shortages, destruction, recovery and ecosystem responses to human activity | Follow a disaster through survivor responses and compare forest regrowth after different harvesting practices |
| 12 · Research | Configurable rules and personalities, repeated runs, model comparisons, statistics, dashboards, studies of technological and societal evolution, reproducibility reports, CSV and JSON exports | Compare models across matched seeds and inspect outcomes and costs |
| 13 · Release | Profiling, memory and rendering improvements, animation, original audio, recording, reliability, security, CI/CD, Docker, cross-platform installation, licensing, contributor and research documentation, demo and GitHub release | Install from a clean checkout and reproduce a documented experiment |

## Planned v1.0 experiments

### Rescue and cooperation · Phases 2–9

Atlas collapses from dehydration. Nova has one bottle of water. Can she see
Atlas, reach him and afford to give up her last drink? Compare decisions to
help, leave or exploit him as scarcity, nearby threats, personality, past
rescues and trust change. Disable automatic supplies for these trials.
Record what Nova knew, her choice, the cost to her and whether Atlas recovered.
Distinguish sharing water from later medical treatment and evacuation.

### A world survivors can change · Phases 3–4 and 10–11

Keep the seeded starting terrain separate from each world's changes. Let
survivors fell trees, mine rock, plant fields, repair ruins, build shelters
and roads, bridge rivers and damage settlements. Update the 3D view, A*
routes, visibility and available resources as the world changes.

Verify this by building a bridge, saving and reloading, then destroying it.
A route should cross the saved bridge and reroute after its destruction.
Replay the construction and destruction from the event log. A fresh world
with the same seed should still have the original crossing conditions.

### Phase 10.5 · Invention, technology and knowledge evolution

- [ ] **10.5.1 · Recipes.** Start with known combinations such as wood and stone for an axe. Check tools, materials, labor and the resulting object's durability.
- [ ] **10.5.2 · Experimental discovery.** Model properties such as flammability, hardness, buoyancy and strength. Let agents try combinations, observe failures and remember working techniques. Test whether a survivor can discover a way to cook food using fire.
- [ ] **10.5.3 · Original designs.** Let controllers, including LLMs, propose assemblies from available parts. For a river crossing, test a raft made from logs and rope against the intended load. Let the designer revise the prototype after a failed trial.
- [ ] **10.5.4 · Knowledge transfer.** Record the inventor, design revisions, test results and who learned each technique. Test whether another survivor can rebuild the raft after the inventor leaves and whether a second settlement improves it.

The engine validates structured proposals, consumes resources and determines
outcomes using implemented rules. Agents have no access to edit the simulator
or execute arbitrary code. New designs must work within the simulated physics.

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
- Across matched worlds, how do teaching and resource scarcity affect time to
  first discovery, adoption across settlements and the survival of institutions?
  Include runs where a technology or settlement never emerges.

Record the generator version, seeds, configuration, model versions and actions
for comparisons. Review prior research before making novelty claims.

## Updating this plan

When a milestone changes, update its status, next step and current limits here.
Record the observable change under [Unreleased](CHANGELOG.md#unreleased) in
the same change set. Keep future ideas in this roadmap until implemented.
