"""Maximally permissive nonblocking supervision under partial observation:
relative observability with supremal ambient languages."""
from .algorithms import maxconobs, maxconobs_closed, supconrobs, family
from .des import (init, create, sync, allevents, supcon, statenum, transnum, trans, marker, events, is_nonblocking)

__version__ = "0.1.0"
