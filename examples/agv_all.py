"""AGV system: M = L_m(V/G) against sup CO(K) for all 1023 nonempty sets of unobservable controllable events."""
import itertools
from collections import Counter
from multiprocessing import Pool

import maxobs
from agv import CONTROLLABLE, create
from maxobs.algorithms import load
from maxobs.automata import included, nonblocking
from maxobs.common import loop
from maxobs.general import Family, serve
from maxobs.relative import sup_co


def compare(p):
    M, marked = loop(p, serve(Family(p).prune()))
    assert nonblocking(M, marked)
    S = sup_co(p)
    if S is None:
        return "M larger, sup CO empty"
    smaller, larger = included(S[0], M), included(M, S[0])
    if smaller and larger:
        return "equal"
    if smaller:
        return "M larger, sup CO contains only the empty string" if not S[0][0] else "M larger"
    return "M smaller" if larger else "incomparable"


def run(unobservable):
    return compare(load("PLANT", "K", unobservable))


def start():
    maxobs.des.config.SAVE_FOLDER = "des"


if __name__ == "__main__":
    maxobs.init("des", overwrite=True)
    create()
    sets = [c for k in range(1, 11) for c in itertools.combinations(CONTROLLABLE, k)]
    with Pool(initializer=start) as pool:
        for result, number in Counter(pool.map(run, sets, chunksize=8)).most_common():
            print("%5d  %s" % (number, result))
