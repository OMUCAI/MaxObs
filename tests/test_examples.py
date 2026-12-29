"""The numbers stated in the paper."""
import os
import sys

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "examples"))
import agv
import loading_cell as cell
import maxobs
from maxobs import is_nonblocking, statenum, transnum


@pytest.fixture
def loading_cell(tmp_path):
    maxobs.init(str(tmp_path / "cell"))
    cell.create()


@pytest.fixture
def vehicles(tmp_path):
    maxobs.init(str(tmp_path / "agv"))
    agv.create()


def test_algorithm_1_gives_blocking_supervisors(loading_cell):
    for preferred, arm in ((1, 1), (3, 2)):            # events c1 and c2 have the numbers 1 and 3
        V = maxobs.maxconobs_closed("SUP", "PLANT", "SPEC", cell.NULL, prefer=lambda s: preferred if preferred in s else min(s))
        assert cell.arms(V, 6) == [arm] * 6 and len(V) == 2 and not is_nonblocking("SUP")


def test_algorithm_2_deletes_nothing_in_the_loading_cell(loading_cell):
    F = maxobs.family("PLANT", "SPEC", cell.NULL)
    assert len(F.D) == F.n_ambient == 3 and F.n_estimates == 2


def test_algorithm_3_uses_the_arms_in_turn(loading_cell):
    F = maxobs.family("PLANT", "SPEC", cell.NULL)
    V = maxobs.maxconobs("SUP", "PLANT", "SPEC", cell.NULL, prefer=cell.paper_choice(F))
    assert cell.arms(V, 8) == [1, 2] * 4 and len(V) == 3
    assert (statenum("SUP"), transnum("SUP")) == (10, 18) and is_nonblocking("SUP")


def test_all_choices(loading_cell):
    assert len(cell.all_results_of_algorithm_1()) == 4
    assert len(cell.all_results_of_algorithm_3()) == 12


def test_relative_observability_gives_nothing(loading_cell):
    maxobs.supconrobs("ROBS", "PLANT", "SPEC", cell.NULL)
    assert statenum("ROBS") == 0


def test_agv_table(vehicles):
    r = agv.run([11, 13])
    assert (r["estimates"], r["decisions"], r["ambient sets"], r["viable"], r["triples"]) == (4369, 13097, 4406, 4399, 1476)
    assert (r["V/G states"], r["V/G transitions"]) == (1538, 3990)
    assert (r["sup CO states"], r["sup CO transitions"]) == (1, 0)
    maxobs.maxconobs("SUP", "PLANT", "K", [11, 13])
    assert (statenum("SUP"), transnum("SUP")) == (1538, 3990) and is_nonblocking("SUP")


def test_supconrobs(vehicles):
    for null, update, result in (([43, 53], False, (1432, 3349)), ([13, 21, 43], False, (1, 0)),
                                 ([13, 21, 43], True, (3684, 8944))):
        maxobs.supconrobs("ROBS", "PLANT", "K", null, update_ambient=update)
        assert (statenum("ROBS"), transnum("ROBS")) == result
