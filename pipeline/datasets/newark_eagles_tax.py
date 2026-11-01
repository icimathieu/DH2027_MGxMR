from plan import P
from datasets import _ia, _ia_pages

DATASET = "newark_eagles_tax"
FAMILLE = P[DATASET]["famille"]


def plan(rng):
    return _ia_pages.tout(_ia.items("collection:npleagles AND title:tax*"))
