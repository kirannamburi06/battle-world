# Battle World changelog

[Roadmap](ROADMAP.md) · [Setup and controls](README.md)

Record implemented changes under **Unreleased**, newest first. On release,
move those notes into a dated version heading and start a fresh Unreleased section.
The dates below are implementation dates from Git history.

## Unreleased

### MVP 3 · Memory, communication and exploration

- Give each sandbox survivor a bounded field journal with observation times,
  sources, nearby requests for aid, resource reports and trust gained from aid.
- Let Rules and LLM survivors revisit remembered resources. Correct stale
  food reports when the site becomes visible. Keep Last Water unchanged.
- Start the browser sandbox with half-speed hunger and thirst. Add a pace
  toggle, longer LLM scouting routes and fewer premature supply and nap choices.
- Show Rules fallback separately from the selected controller. Restore
  controller selections after a socket reconnect in the same tab.
- Add tests for expiry, sharing boundaries, hidden changes, aid, exploration,
  fallback and reconnects.

### MVP 2 · Continuous sandbox

- Mix LLM, Rules, Random and Patrol in one world. Keep time moving while
  a single background worker serves sandbox model requests.
- Share finite food caches and bank drinking with Last Water. Add manual
  gathering, drinking and optional permanent death. Hide unseen crates in fog.
- Carry a model's objective through travel and pickup, drinking or aid.
  Recheck delayed choices, interrupt obsolete plans and respect manual control.
- Show per-survivor queue status, goals and decision history. Record when
  a proposal was requested, reviewed and completed or interrupted.
- Keep Last Water synchronized for comparisons. Cover delayed replies,
  cancellation, resource use and mixed controllers in automated tests.

### MVP 2 · Local LLM decisions

- Add a local model option to Last Water and the headless runner. Each agent
  can choose from actions based on its own observation. The engine validates
  proposals again before changing the world.
- Show per-agent decisions, short explanations, engine outcomes, timing,
  reported tokens and Rules fallbacks. Record the full trace in headless JSON.
- Add bounded requests, failure handling, an optional Windows model launcher
  and tests that run independently of model availability.

### MVP 1 · Last Water

- Add a 90-tick survival trial on seed 731 with matching Rules and Random
  starts, a live field log, camera controls, summaries and a headless runner.
- Let survivors drink at visible river and lake banks. The MVP assumes
  freshwater is safe. Reject bridges, distant water and ocean tiles.
- Add twelve single-ration crates and permanent death to the trial. Disable
  manual interventions there and preserve the standard sandbox recovery rules.
- Track the v0.1.0 release separately in [MVP_ROADMAP.md](MVP_ROADMAP.md).

### Starting supplies and Phase 3 planning

- Reduce starting water from 14 to 3 bottles per survivor. Keep 7 rations
  and existing backpack limits. Starting weight falls from 8.75 to 3.25 kg.
- Update the Phase 3 roadmap to prioritize river and lake access, untreated
  water risks and purification. Plan sealed bottles as rare scavenged loot.

### Phases 2.12–2.17 · Decisions and survivor assistance

- **2.12** Route controller proposals and player orders through engine checks.
  Select Patrol, seeded Random or Rules per survivor. Existing routes continue.
- **2.13** Add goggles, scarves, belts, articulated elbows and item gestures.
  Visually separate nearby figures while retaining their simulated positions.
- **2.14** Inspect current activity, last decision, needs, backpack, personality
  and visible distress requests. Switch controllers from the inspector.
- **2.15** Test decisions under matched conditions, rejected actions, supply
  accounting, sight limits, recovery and the dashboard rescue flow.
- **2.16** Add eight social and cognitive traits. Rules weighs aid costs,
  anticipates personal needs and varies approaches using these scores.
- **2.17** Allow a nearby survivor to spend a ration or water on an incapacitated
  peer with a matching urgent need. Add an isolated, paused rescue trial.

### Phase 2.11 · Fog of war

- Add optional fog of war to the 3D viewer. Use the selected survivor’s
  current sight to draw terrain, scenery, other survivors and nameplates.
- Hide the world map, global events and other survivors’ private details.
  Block inspection and destination selection on unseen ground.
- Test perspective changes, sleep, wakefulness and return to spectator mode.

### Phase 2.10 · Vision and perception

- Give each controller a local view of terrain and survivors. Only visible
  neighbors influence sleep decisions, so overnight patrols can change.
- Block sight behind obstacles and high terrain. Adjust range for darkness,
  low energy and Navigation skill. Sleep and incapacitation interrupt sight.
- Add a **Vision** overlay with range, visible tile count and names in sight.
  Switching survivors or changing the clock updates the view while paused.

### Phase 2.9 · Skills and abilities

- **Added** · Survivors earn Navigation XP from distance traveled and Hauling
  XP from weight carried over that distance. Five levels grant up to 15% lower
  walking energy costs and 2.5 kg more backpack capacity.
- **Added** · Skill cards show progress and bonuses. World Events announces
  level changes. Controllers can read each survivor's own experience and levels.
- **Changed** · Route estimates include Navigation gains. Energy savings can
  change the timing of rest, sleep and patrols on existing seeds.
- **Tested** · XP limits, partial steps, empty packs, capacity changes,
  mid-route level gains, skill display, reset and independent progression.

### Phase 2.8 · Survivor inventories

- **Added** · Each survivor starts with seven rations and fourteen water bottles.
  Strength determines carrying capacity. Controllers can inspect read-only stock.
- **Changed** · Manual and automatic aid consume the same finite supplies.
  A depleted stack cannot relieve hunger or thirst. The dashboard shows load,
  item counts, empty-stock warnings and preview controls to adjust quantities.
- **Tested** · Exact capacity, invalid commands, independent packs, consumption,
  reset, first-day survival, depletion and restocking.

### Phase 2.7 · Sleep and recovery

- **Added** · Survivors accumulate sleep debt while awake and recover during
  naps and overnight sleep. The dashboard shows sleepiness, Sleep and Wake
  controls, a lying pose with closed eyes and a purple Zzz label.
- **Added** · Controllers can propose a nap between patrol routes. The scripted
  policy weighs sleep debt, fatigue, health, darkness, hunger, thirst and nearby
  activity. Patrols can continue overnight while others sleep.
- **Changed** · Arrival estimates include ongoing sleep. Sleep preserves
  unfinished steps while hunger and thirst continue. Damage wakes sleepers.
- **Tested** · Context-sensitive decisions, overlapping night patrols and sleep, early waking,
  interrupted routes, health interactions and dashboard controls.

### Phase 2.6 · Energy and fatigue

- **Added** · Survivors spend energy according to distance and endurance.
  Controllers can read energy, rest status and movement speed.
- **Changed** · At 25 energy or below, active survivors walk at half speed.
  Exhaustion starts a seated break. Movement resumes after full recovery.
  Arrival estimates include fatigue and automatic breaks.
- **Added** · A dashboard energy meter, fatigue warning, Rest button and
  upright sitting pose distinguish a break from incapacitation.
- **Added** · Energy gains trigger a gold glow and rising ring. The ring
  remains visible alongside healing and damage effects.
- **Tested** · Endurance costs, interrupted diagonal steps, recovery during
  injuries, manual rest, route resumption and arrival estimates.

### v1.0 roadmap expansion · Planned work

- **Updated the [roadmap](ROADMAP.md)** with personality traits, food and water
  assistance, cooperative rescue experiments, first aid and social decisions
  under scarcity.
- **Added plans** for a world survivors can change, persistent construction
  and destruction, ecosystem effects and research into how societies evolve.
- **Added Phase 10.5 · Invention, technology and knowledge evolution.** The plan
  connects crafting and material experiments to engine-tested designs, memory,
  teaching and knowledge transfer between settlements.

These changes document future work. The preview at the time of this update was Phase 2.5.

### Phase 2.5 · Hunger and thirst

- **Added** · Individual hunger and thirst meters, read-only controller observations,
  roster warnings and Eat and Drink controls. Automatic supplies are on by default
  while the preview has no resource gathering or inventory.
- **Changed** · Maximum hunger costs 1 HP per tick and maximum thirst costs 2.
  Damage stacks and interrupts healing. Supplies also work during incapacitation.
- **Tested** · Tick timing, bounds, automatic and manual aid, dehydration,
  recovery from zero HP, independent survivors and dashboard reset.

### Phase 2.4 · Health, damage and recovery

- **Added** · Each survivor starts at 100 HP. The dashboard shows a health
  bar, recovery status and a test injury control. Controllers receive read-only health.
- **Added** · Damage delays healing for three ticks. Recovery then restores
  5 HP per tick. Survivors below 25 HP hold their route until they recover.
- **Added** · Incapacitated survivors sit and their names pulse red. Brief
  red and green effects mark damage and healing. The viewer respects the
  system setting for reduced motion.
- **Tested** · Damage limits, repeated injuries, recovery timing, reset,
  dashboard updates and interrupted diagonal movement.

### Phase 2.3 · Physical attributes

- **Added** · Each survivor has fixed strength, agility and endurance scores.
  Profiles validate whole numbers from 1 through 10. Controllers receive
  read-only scores and the selected survivor card displays all three.
- **Tested** · Changing scores preserves patrol movement and manual route timing.

### Phase 2.2 · Survivor identities and personalities

- **Added** · Six stable survivor IDs and read-only profiles. The dashboard
  shows curiosity and caution and sends movement orders by ID.
- **Changed** · Curious survivors can explore farther from home. Cautious
  survivors pause more often between routes. Manual orders retain priority.
- **Changed** · Each survivor draws from a separate random stream based on
  world seed and ID. Patrols differ from Phase 2.1. Terrain generation is unchanged.

### Phase 2.1 · Agent model and controllers

- **Changed** · Each survivor has a separate agent record for its position, home,
  task, route and movement progress. Seeded patrols use a common controller
  interface that accepts an observation and proposes a destination or a wait.
- **Added** · The selected survivor shows the active controller, last tile and
  destination. A manual route temporarily overrides patrol. When it ends,
  the configured controller takes over again.

### Phase 1.16 · Advanced movement

- **Changed** · Patrols and manual routes use eight-way A* with octile distance.
  Each diagonal costs √2 units. Both adjacent side tiles must be clear.
  Survivors reserve space while crossing and finish a partial step before redirecting.
- **Added** · Movement commands report route steps, remaining distance and estimated
  ticks. The estimate assumes the route stays clear. The survivor card shows
  the last tile reached while the model moves between tile centers.
- **Improved** · Routes straighten along clear stretches. The viewer rounds turns
  inside a safe tile, rotates along the short arc and follows the moving model.

### Roadmap changes

- **Expanded v1.0 scope.** The [roadmap](ROADMAP.md) now includes a shared
  controller interface, a headless reinforcement learning (RL) environment,
  single-agent training, multi-agent reinforcement learning (MARL) and hybrid
  LLM + RL control. These milestones are planned. The current preview still
  uses scripted patrols and player commands.

### 2026-12-29

- **Changed · Wasteland overhaul.** Pinefall and its surroundings now show burned
  trees, shattered roads, damaged buildings, smoke and collapsed infrastructure.
  Wrecks and craters block movement. The bridge remains usable. Press H for
  cinematic view and Esc to return. [c83000f](https://github.com/kirannamburi06/battle-world/commit/c83000f)
- **Added · Island viewer.** Explore generated terrain in 3D, select a seed,
  navigate via the world map, inspect tiles, follow survivors and preview the
  day/night cycle. [e7ca9a9](https://github.com/kirannamburi06/battle-world/commit/e7ca9a9)
- **Added · Navigation.** Scripted patrols and manual movement commands initially used
  four-way A*. Survivors check for occupied tiles and can reroute when blocked.
  [688df35](https://github.com/kirannamburi06/battle-world/commit/688df35)
- **Added · World generation.** Seeded elevation, climate, biomes, rivers, roads,
  buildings and vegetation populate a 512 × 512 island divided into 256
  chunks of 32 × 32 tiles. [59aa262](https://github.com/kirannamburi06/battle-world/commit/59aa262)
- **Added · Coordinates.** The simulation validates positions and boundaries.
  Clicking terrain reports the corresponding world coordinates, even after the
  camera rotates. [58deb89](https://github.com/kirannamburi06/battle-world/commit/58deb89)
- **Added · First playable preview.** Six scripted survivors, a local Python
  server, live WebSocket updates, a React and Three.js dashboard, playback
  controls, a Windows launcher and automated tests.
  [50e8812](https://github.com/kirannamburi06/battle-world/commit/50e8812)
