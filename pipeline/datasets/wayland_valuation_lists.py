from plan import P
from datasets import _ia

DATASET = "wayland_valuation_lists"
FAMILLE = P[DATASET]["famille"]


def plan(rng):
    its = _ia.items("collection:townofwaylandboardofassessors AND title:(valuation OR residents OR assessors)")
    return _ia.carotter(rng, its, P[DATASET])
