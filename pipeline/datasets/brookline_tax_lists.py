from plan import P
from datasets import _ia, _ia_pages

DATASET = "brookline_tax_lists"
FAMILLE = P[DATASET]["famille"]


def plan(rng):
    return _ia_pages.tout(_ia.items("collection:publiclibraryofbrookline AND title:(tax)"))
