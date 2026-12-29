"""Check against the definitions: small acyclic plants, all controllable and observable sublanguages enumerated.

python tests/test_random.py SEED NUMBER   runs more cases than the default test
"""
import itertools
import random
import sys
import tempfile

import maxobs
from maxobs import maxconobs, maxconobs_closed, supconrobs
from maxobs.des import read


def random_plant(rng):
    events = [10 * i + (rng.random() >= .35) for i in range(1, 5)]      # odd: controllable, even: uncontrollable
    observable = {e for e in events if rng.random() < .45}
    uncontrollable = {e for e in events if e % 2 == 0}
    n = rng.randint(4, 9)
    delta = [{}]
    while len(delta) < n:
        x, e = rng.randrange(len(delta)), rng.choice(events)
        if e not in delta[x]:
            delta[x][e] = len(delta)
            delta.append({})
    legal = {0} | {i for i in range(n) if rng.random() < .85}
    marked = {i for i in range(n) if rng.random() < .45}
    return delta, marked, observable, uncontrollable, legal


def solutions(delta, marked, observable, uncontrollable, legal, need_nonblocking=True):
    """All closed-loop behaviors, as sets of states (each string leads to its own state)."""
    n = len(delta)
    parent = {z: (x, e) for x in range(n) for e, z in delta[x].items()}
    P = {0: ()}
    for z in range(1, n):
        x, e = parent[z]
        P[z] = P[x] + ((e,) if e in observable else ())

    def ok(M):
        if any(z and parent[z][0] not in M for z in M):
            return False
        for x in M:
            for e, z in delta[x].items():
                if e in uncontrollable and z not in M:
                    return False
                if z in M and any(P[y] == P[x] and e in delta[y] and delta[y][e] not in M for y in M):
                    return False
        if not need_nonblocking:
            return True
        co = set()
        for z in sorted(M, reverse=True):
            if z in marked or any(c in co for c in delta[z].values()):
                co.add(z)
        return co >= M

    rest = [z for z in legal if z]
    return [M for k in range(len(rest) + 1) for c in itertools.combinations(rest, k)
            for M in [frozenset((0,) + c)] if ok(M)]


def create(delta, marked, observable, uncontrollable, legal):
    """Store plant and specification; the specification forbids exactly the states that are not legal."""
    edges = [(x, e, z) for x, d in enumerate(delta) for e, z in d.items()]
    maxobs.create("PLANT", len(delta), edges, sorted(marked))
    maxobs.create("SPEC", len(delta), [t for t in edges if t[2] in legal], list(range(len(delta))))
    return sorted({e for _, e, _ in edges} - observable)


def states(delta, A):
    """The plant states that are reached by the strings of the automaton A."""
    M, stack = set(), [(0, 0)] if A else []
    while stack:
        x, a = stack.pop()
        M.add(x)
        stack += [(delta[x][e], b) for e, b in A[a].items()]
    return frozenset(M)


def check(rng):
    G = random_plant(rng)
    null = create(*G)
    for function, need_nonblocking in ((maxconobs, True), (maxconobs_closed, False)):
        sols, V = solutions(*G, need_nonblocking), function("SUP", "PLANT", "SPEC", null)
        M = states(G[0], read("SUP")[0])
        if V is None:
            assert not sols and not M, G
        else:
            assert M in sols and not any(M < N for N in sols), G


def relatively_observable(delta, marked, observable, uncontrollable, legal):
    """The closure of sup CO(K) by its definition: union of all controllable and relatively observable sublanguages.
    The legal states must be exactly those of the closure of K."""
    parent = {z: (x, e) for x in range(len(delta)) for e, z in delta[x].items()}
    P = {0: ()}
    for z in range(1, len(delta)):
        x, e = parent[z]
        P[z] = P[x] + ((e,) if e in observable else ())
    return frozenset().union(*(
        M for M in solutions(delta, marked, observable, uncontrollable, legal)
        if not any(e not in uncontrollable and z in M and P[y] == P[x] and e in delta[y] and delta[y][e] not in M
                   for x in M for e, z in delta[x].items() for y in legal)))


def check_supconrobs(rng):
    delta, marked, observable, uncontrollable, legal = random_plant(rng)
    closure = set()                                     # legal states on a path to a legal marked state
    for z in sorted(legal, reverse=True):
        if z in marked or any(c in closure for c in delta[z].values()):
            closure.add(z)
    for z in range(1, len(delta)):
        if z in closure and not any(z in delta[x].values() and x in closure for x in range(z)):
            closure.discard(z)
    if 0 not in closure:
        return
    supconrobs("SUP", "PLANT", "SPEC", create(delta, marked, observable, uncontrollable, legal))
    M = states(delta, read("SUP")[0])
    assert M == relatively_observable(delta, marked, observable, uncontrollable, closure), (delta, closure)


def test_random_supconrobs(seed=1, number=1500):
    rng = random.Random(seed)
    for _ in range(number):
        check_supconrobs(rng)


def run(function, folder, seed=1, number=1500):
    maxobs.init(str(folder), overwrite=True)
    rng = random.Random(seed)
    for _ in range(number):
        function(rng)


def test_random(tmp_path):
    run(check, tmp_path)


def test_random_supconrobs(tmp_path):
    run(check_supconrobs, tmp_path)


if __name__ == "__main__":
    seed, number = map(int, sys.argv[1:])
    with tempfile.TemporaryDirectory() as folder:
        run(check, folder, seed, number)
        run(check_supconrobs, folder, seed, number)
    print("all agree with the definitions")
