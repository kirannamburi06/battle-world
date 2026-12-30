from dataclasses import replace
from random import Random

import pytest

from battle_world.controllers import (
    Assist,
    Consume,
    MoveTo,
    RandomController,
    RuleController,
)
from battle_world.health import Health
from battle_world.inventory import Item
from battle_world.needs import Needs
from battle_world.preview import Preview
from battle_world.world import Position


def trial():
    sim = Preview()
    sim.rescue_trial()
    return sim, *sim.agents[:2]


def test_trial_and_recovery():
    sim, a, n = trial()
    original = a.inventory
    sim.command("step")
    assert n.decision == "Gave water to Atlas"
    assert n.inventory.water == 13 and a.inventory == original
    assert a.needs.thirst == 50 and a.health == Health(8, 3)
    assert n.gesture == "give-water" and a.gesture == "receive-water"
    for _ in range(7):
        sim.advance()
    assert a.health == Health(28)
    sim.command("reset")
    assert sim.auto_supply and sim.agents[1].inventory.water == 14
    assert sim.agents[1].controller.label == "Patrol"


def test_manual_ration_rechecks_and_spends_only_once():
    sim, a, n = trial()
    a.needs = Needs(hunger=99)
    sim.command("assist:BW-002,BW-001,water")
    assert n.inventory.water == 14
    sim.command("assist:BW-002,BW-001,ration")
    assert a.needs.hunger == 49 and n.inventory.ration == 6
    sim.command("assist:BW-002,BW-001,ration")
    assert n.inventory.ration == 6
    second = sim.agents[2]
    second.position = Position(243, 256)
    sim.execute(second, Assist(a.profile.id, Item.RATION))
    assert second.inventory.ration == 7 and a.needs.hunger == 49


@pytest.mark.parametrize(
    "case", ["empty", "hidden", "far", "down", "asleep", "healthy", "self", "resting"]
)
def test_invalid_aid_preserves_both_inventories(case):
    sim, a, n = trial()
    if case == "empty":
        n.inventory = replace(n.inventory, water=0)
    if case == "hidden":
        n.position = Position(227, 246)
        sim.minutes = 1200
    if case == "far":
        n.position = Position(227, 246)
    if case == "down":
        n.health = Health(5)
    if case == "healthy":
        a.health = Health()
    if case == "asleep":
        n.sleep = replace(n.sleep, debt=10, asleep=True)
    if case == "resting":
        n.energy = replace(n.energy, level=20, resting=True)
    if case == "hidden":
        assert not sim.vision(n).contacts or not any(
            c.id == a.profile.id for c in sim.vision(n).contacts
        )
    before = a.needs, a.inventory, n.inventory
    sim.execute(n, Assist(n.profile.id if case == "self" else a.profile.id, Item.WATER))
    assert before == (a.needs, a.inventory, n.inventory)
    assert n.sequence == 0


def test_controller_switch_and_seed():
    runs = []
    for _ in range(2):
        sim = Preview()
        sim.command("policy:BW-001,Random")
        first = sim.agents[0]
        assert isinstance(first.controller, RandomController)
        sim.command("policy:BW-001,Unknown")
        assert isinstance(first.controller, RandomController)
        history = []
        for _ in range(12):
            sim.advance()
            history.append((first.position, first.decision))
        runs.append(history)
    assert runs[0] == runs[1] and len(set(runs[0])) > 1


def test_rules_self_preservation_and_approach():
    sim, a, n = trial()
    n.position = Position(227, 246)
    o = n.observe(0, 480, vision=sim.vision(n))
    move = n.controller.decide(o)
    assert isinstance(move, MoveTo)
    assert (
        max(
            abs(move.destination.x - a.position.x),
            abs(move.destination.y - a.position.y),
        )
        == 1
    )
    assert n.controller.decide(replace(o, needs=Needs(thirst=90))) == Consume(
        Item.WATER
    )
    sim.execute(n, object())
    assert n.decision == "Invalid action" and not n.path
    sim.execute(n, Consume("water"))
    assert n.inventory.water == 14


@pytest.mark.parametrize(
    "trait", ["empathy", "generosity", "aggression", "loyalty", "selfishness", "trust"]
)
def test_one_social_trait_can_change_the_same_choice(trait):
    sim, a, n = trial()
    o = n.observe(0, 480, vision=sim.vision(n))
    # Neutral scores balance the costs when the helper is 50% thirsty.
    o = replace(o, needs=Needs(thirst=50))
    results = []
    for level in [1, 10]:
        values = dict.fromkeys(
            [
                "empathy",
                "generosity",
                "aggression",
                "loyalty",
                "selfishness",
                "trust",
                "caution",
            ],
            5,
        )
        values[trait] = level
        p = replace(o.profile, personality=replace(o.profile.personality, **values))
        answer = RuleController(Random(1)).decide(replace(o, profile=p))
        results.append(isinstance(answer, Assist))
    assert results == (
        [True, False] if trait in ("aggression", "selfishness") else [False, True]
    )


def test_intelligence_and_creativity_in_same_world():
    sim, a, n = trial()
    n.position = Position(227, 246)
    o = n.observe(0, 480, vision=sim.vision(n))

    def decide(intelligence, creativity, thirst, seed=0):
        traits = replace(
            o.profile.personality, intelligence=intelligence, creativity=creativity
        )
        return RuleController(Random(seed)).decide(
            replace(
                o,
                profile=replace(o.profile, personality=traits),
                needs=Needs(thirst=thirst),
            )
        )

    assert decide(10, 1, 65) == Consume(Item.WATER)
    assert isinstance(decide(1, 1, 65), MoveTo)
    assert len({decide(1, 1, 0, i) for i in range(20)}) == 1
    assert len({decide(1, 10, 0, i) for i in range(20)}) > 1


def test_rules_rest_without_distress():
    sim = Preview()
    a = sim.agents[0]
    sim.command("policy:BW-001,Rules")
    a.energy = replace(a.energy, level=20)
    sim.advance()
    assert a.energy.resting
