"""Closed case (prefix-closed specification): Algorithm 1 of the paper, which shrinks one ambient language."""
from collections import deque

from .common import Supervisor, reach, after, _active, _amb


def _safe(plant, y, gamma):
    R = reach(plant, y, gamma)
    return R is not None and all(z in plant.legal for x in R for e, z in plant.delta[x].items() if e in gamma)


def decide(plant, y, prefer=None):
    """Procedure Decide of Algorithm 1.  prefer(events) chooses among several candidates (default: smallest)."""
    choose = prefer or (lambda s: min(s, key=str))
    amb = _amb(plant, y)
    J = {e for e in plant.controllable if all(plant.delta[x].get(e, x) in plant.legal for x in amb)}
    gamma, T = set(plant.uncontrollable), set(plant.controllable)
    while True:
        candidates = T & _active(plant, reach(plant, y, gamma))
        if not candidates:
            return frozenset(gamma)
        e = choose(candidates & J or candidates)
        T.discard(e)
        if _safe(plant, y, gamma | {e}):
            gamma.add(e)


def shrink(plant, prefer=None):
    """Algorithm 1.  The specification is prefix-closed (every legal state counts as marked) and controllable."""
    y0 = frozenset([plant.x0])
    if not _safe(plant, plant.legal, plant.uncontrollable):
        raise ValueError("the legal states are not controllable; restrict them first")
    decision, step, queue = {}, {}, deque([y0])
    while queue:
        y = queue.popleft()
        if y in decision:
            continue
        decision[y] = decide(plant, y, prefer)
        R = reach(plant, y, decision[y])
        step[y] = {e: after(plant, R, e) for e in _active(plant, R) & decision[y] & plant.observable}
        queue.extend(step[y].values())
    return Supervisor(y0, decision, step, frozenset(plant.uncontrollable))
