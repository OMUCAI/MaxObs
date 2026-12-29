"""General case (nonblocking supervision): Algorithms 2 and 3 of the paper, which keep a family of ambient sets."""
from collections import deque
from itertools import combinations

from .common import Supervisor, reach, after, _active, _amb


class Family:
    """A family F of ambient sets, restricted to what is reachable from the initial estimate.

    ambient[y]    ambient sets of the estimate y that are in F
    D[R]          D_F(R), restricted to the events that are defined at some state of R
    after[R]      {observable event: next estimate}
    dist          distances to a marked state in the ambient graph (after family() has finished)
    n_estimates, n_ambient   numbers of estimates and ambient sets before the deletion
    candidates    number of candidate sets that were examined to find the ambient sets
    """

    def __init__(self, plant):
        self.plant, self.y0 = plant, frozenset([plant.x0])
        self.ambient, self.D, self.after, self.owners = {}, {}, {}, {}
        self.candidates = 0
        queue = deque([self.y0])
        while queue:                                   # line 1
            y = queue.popleft()
            if y in self.ambient:
                continue
            self.ambient[y] = self._ambient_sets(y)
            for R in self.ambient[y]:
                self.owners.setdefault(R, []).append(y)
                if R not in self.D:
                    self.D[R], self.after[R] = self._decision(R)
                    queue.extend(self.after[R].values())
        self.n_estimates, self.n_ambient, self.rounds = len(self.ambient), len(self.D), 0

    def _ambient_sets(self, y):
        """The ambient sets of y that disable no uncontrollable event.

        They are found by enabling the unobservable events at y one after another.  If this examines more
        candidates than there are sets R with y <= R <= Amb(y), then these sets are tested instead; hence the
        number of candidates never exceeds the bound of Theorem 6 by more than a factor of two.
        """
        p = self.plant
        base = frozenset(p.uncontrollable - p.observable)
        R = reach(p, y, base)
        self.candidates += 1
        if R is None:
            return []
        free = sorted(_amb(p, y) - y, key=str)
        seen, stack, found = {base}, [(base, R)], []
        while stack:
            gamma, R = stack.pop()
            if R not in found and self._admits_uncontrollable(R):
                found.append(R)
            for e in _active(p, R) - p.observable - gamma:
                g = gamma | {e}
                if g not in seen:
                    if len(seen) >= 2 ** len(free):
                        return self._test_all_sets(y, free)
                    seen.add(g)
                    self.candidates += 1
                    R2 = reach(p, R, g)
                    if R2 is not None:
                        stack.append((g, R2))
        return found

    def _admits_uncontrollable(self, R):
        p = self.plant
        return all(z in p.legal for x in R for e, z in p.delta[x].items() if e in p.uncontrollable)

    def _test_all_sets(self, y, free):
        """Definition 5 tested for all R with y <= R <= Amb(y)."""
        found = []
        for k in range(len(free) + 1):
            for extra in combinations(free, k):
                R = y | frozenset(extra)
                self.candidates += 1
                if not self._decision(R)[0].issuperset(e for e in _active(self.plant, R)
                                                       if e in self.plant.uncontrollable):
                    continue
                if reach(self.plant, y, self._decision(R)[0]) == R:
                    found.append(R)
        return found

    def _decision(self, R):
        """D_0(R), eq. (11), and the next estimates."""
        p, bad = self.plant, set()
        for x in R:
            for e, z in p.delta[x].items():
                if z not in p.legal or (e not in p.observable and z not in R):
                    bad.add(e)
        D = _active(p, R) - bad
        return D, {e: after(p, R, e) for e in D & p.observable}

    def _delete(self, R):
        del self.D[R], self.after[R]
        for y in self.owners[R]:
            self.ambient[y] = [r for r in self.ambient[y] if r != R]

    def prune(self):
        """Lines 2-5: delete ambient sets that are not viable until nothing changes."""
        u, changed = self.plant.uncontrollable, True
        while changed:
            self.rounds += 1
            changed = again = False
            again = True
            while again:                               # line 3: D_F(R) and condition (i)
                again = False
                for R in list(self.D):
                    for e in [e for e, y in self.after[R].items() if not self.ambient[y]]:
                        del self.after[R][e]
                        self.D[R].discard(e)
                        changed = again = True
                        if e in u:
                            self._delete(R)
                            break
            self.dist = self._distances()              # condition (ii)
            for R in [R for R in self.D if any((R, x) not in self.dist for x in R)]:
                self._delete(R)
                changed = True
        return self

    def _distances(self):
        """Least number of observable events to a marked state, by one backward search (0-1 BFS).

        Keys (R, x) are nodes of the ambient graph; keys (y, x, "y") are the intermediate nodes d(y, x).
        """
        p, rev = self.plant, {}
        for R, D in self.D.items():
            for x in R:
                for e, z in p.delta[x].items():
                    if e in D:
                        if e in p.observable:
                            rev.setdefault((self.after[R][e], z, "y"), []).append(((R, x), 1))
                        else:
                            rev.setdefault((R, z), []).append(((R, x), 0))
        for y, sets in self.ambient.items():
            for R in sets:
                for x in y:
                    rev.setdefault((R, x), []).append(((y, x, "y"), 0))
        dist, queue = {}, deque(((R, x), 0) for R in self.D for x in R if x in p.marked)
        while queue:
            node, d = queue.popleft()
            if node in dist:
                continue
            dist[node] = d
            for m, c in rev.get(node, ()):
                if m not in dist:
                    (queue.append if c else queue.appendleft)((m, d + c))
        return dist

    @property
    def has_solution(self):
        """Theorem 4: a nonblocking supervisor exists iff the initial estimate has a viable ambient set."""
        return bool(self.ambient[self.y0])

    def route(self, R, x):
        """(event, next state) by which the route from (R, x) exits, or None if it ends in a marked state."""
        p, d = self.plant, self.dist[R, x]
        seen, queue = {x}, deque([x])
        while queue:
            z = queue.popleft()
            if d == 0 and z in p.marked:
                return None
            for e, w in sorted(p.delta[z].items(), key=lambda t: str(t[0])):
                if e in self.D[R]:
                    if e in p.observable:
                        if d > 0 and self.dist.get((self.after[R][e], w, "y")) == d - 1:
                            return e, w
                    elif w not in seen:
                        seen.add(w)
                        queue.append(w)
        raise AssertionError("no route")


def serve(fam, prefer=None, prefer_served=None):
    """Algorithm 3: maximally permissive nonblocking supervisor, or None if there is none.

    The states of the supervisor are the triples (y, O, h).  prefer(sets, y, h) chooses one of several
    ambient sets in line 3 (default: largest number of active events, then a fixed order), and
    prefer_served(states) the state to be served next in line 7 (default: the smallest).
    """
    if not fam.has_solution:
        return None
    marked = fam.plant.marked
    fixed = prefer is None                             # then the choice depends only on y and h
    prefer = prefer or (lambda c, y, h: max(c, key=lambda R: (len(fam.D[R]), len(R), sorted(R))))
    q0 = (fam.y0, fam.y0, fam.plant.x0)
    decision, step, stack, chosen = {}, {}, [q0], {}
    while stack:                                       # line 2
        q = stack.pop()
        if q in decision:
            continue
        y, O, h = q
        key = (y, h) if fixed else q
        if key not in chosen:                          # line 3
            c = [R for R in fam.ambient[y] if fam.dist[R, h] == fam.dist[y, h, "y"]]
            chosen[key] = prefer([R for R in c if not any(fam.D[R] < fam.D[S] for S in c)], y, h)
        R = chosen[key]
        decision[q] = frozenset(fam.D[R] | fam.plant.uncontrollable)
        owed, exit_h = {}, {}
        for x in O:                                    # line 5
            r = fam.route(R, x)
            if r and r[1] not in marked:
                owed.setdefault(r[0], set()).add(r[1])
                if x == h:
                    exit_h[r[0]] = r[1]
        step[q] = {}
        for e, y2 in fam.after[R].items():             # lines 4-8
            O2 = frozenset(owed.get(e) or y2)
            step[q][e] = (y2, O2, exit_h[e] if e in exit_h else (prefer_served or min)(O2))
            stack.append(step[q][e])
    return Supervisor(q0, decision, step, frozenset(fam.plant.uncontrollable))
