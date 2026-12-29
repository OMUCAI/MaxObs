"""Compatibility with PiTCT.  These tests are skipped if PiTCT is not installed (pip install pitct)."""
import os
import sys

import pytest

pitct = pytest.importorskip("pitct")
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "examples"))
import agv
import maxobs
from maxobs.automata import included

MODELS = [
    (4, [(0, 11, 1), (1, 10, 0), (1, 12, 2), (2, 13, 0), (0, 15, 3), (3, 1021, 3)], [0, 1]),
    (4, [(0, "run", 1, "c"), (1, "finish", 0, "u"), (1, "broken", 2, "u"), (2, "repaired", 0, "c")], [0, 1]),
    (3, [("idle", "run", "running", "c"), ("running", "finish", "idle", "u"), ("running", "broken", "down", "u")], ["idle"]),
    (20, [(i, 11, (i + 1) % 20) for i in range(20)], list(range(20))),
    (1, [], [0]),
]


@pytest.mark.parametrize("model", MODELS)
def test_same_files(tmp_path, model):
    maxobs.init(str(tmp_path / "des"))
    maxobs.create("A", *model)
    pitct.create("B", *model)
    folder = tmp_path / "des"
    assert (folder / "A.DES").read_bytes() == (folder / "B.DES").read_bytes()
    for name in "AB":
        assert maxobs.statenum(name) == pitct.statenum(name)
        assert maxobs.transnum(name) == pitct.transnum(name)
        assert maxobs.marker(name) == pitct.marker(name)
        assert maxobs.events(name) == sorted(pitct.events(name), key=maxobs.events(name).index)


def same_language(a, b):
    a, b = maxobs.des.read(a)[0], maxobs.des.read(b)[0]
    return included(a, b) and included(b, a)


def test_agv_with_models_made_by_pitct(tmp_path):
    pitct.init(str(tmp_path / "des"))
    for name, (n, transitions) in {**agv.VEHICLES, **agv.SPECIFICATIONS}.items():
        pitct.create(name, n, transitions, [0])
    pitct.sync("PLANT", *agv.VEHICLES)
    pitct.sync("SPEC", *agv.SPECIFICATIONS)
    pitct.supcon("K", "PLANT", "SPEC")
    assert pitct.statenum("K") == 4406
    maxobs.sync("PLANT2", *agv.VEHICLES)
    maxobs.sync("SPEC2", *agv.SPECIFICATIONS)
    maxobs.supcon("K2", "PLANT2", "SPEC2")
    assert same_language("PLANT", "PLANT2") and same_language("K", "K2")
    # the result of MaxObs is read by PiTCT
    maxobs.maxconobs("SUP", "PLANT", "K", [11, 13])
    assert pitct.is_nonblocking("SUP") and pitct.statenum("SUP") == maxobs.statenum("SUP") > 1
    # supconrobs of both packages
    pitct.supconrobs("R", "PLANT", "K", [11, 13])
    maxobs.supconrobs("R2", "PLANT", "K", [11, 13], update_ambient=True)
    assert same_language("R", "R2")
