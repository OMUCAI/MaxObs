"""Operations shared by the algorithms.  Here and below, plant is the product of plant and specification."""
from dataclasses import dataclass


@dataclass
class Supervisor:
    """Automaton that implements a supervisor V: P(L(G)) -> Gamma.

    decision[q]   events enabled in state q
    step[q]       {observable event: next state}
    Calling V(w) with a sequence w of observations returns the enabled events.
    """
    q0: object
    decision: dict
    step: dict
    uncontrollable: frozenset

    def __call__(self, w=()):
        q = self.q0
        for e in w:
            if e not in self.step[q]:
                return set(self.uncontrollable)
            q = self.step[q][e]
        return set(self.decision[q])

    def __len__(self):
        return len(self.decision)


def reach(plant, y, gamma):
    """Reach(y, gamma), eq. (4); None if an enabled unobservable event leads to an illegal state."""
    seen, stack = set(y), list(y)
    while stack:
        for e, z in plant.delta[stack.pop()].items():
            if e in gamma and e not in plant.observable:
                if z not in plant.legal:
                    return None
                if z not in seen:
                    seen.add(z)
                    stack.append(z)
    return frozenset(seen)


def after(plant, R, e):
    """after(R, e): the next estimate when the observable event e occurs in R."""
    return frozenset(plant.delta[x][e] for x in R if e in plant.delta[x])


def _amb(plant, y):
    """Amb(y): states reached from y by unobservable events within the legal states."""
    seen, stack = set(y), list(y)
    while stack:
        for e, z in plant.delta[stack.pop()].items():
            if e not in plant.observable and z in plant.legal and z not in seen:
                seen.add(z)
                stack.append(z)
    return seen


def _active(plant, R):
    return {e for x in R for e in plant.delta[x]}


def loop(plant, sup):
    """The closed loop V/G as an automaton (delta, marked)."""
    init = (plant.x0, sup.q0)
    index, delta, marked, stack = {init: 0}, [{}], set(), [init]
    while stack:
        x, q = stack.pop()
        i = index[x, q]
        if x in plant.marked:
            marked.add(i)
        for e, z in plant.delta[x].items():
            if e in sup.decision[q]:
                if z not in plant.legal:
                    raise AssertionError("illegal state reached")
                t = (z, sup.step[q][e] if e in plant.observable else q)
                if t not in index:
                    index[t] = len(delta)
                    delta.append({})
                    stack.append(t)
                delta[i][e] = index[t]
    return delta, marked
