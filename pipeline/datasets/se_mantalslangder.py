from common import run_pages
from datasets import _ra
from plan import P

DATASET = "se_mantalslangder"
FAMILLE = P[DATASET]["famille"]


def plan(rng):
    p, docs, vus = P[DATASET], [], set()
    for a in range(p["debut"], p["fin"] + 1, p["pas"]):
        vols = [v for v in _ra.records("55203", year_min=a - p["fenetre"], year_max=a + p["fenetre"])
                if v["cote"].startswith("SE/RA/55203/55203.") and "/55203.00/" not in v["cote"]
                and abs(v["debut"] - a) <= p["fenetre"] and v["fin"] - v["debut"] <= 1 and v["id"] not in vus]
        for v in rng.sample(vols, min(p["k"], len(vols))):
            vus.add(v["id"])
            docs.append(_ra.doc(v, a, run_pages(rng, len(_ra.bildids(v)), p["m"])))
    return docs
