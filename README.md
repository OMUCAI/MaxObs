# MaxObs

**Maximally permissive nonblocking** supervisors for partially observed discrete-event systems, without
enumerating control decisions.

This is the code for

> K. Cai, *Maximally Permissive Nonblocking Supervision Under Partial Observation: Relative Observability with
> Supremal Ambient Languages*, 2026.

The package is written entirely in Python (3.8 or later) and has no dependencies.

```bash
git clone https://github.com/OMUCAI/MaxObs
cd MaxObs
pip install -e ".[test]"
```

## Use

Automata are created as in [PiTCT](https://github.com/OMUCAI/PiTCT), with the same function `create`:

```python
import maxobs

maxobs.init('cell')                     # working folder

maxobs.create('PLANT', 4, [(0, 'arrive', 1, 'u'), (1, 'load', 2, 'c'), (1, 'crash', 3, 'c'),
                           (0, 'leave', 0, 'u'), (1, 'leave', 1, 'u'), (2, 'leave', 0, 'u')], [0])
maxobs.create('SPEC', 3, [(0, 'arrive', 1, 'u'), (1, 'load', 2, 'c'),
                          (0, 'leave', 0, 'u'), (1, 'leave', 1, 'u'), (2, 'leave', 0, 'u')], [0, 1, 2])

V = maxobs.maxconobs('SUP', 'PLANT', 'SPEC', ['arrive', 'load', 'crash'])   # only 'leave' is observable

maxobs.statenum('SUP')                  # 3
maxobs.is_nonblocking('SUP')            # True
V(['leave', 'leave'])                   # events enabled after observing leave, leave
```

Transitions are `(state, event, next state)` with numbers, where odd events are controllable and even events are
uncontrollable, or `(state, 'event', next state, 'c' or 'u')` with names. State 0 is initial. The last argument is the list
of marker states.

The three main functions have the same arguments: name of the result, plant, specification, and list of unobservable
events.

| Function | Computes | Paper | File |
|---|---|---|---|
| `maxconobs(SUP, PLANT, SPEC, null_list)` | maximally permissive nonblocking supervision (general case) | Algorithms 2 and 3 | `maxobs/general.py` |
| `maxconobs_closed(SUP, PLANT, SPEC, null_list)` | maximally permissive supervision for a prefix-closed specification; the result may be blocking | Algorithm 1 | `maxobs/closed.py` |
| `supconrobs(SUP, PLANT, SPEC, null_list)` | supremal controllable and relatively observable sublanguage sup CO(K), for comparison | Section II-B | `maxobs/relative.py` |

The specification language is L_m(SPEC). The part of it that is physically possible is K = L_m(PLANT) ∩ L_m(SPEC), which
is the language K in the paper; `maxconobs_closed` uses L(PLANT) ∩ L(SPEC) instead. An event that the plant can generate,
but that is not defined at the corresponding state of the automaton representing K, is forbidden there. Hence events that
SPEC should not restrict must be added to it as selfloops, as for `supcon` in PiTCT.

The result SUP is the closed loop, with the least number of states; it has no states if
there is no solution. `maxconobs` and `maxconobs_closed` also return the supervisor `V` itself, or `None`.

The first step of `maxconobs` can also be called separately: `family(PLANT, SPEC, null_list)` returns the largest viable
family F* of ambient sets. Where the paper allows a choice (line 8 of Algorithm 1, line 3 of Algorithm 3), the argument
`prefer` makes it.

## Compatibility with PiTCT

PiTCT is not needed, but the two packages work together:

- `init`, `create`, `sync`, `allevents`, `supcon`, `statenum`, `transnum`, `trans`, `marker`, `events` and
  `is_nonblocking` have the same names and arguments as in PiTCT. All other functions are found there.
- The `.DES` files are the same, so models made with one package can be used with the other.
- If PiTCT is installed, both packages share the working folder and the names of events:

```python
import pitct, maxobs

pitct.init('cell')
pitct.create('PLANT', ...)
pitct.create('SPEC', ...)
maxobs.maxconobs('SUP', 'PLANT', 'SPEC', null_list)
pitct.display_automaton('SUP')
```

One difference should be noted. `supconrobs` keeps the ambient language K fixed, as in the paper, and tests the
controllable events. The function of the same name in PiTCT replaces the ambient language by a smaller one in each
iteration, and its result may be larger. This variant is obtained with the argument `update_ambient=True`.

## Reproduce numerical results in the paper

The notebook [`notebooks/maxobs.ipynb`](notebooks/maxobs.ipynb) runs the examples and the case study, and
compares every value with the paper. It takes less than a minute and can be run in the browser:
[![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/OMUCAI/MaxObs/blob/main/notebooks/maxobs.ipynb)

The same results, and some more, are obtained from the command line:

| Command | Result |
|---|---|
| `python examples/loading_cell.py` | the running example: the blocking and the nonblocking supervisor |
| `python examples/agv.py --repeat 15` | Table II, with median computing times |
| `python examples/agv_all.py` | comparison with sup CO(K) for all 1023 sets of unobservable controllable events; some minutes |
| `pytest` | the numbers in the paper, random plants checked against the definitions by enumeration, and, if PiTCT is installed, the compatibility with it |
| `python tests/test_random.py 1 100000` | more random plants |

## Project page

`docs/index.html` is the project page. On GitHub: Settings → Pages → deploy from branch `main`, folder `/docs`.

## License

Apache License 2.0.

## Citation

```bibtex
@misc{cai_ambient,
  author = {Kai Cai},
  title  = {Maximally Permissive Nonblocking Supervision Under Partial Observation:
            Relative Observability with Supremal Ambient Languages},
  note   = {Preprint},
  year   = {2026}
}
```
