"""Operations on finite automata, and the product of plant and specification.

An automaton is a list ``delta`` of dictionaries: ``delta[x][e]`` is the state reached from state ``x``
by event ``e``.  States are 0, 1, 2, ...; the initial state is 0 unless stated otherwise.
"""
from dataclasses import dataclass, field

ILLEGAL = -1  # target of every transition that leaves the legal states


@dataclass
class Product:
    """The product of plant and specification (Section IV-A of the paper), on which all algorithms work.

    legal is the set X_K of legal states; every transition to another state leads to ILLEGAL.
    pairs[x] is the pair of states (plant, specification) that belongs to state x.
    """
    delta: list
    marked: set
    observable: set
    uncontrollable: set
    legal: set
    pairs: list = None
    x0: int = 0
    events: set = field(init=False)

    def __post_init__(self):
        self.events = {e for d in self.delta for e in d}
        self.controllable = self.events - self.uncontrollable
        self.unobservable = self.events - self.observable
        self.marked = self.marked & self.legal
        self.delta = [{e: (y if y in self.legal else ILLEGAL) for e, y in d.items()} for d in self.delta]

    def restrict(self, legal, marked=None):
        return Product(self.delta, self.marked if marked is None else marked, self.observable, self.uncontrollable,
                       legal, self.pairs, self.x0)


def product(plant, plant_marked, spec, spec_marked, null=(), found_order=False):
    """Product of the automata of plant and specification; null is the set of unobservable events.

    An event of the plant that is not defined at the corresponding state of the specification leads to ILLEGAL.  The
    legal states are those that the specification allows.  They are numbered in the order of the states of the
    specification, or, with found_order, in the order in which they are found.
    """
    if not plant or not spec:
        raise ValueError("the plant and the specification must have at least one state")
    pairs, stack = {(0, 0): 0}, [(0, 0)]                # in the order in which they are found
    while stack:
        x, q = stack.pop()
        for e, y in sorted(plant[x].items()):
            if e in spec[q] and (y, spec[q][e]) not in pairs:
                pairs[y, spec[q][e]] = len(pairs)
                stack.append((y, spec[q][e]))
    order = list(pairs) if found_order else sorted(pairs, key=lambda p: (p[1], p[0]))
    index = {p: i for i, p in enumerate(order)}
    delta = [{e: index[y, spec[q][e]] if e in spec[q] else ILLEGAL for e, y in plant[x].items()} for x, q in order]
    marked = {i for (x, q), i in index.items() if x in plant_marked and q in spec_marked}
    events = {e for d in plant for e in d}
    return Product(delta, marked, events - set(null), {e for e in events if e % 2 == 0}, set(range(len(order))), order)


def closure_states(p):
    """The product with only the states that belong to the closure of K; None if K is empty."""
    legal = _coreachable(p.delta, p.marked, p.legal)
    return p.restrict(legal) if p.x0 in legal else None


def controllable_states(p):
    """The product with all legal states marked, restricted to the largest controllable set; None if x0 is not in it."""
    legal = set(p.legal)
    while True:
        bad = {x for x in legal if any(e in p.uncontrollable and y not in legal for e, y in p.delta[x].items())}
        if not bad:
            return p.restrict(legal, set(legal)) if p.x0 in legal else None
        legal -= bad


def automaton(transitions, n, marked=(0,)):
    """Automaton with n states from a list of transitions (source, event, target)."""
    delta = [{} for _ in range(n)]
    for a, e, b in transitions:
        delta[a][e] = b
    return delta, set(marked)


def compose(plants, specs):
    """Synchronous product of plant components and specifications.

    A transition that the plant can make but a specification forbids leads to ILLEGAL.
    Returns (delta, marked).
    """
    comps = list(plants) + list(specs)
    alphabet = [{e for d in c[0] for e in d} for c in comps]
    events = sorted(set().union(*alphabet))
    init = (0,) * len(comps)
    index, delta, stack = {init: 0}, [{}], [init]
    while stack:
        s = stack.pop()
        i = index[s]
        for e in events:
            t, possible, allowed = list(s), True, True
            for k, (d, _) in enumerate(comps):
                if e in alphabet[k]:
                    if e in d[s[k]]:
                        t[k] = d[s[k]][e]
                    elif k < len(plants):
                        possible = False
                        break
                    else:
                        allowed = False
            if not possible:
                continue
            if not allowed:
                delta[i][e] = ILLEGAL
                continue
            t = tuple(t)
            if t not in index:
                index[t] = len(delta)
                delta.append({})
                stack.append(t)
            delta[i][e] = index[t]
    marked = {i for s, i in index.items() if all(s[k] in c[1] for k, c in enumerate(comps))}
    return delta, marked


def _coreachable(delta, marked, states):
    rev = {}
    for x in states:
        for y in delta[x].values():
            if y in states:
                rev.setdefault(y, []).append(x)
    co = {m for m in marked if m in states}
    stack = list(co)
    while stack:
        for x in rev.get(stack.pop(), ()):
            if x not in co:
                co.add(x)
                stack.append(x)
    return co


def supcon(delta, marked, uncontrollable):
    """States of the supremal controllable nonblocking sublanguage under full observation."""
    keep = set(range(len(delta)))
    while True:
        size = len(keep)
        bad = True
        while bad:
            bad = {x for x in keep if any(e in uncontrollable and y not in keep for e, y in delta[x].items())}
            keep -= bad
        keep = _coreachable(delta, marked, keep)
        if 0 not in keep:
            return set()
        reach, stack = {0}, [0]
        while stack:
            for y in delta[stack.pop()].values():
                if y in keep and y not in reach:
                    reach.add(y)
                    stack.append(y)
        keep = reach
        if len(keep) == size:
            return keep


def nonblocking(delta, marked):
    """True if every (reachable) state can reach a marked state."""
    return len(_coreachable(delta, marked, set(range(len(delta))))) == len(delta)


def minimize(delta, marked):
    """Automaton with the least number of states for the same closed and marked language: (delta, marked)."""
    n = len(delta)
    cls = [int(i in marked) for i in range(n)]
    k = len(set(cls))
    while True:
        sig = {}
        new = [sig.setdefault((cls[i], tuple(sorted((e, cls[j]) for e, j in delta[i].items()))), len(sig))
               for i in range(n)]
        if len(sig) == k:
            break
        cls, k = new, len(sig)
    # number the classes such that the initial state is 0
    p = new[0]
    name = lambda c: 0 if c == p else (p if c == 0 else c)
    out = [None] * k
    for i in range(n):
        out[name(new[i])] = {e: name(new[j]) for e, j in delta[i].items()}
    return out, {name(new[i]) for i in marked}


def size(delta):
    """(number of states, number of transitions)"""
    return len(delta), sum(map(len, delta))


def included(a, b):
    """True if the closed language of automaton a is contained in that of automaton b."""
    seen, stack = {(0, 0)}, [(0, 0)]
    while stack:
        i, j = stack.pop()
        for e, k in a[i].items():
            if e not in b[j]:
                return False
            t = (k, b[j][e])
            if t not in seen:
                seen.add(t)
                stack.append(t)
    return True


def count_strings(delta, length):
    """Number of strings of at most the given length in the closed language."""
    now, total = {0: 1}, 1
    for _ in range(length):
        nxt = {}
        for i, c in now.items():
            for j in delta[i].values():
                nxt[j] = nxt.get(j, 0) + c
        now = nxt
        total += sum(now.values())
    return total
