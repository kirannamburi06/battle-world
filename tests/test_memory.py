"""Personal knowledge, communication, and exploration pacing."""

import json
from dataclasses import replace
from random import Random

from battle_world.controllers import MoveTo, RuleController, distance
from battle_world.llm import options, request_body
from battle_world.memory import MAX_AGE, MAX_NOTES, Journal, Note
from battle_world.needs import Needs
from battle_world.preview import Preview
from battle_world.vision import Contact, Vision
from battle_world.world import Position


def test_finite_memory_expires_and_is_detached():
    j = Journal()
    for i in range(MAX_NOTES + 3):
        j.write(Note("Food", Position(i, 1), i))
    old = j.read()
    assert len(old.notes) == MAX_NOTES and old.notes[0].tick == 3
    j.observe(Vision(Position(0, 0)), MAX_AGE + MAX_NOTES + 3)
    assert not j.notes and old.notes


def test_hidden_depletion_requires_evidence():
    w = Preview()
    a = w.agents[0]
    v = w.vision(a)
    p = v.food[0]
    j = a.journal
    j.observe(v, 1)
    w.food.remove(p)
    j.observe(Vision(a.position), 2)
    assert p in [n.point for n in j.read().recall("Food")]
    j.observe(w.vision(a), 3)
    assert p in [n.point for n in j.read().recall("Depleted")]
    assert p not in [n.point for n in j.read().recall("Food")]


def test_nearby_report_preserves_timestamp_and_cannot_relay():
    w = Preview()
    a, b, c = w.agents[:3]
    p = Position(70, 90)
    a.journal.write(Note("Food", p, 3))
    contact = Contact(a.profile.id, a.name, a.position, "active")
    v = Vision(b.position, contacts=(contact,))
    b.journal.hear(a, v, 5)
    assert not b.journal.notes
    v = Vision(a.position)
    b.journal.hear(a, v, 5)
    assert not b.journal.notes
    b.journal.hear(a, replace(v, contacts=(contact,)), 5)
    assert b.journal.read().notes == (Note("Food", p, 3, "Atlas"),)
    c.journal.hear(
        b,
        Vision(
            b.position, contacts=(Contact(b.profile.id, b.name, b.position, "active"),)
        ),
        6,
    )
    assert not c.journal.notes
    b.journal.observe(v, 4 + MAX_AGE)
    assert not b.journal.notes


def test_distress_and_trust_require_successful_aid():
    w = Preview()
    w.rescue_trial()
    atlas, nova = w.agents[:2]
    w.command("assist:BW-002,BW-001,ration")
    assert not atlas.journal.trust
    w.advance()
    assert atlas.journal.trust == {"Nova": 1}
    assert any("Atlas needs water" in m for m in nova.journal.read().messages)
    assert not nova.journal.trust
    w.command("reset")
    assert not w.agents[0].journal.trust


def test_recall_can_guide_both_controllers_without_leaking_current_state():
    w = Preview()
    a = w.agents[0]
    p = Position(100, 100)
    a.journal.write(Note("Bank", p, 1, water=Position(100, 101)))
    a.inventory = replace(a.inventory, water=0)
    a.needs = Needs(thirst=90)
    obs = a.observe(5, 485)
    assert RuleController(Random(1)).decide(obs) == MoveTo(p)
    assert options(obs)["return to bank (100,100)"] == MoveTo(p)
    prompt = json.loads(
        request_body(obs, options(obs), "test")["messages"][1]["content"]
    )
    assert prompt["field_notes"] == [["Bank", 100, 100, 1, "Self"]]
    assert not w.agents[1].journal.notes
    a.journal.observe(Vision(a.position), MAX_AGE + 2)
    assert MoveTo(p) not in options(a.observe(300, 780)).values()


def test_scouting_choices_and_relaxed_pace():
    w = Preview(relaxed=True)
    a = w.agents[0]
    obs = a.observe(1, 481, vision=w.vision(a))
    choices = options(replace(obs, needs=Needs(1, 1)))
    assert not any("food" in s or "drink" in s or "water" in s for s in choices)
    assert (
        sum(
            isinstance(m, MoveTo) and distance(a.position, m.destination) > 1
            for m in choices.values()
        )
        >= 2
    )
    for _ in range(8):
        w.advance()
    assert a.needs == Needs(1, 2)
    w.command("toggle-pace")
    for _ in range(8):
        w.advance()
    assert a.needs == Needs(3, 6)


def test_all_llm_assignments_survive_budget_fallback(monkeypatch):
    monkeypatch.setenv("BW_LLM_CALLS", "0")
    w = Preview()
    for a in w.agents:
        w.command("policy:" + a.profile.id + ",LLM")
    for _ in range(5):
        w.advance()
    for row in w.snapshot()["agents"]:
        assert row["policy"] == "LLM"
        assert row["fallback"] == "Run request limit"


def test_visiting_real_bank_creates_first_hand_note():
    from battle_world.controllers import banks

    w = Preview()
    a = w.agents[0]
    obs = a.observe(1, 481, vision=w.vision(a))
    bank, source = next(banks(obs))
    a.position = bank
    a.journal.observe(w.vision(a), 2)
    record = next(a.journal.read().recall("Bank"))
    assert record.point == bank and record.water == source and record.tick == 2
    assert record.source == "Self"


def test_old_report_cannot_override_newer_depletion():
    w = Preview()
    a, b = w.agents[:2]
    point = Position(100, 100)
    a.journal.write(Note("Food", point, 1))
    b.journal.write(Note("Depleted", point, 4))
    view = Vision(
        a.position, contacts=(Contact(a.profile.id, a.name, a.position, "active"),)
    )
    b.journal.hear(a, view, 5)
    assert not list(b.journal.read().recall("Food"))
    assert not b.journal.messages
    a.journal.write(Note("Bank", Position(100, 101), 6, water=point))
    b.journal.hear(a, view, 6)
    assert b.journal.messages
    b.journal.observe(view, 7 + MAX_AGE)
    assert not b.journal.messages
