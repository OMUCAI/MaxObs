"""Five automated guided vehicles: Table II of the paper.   python examples/agv.py [--repeat 10] [--csv table2.csv]

Models: W. M. Wonham and K. Cai, Supervisory Control of Discrete-Event Systems, Springer, 2019, Section 4.7.
"""
import argparse
import csv
import platform
import statistics
import time

import maxobs
from maxobs.algorithms import load
from maxobs.automata import included, count_strings, minimize, nonblocking, size
from maxobs.common import loop, reach
from maxobs.general import Family, serve
from maxobs.relative import sup_co

VEHICLES = {
    "AGV1": (4, [(0, 11, 1), (1, 10, 2), (2, 13, 3), (3, 12, 0)]),
    "AGV2": (8, [(0, 21, 1), (1, 18, 2), (2, 20, 3), (3, 22, 4), (4, 23, 5), (5, 24, 6), (6, 26, 7), (7, 28, 0)]),
    "AGV3": (4, [(0, 33, 1), (1, 34, 2), (2, 31, 3), (3, 32, 0)]),
    "AGV4": (6, [(0, 41, 1), (1, 40, 2), (2, 42, 3), (3, 43, 4), (4, 44, 5), (5, 46, 0)]),
    "AGV5": (4, [(0, 51, 1), (1, 50, 2), (2, 53, 3), (3, 52, 0)]),
}


def zone(first, second):
    """At most one of two vehicles in the zone; each argument is (events entering, events leaving)."""
    t = []
    for state, (enter, leave) in ((1, first), (2, second)):
        t += [(0, e, state) for e in enter] + [(state, e, 0) for e in leave]
    return 3, t


def buffer(fill, empty):
    return 2, [(0, fill, 1), (1, empty, 0)]


SPECIFICATIONS = {
    "Z1": zone(([11, 13], [10, 12]), ([20, 23], [22, 24])),
    "Z2": zone(([18, 24], [20, 26]), ([31, 33], [32, 34])),
    "Z3": zone(([21, 26], [18, 28]), ([41, 44], [40, 46])),
    "Z4": zone(([40, 43], [42, 44]), ([51, 53], [50, 52])),
    "WS13": buffer(32, 50), "WS14": buffer(46, 50), "WS2": buffer(12, 34), "WS3": buffer(28, 42),
    "IPS": (3, [(0, 10, 1), (1, 13, 0), (0, 22, 2), (2, 23, 0)]),
}
CONTROLLABLE = [11, 13, 21, 23, 31, 33, 41, 43, 51, 53]
CASES = [[13], [31, 43], [43, 53], [11, 13], CONTROLLABLE, [21]]


def create():
    """PLANT: the five vehicles.  K: behavior of the maximally permissive nonblocking supervisor under full observation."""
    for name, (n, transitions) in {**VEHICLES, **SPECIFICATIONS}.items():
        maxobs.create(name, n, transitions, [0])
    maxobs.sync("PLANT", *VEHICLES)
    maxobs.sync("SPEC", *SPECIFICATIONS)
    maxobs.supcon("K", "PLANT", "SPEC")


def decisions(fam):
    """Pairs of an estimate and a legal control decision: what an all-inclusive structure would enumerate."""
    p, total = fam.plant, 0
    for y in fam.ambient:
        base = frozenset(p.uncontrollable - p.observable)
        seen, stack, effective = {base}, [(base, reach(p, y, base))], set()
        while stack:
            g, R = stack.pop()
            active = {e for x in R for e in p.delta[x]}
            used = frozenset(e for e in active if e not in p.observable and e in g)
            if used not in effective:
                effective.add(used)
                free = [e for e in active if e in p.observable and e not in p.uncontrollable
                        and all(p.delta[x].get(e, x) in p.legal for x in R)]
                total += 2 ** len(free)
            for e in active - p.observable - g:
                g2 = g | {e}
                if g2 not in seen:
                    seen.add(g2)
                    R2 = reach(p, R, g2)
                    if R2 is not None:
                        stack.append((g2, R2))
    return total


def run(unobservable, repeat=1):
    p, t2, t3 = load("PLANT", "K", unobservable), [], []
    for _ in range(repeat):
        a = time.perf_counter()
        F = Family(p).prune()
        b = time.perf_counter()
        V = serve(F)
        t2.append(b - a)
        t3.append(time.perf_counter() - b)
    A, marked = minimize(*loop(p, V))
    assert nonblocking(A, marked)
    S = sup_co(p)
    return {
        "unobservable": " ".join(map(str, unobservable)), "estimates": F.n_estimates, "decisions": decisions(F),
        "ambient sets": F.n_ambient, "candidates": F.candidates, "viable": len(F.D), "rounds": F.rounds,
        "time Alg. 2 [s]": round(statistics.median(t2), 3),
        "triples": len(V), "time Alg. 3 [s]": round(statistics.median(t3), 3),
        "V/G states": size(A)[0], "V/G transitions": size(A)[1],
        "sup CO states": size(S[0])[0] if S else 0, "sup CO transitions": size(S[0])[1] if S else 0,
        "sup CO in V/G": included(S[0], A) if S else True, "V/G in sup CO": included(A, S[0]) if S else False,
        "strings V/G": count_strings(A, 60), "strings sup CO": count_strings(S[0], 60) if S else 0,
    }


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--repeat", type=int, default=1, help="repetitions; the median time is reported")
    ap.add_argument("--csv", help="write the table to this file")
    args = ap.parse_args()
    maxobs.init("des", overwrite=True)
    create()
    for name in ("PLANT", "K"):
        print("%s: %d states, %d transitions" % (name, maxobs.statenum(name), maxobs.transnum(name)))
    print("Python", platform.python_version(), "on", platform.machine(), flush=True)
    rows = []
    for case in CASES:
        rows.append(run(case, args.repeat))
        print(", ".join("%s: %s" % (k, "%.3g" % v if k.startswith("strings") else v) for k, v in rows[-1].items()), flush=True)
    if args.csv:
        with open(args.csv, "w", newline="") as f:
            w = csv.DictWriter(f, rows[0])
            w.writeheader()
            w.writerows(rows)
