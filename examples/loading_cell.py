"""The loading cell: running example of the paper (Examples 1-5, Figs. 4-8).   python examples/loading_cell.py"""
import maxobs
from maxobs.general import serve

NULL = ["p1", "p2", "c1", "c2"]                       # only event l (the pallet leaves) is observable

PLANT = [("0", "p1", "A", "u"), ("0", "p2", "B", "u"), ("0", "l", "0", "u"),
         ("A", "c1", "A1", "c"), ("A", "c2", "A2", "c"), ("A", "l", "A", "u"),
         ("B", "c1", "B1", "c"), ("B", "c2", "B2", "c"), ("B", "l", "B", "u"),
         ("A1", "c2", "x", "c"), ("A1", "l", "0", "u"), ("A2", "c1", "x", "c"), ("A2", "l", "A", "u"),
         ("B1", "c2", "x", "c"), ("B1", "l", "B", "u"), ("B2", "c1", "x", "c"), ("B2", "l", "0", "u")]
SPEC = [t for t in PLANT if t[2] != "x"]              # no collision


def create():
    maxobs.create("PLANT", 8, PLANT, ["0"])
    maxobs.create("SPEC", 7, SPEC, ["0", "A", "B", "A1", "B1", "A2", "B2"])


def arms(V, pallets):
    """The arm that V enables for each of the first pallets."""
    return [2 if "c2" in V(["l"] * k) else 1 for k in range(pallets)]


def paper_choice(F):
    """Line 3 of Algorithm 3 as in Example 5: where both arms are possible, arm 1 for the first pallet, then arm 2."""
    c1, c2 = 1, 3                                     # numbers of the controllable events c1 and c2

    def prefer(candidates, y, h):
        first = c1 if len(y) == 1 else c2
        return max(candidates, key=lambda R: first in F.D[R])
    return prefer


def every_choice(run):
    """run(choose) for every possible sequence of choices, where choose(options) returns one of the options."""
    script = []
    while True:
        taken = []                                    # [index of the option taken, number of options]

        def choose(options):
            options = sorted(options, key=lambda o: sorted(o) if isinstance(o, frozenset) else o)
            taken.append([script[len(taken)] if len(taken) < len(script) else 0, len(options)])
            return options[taken[-1][0]]
        yield run(choose)
        while taken and taken[-1][0] + 1 == taken[-1][1]:
            taken.pop()
        if not taken:
            return
        script = [i for i, _ in taken[:-1]] + [taken[-1][0] + 1]


def all_results_of_algorithm_1(pallets=12):
    """The different supervisors that Algorithm 1 may return, as sequences of arms."""
    return sorted({tuple(arms(V, pallets)) for V in every_choice(
        lambda choose: maxobs.maxconobs_closed("SUP1", "PLANT", "SPEC", NULL, prefer=choose))})


def all_results_of_algorithm_3(pallets=24):
    """The different supervisors that Algorithm 3 may return, as sequences of arms."""
    F = maxobs.family("PLANT", "SPEC", NULL)
    number = {e: maxobs.names.NameConverter.event_encode(e, create=False) for e in ("l", "c2")}

    def sequence(V):
        return tuple(2 if number["c2"] in V([number["l"]] * k) else 1 for k in range(pallets))
    return sorted({sequence(V) for V in every_choice(
        lambda choose: serve(F, lambda sets, y, h: choose(sets), choose))})


if __name__ == "__main__":
    maxobs.init("des", overwrite=True)
    create()
    # Algorithm 1: maximally permissive, but blocking
    V = maxobs.maxconobs_closed("SUP1", "PLANT", "SPEC", NULL)
    print("Algorithm 1, arms:", arms(V, 8), " nonblocking:", maxobs.is_nonblocking("SUP1"))
    # Algorithm 2
    F = maxobs.family("PLANT", "SPEC", NULL)
    state = dict(enumerate(maxobs.names.NameConverter.state_encode_dict["PLANT"].values()))
    show = lambda R: "{" + ",".join(sorted(state[F.plant.pairs[x][0]] for x in R)) + "}"
    for y, sets in F.ambient.items():
        print("Algorithm 2, estimate", show(y), "has the viable ambient sets", ", ".join(map(show, sets)))
    # Algorithm 3 with the choices of Example 5
    V = maxobs.maxconobs("SUP", "PLANT", "SPEC", NULL, prefer=paper_choice(F))
    print("Algorithm 3, arms:", arms(V, 8), " states of the supervisor:", len(V))
    print("closed loop:", maxobs.statenum("SUP"), "states,", maxobs.transnum("SUP"), "transitions,",
          "nonblocking:", maxobs.is_nonblocking("SUP"))
    print("different results of Algorithm 1:", len(all_results_of_algorithm_1()),
          " of Algorithm 3:", len(all_results_of_algorithm_3()))
    maxobs.supconrobs("ROBS", "PLANT", "SPEC", NULL)
    print("sup CO(K):", maxobs.statenum("ROBS") or "empty")
