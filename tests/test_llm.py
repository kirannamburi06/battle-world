"""Model integration tests never require a running server or an API key."""

import json
from dataclasses import replace
from random import Random

import pytest

from battle_world.controllers import RuleController, Wait
from battle_world.demo import Survival
from battle_world.llm import ModelRun, Settings, options, request_body
from battle_world.world import Position


def nova():
    world = Survival()
    agent = world.agents[1]
    return agent.observe(1, 481, vision=world.vision(agent))


def response(content):
    return {
        "choices": [
            {"finish_reason": "stop", "message": {"content": json.dumps(content)}}
        ],
        "usage": {"total_tokens": 52},
    }


async def stub(settings, body, timeout):
    assert "private-key" not in json.dumps(body)
    assert 0 < timeout <= 7
    return response({"action": "wait", "reason": "Watch the crossing."})


def test_local_choice_and_shared_budget():
    run = ModelRun(Settings(key="private-key", calls=1), stub)
    obs = nova()
    assert isinstance(run.choose(obs, RuleController(Random(1))), Wait)
    run.choose(obs, RuleController(Random(1)))
    snap = run.snapshot()
    assert snap["calls"] == snap["accepted"] == 1 and snap["tokens"] == 52
    assert snap["fallbacks"] == 1
    assert snap["records"][-1]["reason"] == "Run request limit"
    assert "private-key" not in json.dumps(snap) + repr(run.settings)


def test_perception_and_targets():
    obs = nova()
    assert any("Atlas" in label for label in options(obs))
    blind = replace(obs, vision=replace(obs.vision, contacts=(), food=()))
    payload = request_body(blind, options(blind), "test")
    assert "Atlas" not in json.dumps(payload)
    assert "go to food" not in json.dumps(payload)
    hidden = replace(blind, vision=replace(blind.vision, food=(Position(500, 500),)))
    assert not any("500" in label for label in options(hidden))
    assert "cells" not in json.dumps(payload)


@pytest.mark.parametrize(
    "bad",
    [
        {"action": "execute", "reason": "outside allowed choices"},
        {"action": "wait", "reason": " "},
        {"action": "wait", "reason": "x" * 161},
        {"action": "wait", "reason": "short", "destination": [500, 500]},
        {"action": [], "reason": "short"},
        None,
    ],
)
def test_rejects_invalid_replies(bad):
    async def invalid(*args):
        return response(bad)

    run = ModelRun(Settings(), invalid)
    obs = nova()
    assert run.choose(obs, RuleController(Random(3))) == RuleController(
        Random(3)
    ).decide(obs)
    assert run.invalid == 1 and run.accepted == 0 and run.tokens == 52


@pytest.mark.parametrize("error", [TimeoutError, OSError])
def test_two_failures_stop_calls(error):
    async def broken(*args):
        raise error("do not expose secrets")

    run = ModelRun(Settings(), broken)
    for _ in range(3):
        run.choose(nova(), RuleController(Random(1)))
    assert run.calls == 2 and run.blocked
    assert run.snapshot()["fallbacks"] == 3
    assert "secrets" not in json.dumps(run.snapshot())


@pytest.mark.parametrize(
    "url",
    [
        "http://example.org:80",
        "http://x@127.0.0.1:81",
        "file:///etc/test",
        "http://127.0.0.1:8097/v1?key=abc",
    ],
)
def test_loopback_only(url):
    with pytest.raises(ValueError):
        Settings(url=url)


def test_engine_rechecks_and_records_every_action(monkeypatch):
    monkeypatch.setenv("BW_LLM_CALLS", "1")
    world = Survival("LLM")
    world.model_run.transport = stub
    world.advance()
    report = world.snapshot()["inference"]
    assert report["accepted"] == 1 and report["fallbacks"] == 4
    assert report["records"][0]["outcome"] == "Waiting"
    assert all(r["outcome"] for r in report["records"])
    world.command("reset")
    assert world.model_run.records == [] and world.model_run.calls == 0


def test_offline_matches_rules(monkeypatch):
    monkeypatch.setenv("BW_LLM_CALLS", "0")
    paired = Survival("LLM"), Survival("Rules")
    for world in paired:
        while not world.finished:
            world.advance()
    assert paired[0].history == paired[1].history
    assert paired[0].model_run.calls == 0
    assert paired[0].summary()["hp"] == paired[1].summary()["hp"]
