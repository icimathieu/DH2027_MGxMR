from plan import P
from datasets import _ia, _ia_pages

DATASET = "formulaires_1913_1919"
FAMILLE = P[DATASET]["famille"]


def plan(rng):
    its = _ia.items("identifier:(incometaxreturno1913unit OR formssupplements00stanrich)")
    for it in its:
        it["annee"] = 1913 if it["identifier"].startswith("incometax") else 1919
    return _ia_pages.tout(its)
