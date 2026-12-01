import re

from plan import P
from datasets import _ia, _ia_pages

DATASET = "almanach_royal"
FAMILLE = P[DATASET]["famille"]


def plan(rng):
    its = _ia.items("identifier:almanachroyal*")
    for it in its:
        m = re.match(r"almanachroyal(1[78]\d\d)", it["identifier"])
        it["annee"] = int(m.group(1)) if m else _ia.year_of(it)
    return _ia_pages.carotter(rng, its, P[DATASET])
