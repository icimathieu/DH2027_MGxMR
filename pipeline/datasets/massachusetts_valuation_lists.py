from plan import P
from datasets import _ia, _ia_pages

DATASET = "massachusetts_valuation_lists"
FAMILLE = P[DATASET]["famille"]
HORS = ("wayland", "notice", "note to", "military", "miscellaneous", "church")


def plan(rng):
    its = _ia.items("collection:regionaldigitizationmass AND title:(valuation OR assessors)", fields=("identifier", "title", "date", "year", "collection"))
    its = [i for i in its if "townofwaylandboardofassessors" not in i["collection"]
           and not any(h in i["title"].lower() for h in HORS)]
    return _ia_pages.carotter(rng, its, P[DATASET])
