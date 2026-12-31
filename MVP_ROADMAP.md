# Battle World · MVP v0.1.0

**Goal.** A reviewer can run a six-survivor experiment, see why agents
act, compare controller outcomes and reproduce the reported numbers.
[Long-term v1.0 roadmap](ROADMAP.md) · [Setup](README.md)

## 1 · Autonomous survival · complete

[Last Water](http://127.0.0.1:8000/?survival=Rules) · [Headless runner](src/battle_world/demo.py)

Seed 731 uses finite rations and unlimited freshwater. Only the challenge
uses permanent death. The next milestone is MVP 2, LLM integration.

- [x] Let survivors find visible river or lake banks, approach using A*
  and drink. Reject distant, hidden, ocean and bridge sources.
- [x] Place finite food caches on walkable tiles. Show them in 3D, respect
  fog and inventory capacity and remove a ration exactly once per pickup.
- [x] Run a bounded challenge with no manual supplies. Let a survivor
  approach and aid a fallen peer. Distinguish recoverable injury from death.
- [x] Show progress, events, results and restart. Verify both controllers
  on matching starts and include a browser test and headless run.

## 2 · LLM integration

- [ ] Provide a server-side configurable model adapter. Keep credentials in
  environment variables. Keep the simulation usable without credentials.
- [ ] Send only permitted observations and legal action candidates. Require
  a structured choice and a concise user-facing explanation. Revalidate
  before execution. Limit deadlines, retries, tokens and spend per run.
- [ ] Record model ID, latency, usage, invalid responses and explicit Rules
  fallbacks. Test against a stub and verify a real model run separately.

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

- [ ] Add a decision timeline, model explanations, conversations, comparison
  charts and a portable replay. Label prerecorded runs and live sessions.

## 6 · Release

- [ ] Verify clean installation, Docker setup, CI, secrets handling and tests.
- [ ] Publish setup, architecture, screenshots, demo recording and measured
  results. Prepare a résumé entry and tag v0.1.0 after approval.

Contamination, purification, crafting, RL/MARL and civilization remain on
the full roadmap. Document shortcuts before claiming a milestone.
