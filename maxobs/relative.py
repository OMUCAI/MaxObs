"""Supremal controllable and relatively observable sublanguage sup CO(K), for comparison.

Fixed-point computation as in K. Cai, R. Zhang and W. M. Wonham, "Relative observability of discrete-event systems
and its supremal sublanguages", IEEE Trans. Autom. Control 60(3), 2015.
"""
from .automata import supcon, ILLEGAL


def _quotient(A, marked, tag):
    n, key = len(A), {}
    c = [key.setdefault((tag[i], i in marked), len(key)) for i in range(n)]
    k = len(key)
    while True:
        sig = {}
        c2 = [sig.setdefault((c[i], tuple(sorted((e, c[j]) for e, j in A[i].items()))), len(sig)) for i in range(n)]
        if len(sig) == k:
            break
        c, k = c2, len(sig)
    p = c2[0]
    name = lambda s: 0 if s == p else (p if s == 0 else s)
    B, t = [None] * k, [None] * k
    for i in range(n):
        B[name(c2[i])] = {e: name(c2[j]) for e, j in A[i].items()}
        t[name(c2[i])] = tag[i]
    return B, {name(c2[i]) for i in marked}, t


def _observable_pass(plant, A, marked, tag, C, ctag):
    """Remove strings of A that violate relative observability with respect to the ambient automaton C.

    A token (c, a) is a state c of C with the state a of A reached by the same string (-1: not in A)."""
    delta, Eo, uc, info = plant.delta, plant.observable, plant.uncontrollable, {}

    def close(seed):
        ok = set(plant.events)
        while True:
            tokens, stack = set(seed), list(seed)
            while stack:
                c, a = stack.pop()
                for e, c2 in C[c].items():
                    if e not in Eo:
                        b = A[a][e] if a >= 0 and e in ok and e in A[a] else -1
                        if (c2, b) not in tokens:
                            tokens.add((c2, b))
                            stack.append((c2, b))
            bad = {e for c, a in tokens for e in delta[ctag[c]]
                   if e in ok and e not in uc and (a < 0 or e not in A[a])}
            if not bad:
                return tokens, ok
            ok -= bad

    init = frozenset([(0, 0)])
    index, order, B, removed = {(init, 0): 0}, [(init, 0)], [], False
    for n, a in order:
        if n not in info:
            info[n] = close(n)
        tokens, ok = info[n]
        d = {}
        for e, b in A[a].items():
            if e in ok:
                m = n
                if e in Eo:
                    if (n, e) not in info:
                        info[n, e] = frozenset((C[c][e], A[q][e] if q >= 0 and e in A[q] else -1)
                                               for c, q in tokens if e in C[c])
                    m = info[n, e]
                if (m, b) not in index:
                    index[m, b] = len(order)
                    order.append((m, b))
                d[e] = index[m, b]
            else:
                removed = True
        B.append(d)
    return B, {i for i, (n, a) in enumerate(order) if a in marked}, [tag[a] for n, a in order], removed


def _trim(plant, A, marked, tag, controllable):
    uc = plant.uncontrollable
    full = [{**A[i], **({e: ILLEGAL for e in plant.delta[tag[i]] if e in uc and e not in A[i]}
                        if controllable else {})} for i in range(len(A))]
    keep = supcon(full, marked, uc if controllable else set())
    if not keep:
        return None
    order, pos = [0], {0: 0}
    for i in order:
        for j in A[i].values():
            if j in keep and j not in pos:
                pos[j] = len(order)
                order.append(j)
    return ([{e: pos[j] for e, j in A[i].items() if j in keep} for i in order],
            {pos[i] for i in marked if i in pos}, [tag[i] for i in order], len(order) < len(A))


def sup_co(plant, update_ambient=False):
    """See supconrobs in algorithms.py."""
    order, pos = [plant.x0], {plant.x0: 0}
    for x in order:
        for z in plant.delta[x].values():
            if z in plant.legal and z not in pos:
                pos[z] = len(order)
                order.append(z)
    K = ([{e: pos[z] for e, z in plant.delta[x].items() if z in plant.legal} for x in order],
         {pos[x] for x in plant.marked if x in pos}, list(order))
    K = _trim(plant, *K, False)
    if K is None:
        return None
    K = K[:3]
    C, _, ctag = K
    while True:
        if update_ambient:
            C, _, ctag = K
        A, marked, tag = K
        while True:
            B, mb, tb, removed = _observable_pass(plant, A, marked, tag, C, ctag)
            r = _trim(plant, B, mb, tb, False)
            if r is None:
                return None
            B, mb, tb, cut = r
            if not removed and not cut:
                break
            A, marked, tag = _quotient(B, mb, tb)
        r = _trim(plant, A, marked, tag, True)
        if r is None:
            return None
        A, marked, tag, cut = r
        K = _quotient(A, marked, tag)
        if not cut:
            return K[0], K[1]
