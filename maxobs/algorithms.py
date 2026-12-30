"""The main functions, in the style of PiTCT.

plant_name and spec_name are automata made by create (or by PiTCT), null_list is the list of unobservable events, and
the result is stored under new_name.  The specification language is L_m(spec), and K = L_m(plant) & L_m(spec) is the part
of it that is physically possible.  An event that the plant can generate, but that is not defined at the corresponding
state of the automaton representing K, is forbidden there.  If there is no solution, the result has no states.
"""
from .automata import closure_states, controllable_states, minimize, product
from .closed import shrink
from .common import Supervisor, loop
from .des import read, write
from .general import Family, serve
from .names import NameConverter
from .relative import sup_co


def load(plant_name, spec_name, null_list):
    """The product of plant and specification, on which the algorithms work."""
    return product(*read(plant_name), *read(spec_name),
                   {NameConverter.event_encode(e, create=False) for e in null_list})


def _store(new_name, p, V):
    """Store the closed loop; return the supervisor with the names of the events."""
    if V is None:
        write(new_name, [], set())
        return None
    write(new_name, *minimize(*loop(p, V)))
    name = NameConverter.event_decode
    return Supervisor(V.q0, {q: frozenset(map(name, g)) for q, g in V.decision.items()},
                      {q: {name(e): r for e, r in d.items()} for q, d in V.step.items()},
                      frozenset(map(name, V.uncontrollable)))


def maxconobs(new_name, plant_name, spec_name, null_list, prefer=None):
    """General case: maximally permissive nonblocking supervision (Algorithms 2 and 3).

    Stores the closed loop, whose marked language is a maximally controllable and observable sublanguage of K.
    Returns the supervisor V, or None if there is no nonblocking supervisor: V(w) is the set of enabled events after
    the list w of observations.
    """
    p = load(plant_name, spec_name, null_list)
    k = closure_states(p)
    return _store(new_name, p, k and serve(Family(k).prune(), prefer))


def maxconobs_closed(new_name, plant_name, spec_name, null_list, prefer=None):
    """Closed case: maximally permissive supervision for the prefix-closed language K = L(plant) & L(spec) (Algorithm 1).

    Marker states are not taken into account, so the closed loop may be blocking.  Stores the closed loop and returns
    the supervisor V as in maxconobs, or None if there is no supervisor.
    """
    p = load(plant_name, spec_name, null_list)
    k = controllable_states(p)
    return _store(new_name, p, k and shrink(k, prefer))


def supconrobs(new_name, plant_name, spec_name, null_list, update_ambient=False):
    """Supremal controllable and relatively observable sublanguage sup CO(K).

    The ambient language is the closure of K throughout, as in Definition 2 of the paper.  With update_ambient=True it
    is replaced in each iteration by the controllable sublanguage found so far, as in Algorithm 3 of Cai, Zhang and
    Wonham (2015) and in the function supconrobs of PiTCT; the result contains sup CO(K) and may be larger.
    """
    write(new_name, *(sup_co(load(plant_name, spec_name, null_list), update_ambient) or ([], set())))


def family(plant_name, spec_name, null_list):
    """First step of maxconobs: the largest viable family F* of ambient sets (Algorithm 2), or None if K is empty."""
    k = closure_states(load(plant_name, spec_name, null_list))
    return k and Family(k).prune()
