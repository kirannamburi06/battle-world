"""Sandbox time is independent of inference time. No model server needed."""

import json
from threading import Event

import pytest

from battle_world.llm import ModelRun, Settings
from battle_world.needs import Needs
from battle_world.preview import Preview
from battle_world.world import Position


def sandbox(prefix="go to food", gate=None, calls=5):
    async def transport(settings, payload, timeout):
        if gate:
            assert gate.wait(5)
        choices = json.loads(payload["messages"][1]["content"])["actions"]
        label = next(c for c in choices if c.startswith(prefix))
        content = json.dumps(dict(action=label, reason="Keep supplies available."))
        return dict(choices=[dict(finish_reason="stop", message=dict(content=content))])

    w = Preview()
    if prefix == "go to food":
        for _ in range(6):
            w.command("unpack:BW-001,ration")
    w.ai.run = ModelRun(Settings(calls=calls), transport)
    w.command("policy:BW-001,LLM")
    return w


def finish(w):
    w.ai.pending["BW-001"][1].result(timeout=3)


def test_inference_queue_does_not_block_time_or_manual_routes():
    gate = Event()
    w = sandbox(gate=gate)
    w.command("policy:BW-002,LLM")
    w.command("goto:BW-003,261,250")
    echo = w.agents[2]
    start = echo.position
    try:
        w.advance()
        first = w.ai.pending["BW-001"][1]
        for _ in range(4):
            w.advance()
        assert w.tick == 5 and echo.position != start
        assert w.agents[0].needs.thirst == 2
        assert w.ai.pending["BW-001"][1] is first
        assert w.ai.status(w.agents[1])["thinking"] == "Queued"
        w.command("policy:BW-002,Rules")
        assert "BW-002" not in w.ai.pending
        w.command("goto:BW-001,245,256")
        assert not w.ai.pending
    finally:
        gate.set()
    first.result(timeout=3)
    w.advance()
    assert w.agents[0].position == Position(245, 256)
    assert not w.ai.history


def test_one_choice_carries_through_to_pickup():
    w = sandbox()
    atlas = w.agents[0]
    w.advance()
    finish(w)
    w.advance()
    assert w.ai.status(atlas)["goal"].startswith("go to food")
    for _ in range(10):
        w.advance()
        if atlas.decision == "Gathered a ration":
            break
    assert len(w.food) == 11 and atlas.inventory.ration == 2
    assert not w.ai.goals and w.ai.run.calls == 1
    w.command("gather:BW-001")
    assert atlas.inventory.ration == 2


@pytest.mark.parametrize("change", ["food", "urgent", "inventory"])
def test_completed_response_rechecked_before_use(change):
    w = sandbox()
    a = w.agents[0]
    w.advance()
    finish(w)
    if change == "food":
        w.food.clear()
    elif change == "urgent":
        w.auto_supply = False
        a.needs = Needs(thirst=99)
    else:
        w.command("unpack:BW-001,water")
    w.advance()
    assert a.decision == "Discarded stale choice"
    assert not a.path and not w.ai.goals
    w.advance()
    assert w.ai.pending
    w.close()


def test_new_emergency_interrupts_objective_and_reset_detaches():
    w = sandbox()
    w.advance()
    finish(w)
    w.advance()
    w.auto_supply = False
    a = w.agents[0]
    a.needs = Needs(thirst=80)
    w.advance()
    assert not w.ai.goals and not a.path
    previous = w.ai
    w.command("reset")
    assert not previous.pending
    assert w.snapshot()["inference"] is None


def test_budget_exhaustion_immediately_uses_rules():
    w = sandbox(calls=0)
    w.auto_supply = False
    w.agents[0].needs = Needs(thirst=90)
    w.advance()
    assert not w.ai.pending and w.agents[0].needs.thirst == 40
    assert w.snapshot()["inference"]["fallbacks"] == 1


def test_death_optional_and_irreversible_until_reset():
    w = Preview()
    w.command("toggle-death")
    for _ in range(4):
        w.command("injure:BW-001")
    w.advance()
    a = w.agents[0]
    assert a.dead and not a.reserved()
    w.command("toggle-death")
    w.command("unpack:BW-001,water")
    for _ in range(6):
        w.advance()
    assert a.dead and a.inventory.water == 3
    w.command("reset")
    assert not w.agents[0].dead and not w.permanent_death


def test_resource_objective_drinks_on_arrival():
    w = sandbox("go to water")
    a = w.agents[0]
    w.auto_supply = False
    a.needs = Needs(thirst=47)
    w.advance()
    finish(w)
    for _ in range(25):
        w.advance()
        if a.decision == "Drank from the bank":
            break
    assert a.needs.thirst < 20
    assert w.ai.run.calls == 1
    assert "Drank from the bank" in w.ai.history[-1]["outcome"]


def test_one_choice_walks_to_fallen_survivor_and_helps():
    from battle_world.health import Health

    w = sandbox("approach Atlas")
    w.command("policy:BW-001,Patrol")
    w.command("policy:BW-002,LLM")
    atlas, nova = w.agents[:2]
    w.auto_supply = False
    atlas.health = Health(18, 3)
    atlas.needs = Needs(thirst=100)
    nova.position = nova.home = Position(238, 256)
    w.advance()
    w.ai.pending["BW-002"][1].result(timeout=3)
    for _ in range(10):
        w.advance()
        if nova.decision == "Gave water to Atlas":
            break
    assert atlas.needs.thirst == 50
    assert w.ai.run.calls == 1
    assert "Gave water to Atlas" in w.ai.history[-1]["outcome"]
