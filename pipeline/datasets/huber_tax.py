from plan import P
from datasets import _ia, _ia_pages

DATASET = "huber_tax"
FAMILLE = P[DATASET]["famille"]


def plan(rng):
    return _ia_pages.tout(_ia.items("title:(Huber) AND title:(tax) AND title:(Walter)"))
