"""Automata as in PiTCT: the same functions with the same arguments, and the same .DES files.

Only the functions that are needed here are provided; the full set is in PiTCT (https://github.com/OMUCAI/PiTCT).
Odd event numbers are controllable and even ones uncontrollable.  State 0 is the initial state.
"""
from pathlib import Path

from .automata import _coreachable, compose, supcon as _supcon, product
from .names import NameConverter, config


# .DES files are written in the format MessagePack

def _pack(v):
    if v is None:
        return b"\xc0"
    if isinstance(v, bool):
        return b"\xc3" if v else b"\xc2"
    if isinstance(v, int):
        if 0 <= v < 128:
            return bytes([v])
        for code, size in ((0xcc, 1), (0xcd, 2), (0xce, 4)):
            if v < 256 ** size:
                return bytes([code]) + v.to_bytes(size, "big")
    if isinstance(v, str):
        b = v.encode()
        return bytes([0xa0 | len(b)]) + b
    n = len(v)
    short, code = (0x80, 0xde) if isinstance(v, dict) else (0x90, 0xdc)
    head = bytes([short | n]) if n < 16 else (bytes([code]) + n.to_bytes(2, "big") if n < 65536
                                              else bytes([code + 1]) + n.to_bytes(4, "big"))
    return head + b"".join(_pack(k) + _pack(w) for k, w in v.items()) if isinstance(v, dict) else \
        head + b"".join(map(_pack, v))


def _unpack(b, i=0):
    """The value that starts at position i, and the position after it."""
    c, i = b[i], i + 1
    if c < 0x80:
        return c, i
    if c >= 0xe0:
        return c - 256, i
    if c in (0xc0, 0xc2, 0xc3):
        return {0xc0: None, 0xc2: False, 0xc3: True}[c], i
    if 0xcc <= c <= 0xd3:
        size = 1 << (c - 0xcc) % 4
        return int.from_bytes(b[i:i + size], "big", signed=c >= 0xd0), i + size
    if 0xa0 <= c < 0xc0 or 0xd9 <= c <= 0xdb:
        size = 0 if c < 0xc0 else 1 << (c - 0xd9)
        n = int.from_bytes(b[i:i + size], "big") if size else c & 31
        return b[i + size:i + size + n].decode(), i + size + n
    if c < 0xa0:
        n, is_map = c & 15, c < 0x90
    elif 0xdc <= c <= 0xdf:
        size = 2 if c in (0xdc, 0xde) else 4
        n, i, is_map = int.from_bytes(b[i:i + size], "big"), i + size, c >= 0xde
    else:
        raise ValueError("not a .DES file")
    out = []
    for _ in range(2 * n if is_map else n):
        v, i = _unpack(b, i)
        out.append(v)
    return (dict(zip(out[::2], out[1::2])) if is_map else out), i


def _path(name):
    return Path(config.SAVE_FOLDER) / (name + ".DES")


def write(name, delta, marked):
    """Store the automaton (delta, marked) as name.DES; delta[x] = {event number: next state}."""
    states = {x: {"marked": x in marked, "next": [list(t) for t in sorted(d.items())] or None, "vocal": 0}
              for x, d in enumerate(delta)}
    _path(name).write_bytes(_pack({"name": "libtct", "version": "2.0", "size": len(delta), "init": 0,
                                   "states": states}))


def read(name):
    """The automaton (delta, marked) in name.DES."""
    if not _path(name).exists():
        raise FileNotFoundError("%s.DES does not exist in %s" % (name, config.SAVE_FOLDER))
    states = _unpack(_path(name).read_bytes())[0]["states"]
    delta = []
    for x in range(len(states)):
        d = {}
        for e, y in states[x]["next"] or ():
            if e in d:
                raise ValueError("%s is not deterministic" % name)
            d[e] = y
        delta.append(d)
    return delta, {x for x, s in states.items() if s["marked"]}


def init(name, overwrite=False):
    """Create a working folder."""
    folder = Path(name)
    if folder.exists() and not overwrite:
        raise FileExistsError("Directory %s already exists. To use it, set overwrite=True." % name)
    folder.mkdir(parents=True, exist_ok=True)
    NameConverter.reset()
    config.SAVE_FOLDER = folder


def create(name, size, trans, marker):
    """Create an automaton with the given number of states.

    trans is a list of (state, event, next state) with numbers, or (state, 'event', next state, 'c' or 'u').
    """
    delta = [{} for _ in range(size)]
    for s, e, t in (NameConverter.encode_all(name, trans) if trans else ()):
        if not (0 <= s < size and 0 <= t < size):
            raise RuntimeError("the state number must be less than %d" % size)
        if delta[s].setdefault(e, t) != t:
            raise RuntimeError("%s is not deterministic: event %s in state %s" % (name, e, s))
    write(name, delta, {NameConverter.state_encode(name, m, create=False) for m in marker})


def statenum(name):
    return len(read(name)[0])


def transnum(name):
    return sum(map(len, read(name)[0]))


def trans(name, convert=True):
    """The list of transitions."""
    out = []
    for x, d in enumerate(read(name)[0]):
        for e, y in sorted(d.items()):
            label = NameConverter.event_decode(e, convert)
            t = (NameConverter.state_decode(name, x, convert), label, NameConverter.state_decode(name, y, convert))
            out.append(t + ("cu"[e % 2 == 0],) if isinstance(label, str) else t)
    return out


def marker(name, convert=True):
    """The list of marker states."""
    return [NameConverter.state_decode(name, x, convert) for x in sorted(read(name)[1])]


def events(name, convert=True):
    """The list of events."""
    return [NameConverter.event_decode(e, convert) for e in sorted({e for d in read(name)[0] for e in d})]


def is_nonblocking(name):
    """True if every reachable state can reach a marker state."""
    delta, marked = read(name)
    seen = {0} if delta else set()
    stack = list(seen)
    while stack:
        for y in delta[stack.pop()].values():
            if y not in seen:
                seen.add(y)
                stack.append(y)
    return seen <= _coreachable(delta, marked, set(range(len(delta))))


def sync(name, *plant_names):
    """Synchronous product."""
    write(name, *compose([read(n) for n in plant_names], []))


def allevents(new_name, plant_name):
    """One marked state with selfloops of all events of the plant."""
    write(new_name, [{e: 0 for d in read(plant_name)[0] for e in d}], {0})


def supcon(sup, plant, spec):
    """Supremal controllable sublanguage under full observation."""
    p = product(*read(plant), *read(spec), found_order=True)
    keep = {x: i for i, x in enumerate(sorted(_supcon(p.delta, p.marked, {e for e in p.events if e % 2 == 0})))}
    write(sup, [{e: keep[y] for e, y in p.delta[x].items() if y in keep} for x in keep],
          {keep[x] for x in p.marked if x in keep})
