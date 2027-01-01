# Battle World · MVP v0.1.0

**Goal.** A reviewer can run a six-survivor experiment, see why agents
act, compare controller outcomes and reproduce the reported numbers.
[Long-term v1.0 roadmap](ROADMAP.md) · [Setup](README.md)

## 1 · Autonomous survival · complete

[Last Water](http://127.0.0.1:8000/?survival=Rules) · [Headless runner](src/battle_world/demo.py)

Seed 731 uses finite rations and unlimited freshwater. Permanent death is mandatory
in Last Water and optional in the sandbox. See MVP 2 for local language model control.

- [x] Let survivors find visible river or lake banks, approach using A*
  and drink. Reject distant, hidden, ocean and bridge sources.
- [x] Place finite food caches on walkable tiles. Show them in 3D, respect
  fog and inventory capacity and remove a ration exactly once per pickup.
- [x] Run a bounded challenge with no manual supplies. Let a survivor
  approach and aid a fallen peer. Distinguish recoverable injury from death.
- [x] Show progress, events, results and restart. Verify both controllers
  on matching starts and include a browser test and headless run.

## 2 · LLM integration and continuous play · complete

[Local LLM trial](http://127.0.0.1:8000/?survival=LLM) · [Model setup](README.md#local-llm-trial)

Verified a real Qwen run and tested invalid responses with stubs. This
milestone supports a loopback endpoint with no direct paid API calls.
Next up is bounded memory and communication.

- [x] Provide a server-side configurable model adapter. Keep credentials in
  environment variables. Keep the simulation usable without credentials.
- [x] Send only permitted observations and legal action candidates. Require
  a structured choice and a concise user-facing explanation. Revalidate
  before execution. Limit deadlines, retries, tokens and spend per run.
- [x] Record model ID, latency, usage, invalid responses and explicit Rules
  fallbacks. Test against a stub and verify a real model run separately.

### Continuous sandbox

[Open sandbox](http://127.0.0.1:8000/) · [Decision queue](src/battle_world/sandbox_ai.py)

- [x] **2.1** Select LLM control for individual survivors in the Inspector.
- [x] **2.2** Share seeded food caches, freshwater, inventory and aid rules
  with Last Water. Show crates through the selected survivor's fog of war.
- [x] **2.3** Request inference in the background using immutable observations.
- [x] **2.4** Serialize sandbox inference on one CPU worker. Limit each survivor
  to one pending choice and detach obsolete requests.
- [x] **2.5** Advance time, needs, sleep and other survivors independently.
- [x] **2.6** Carry food, water and rescue objectives through travel and arrival.
  Interrupt on lost targets, new emergencies or player intervention.
- [x] **2.7** Check fresh observations and engine constraints before applying
  delayed choices. Discard stale responses and reconsider.
- [x] **2.8** Show queue status, objective, explanation, request and review
  ticks, engine result, model usage and explicit fallbacks.
- [x] **2.9** Mix Patrol, Rules, Random and LLM. Allow optional permanent
  death while preserving recoverable injuries by default.
- [x] **2.10** Test concurrent play with delayed responses and a live local
  model. Preserve synchronized Last Water trials for controlled comparisons.

Sandbox decisions depend on inference speed. Use the fixed trial for
comparisons. Multi-seed benchmarking remains in MVP 4.

## 3 · Memory and communication

- [ ] Add bounded, timestamped memories of visited water and depleted food.
- [ ] Support nearby requests for help, location sharing and trust changes
  after aid. Test stale information and prevent access to hidden facts.

## 4 · Benchmarking

- [ ] Run Random, Rules and LLM on matching initial states across multiple
  held-out seeds. Record engine version, policy settings, observation limits,
  fixed tick budgets, model version, prompts and repetitions.
- [ ] Export per-run JSON and CSV with survival time, survivors, total HP,
  resource use, successful rescues, coverage, inference latency and cost.
- [ ] Compare distributions and failure counts. Report fallback runs separately.
  Keep traces because a seed alone cannot reproduce remote model output.
  One demonstration seed cannot establish a policy advantage.

## 5 · Presentation

- [ ] Extend the decision panel with a timeline, conversations, comparison
  charts and a portable replay. Label prerecorded runs and live sessions.

## 6 · Release

- [ ] Verify clean installation, Docker setup, CI, secrets handling and tests.
- [ ] Publish setup, architecture, screenshots, demo recording and measured
  results. Prepare a résumé entry and tag v0.1.0 after approval.

Contamination, purification, crafting, RL/MARL and civilization remain on
the full roadmap. Document shortcuts before claiming a milestone.
