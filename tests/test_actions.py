from dataclasses import replace

from battle_world.controllers import (
    RandomController,
)
from battle_world.preview import Preview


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


def test_rules_rest_without_distress():
    sim = Preview()
    a = sim.agents[0]
    sim.command("policy:BW-001,Rules")
    a.energy = replace(a.energy, level=20)
    sim.advance()
    assert a.energy.resting
