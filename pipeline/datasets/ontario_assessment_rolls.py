from plan import P
from datasets import _ia, _ia_pages

DATASET = "ontario_assessment_rolls"
FAMILLE = P[DATASET]["famille"]
HORS = ("sale", "land for", "uncollected", "vacant")


def plan(rng):
    its = _ia.items("(collection:region_of_peel_archives_at_pama OR collection:cityofbellevillerecords) AND title:(assessment)")
    its = [i for i in its if not any(h in i["title"].lower() for h in HORS)]
    return _ia_pages.carotter(rng, its, P[DATASET])
