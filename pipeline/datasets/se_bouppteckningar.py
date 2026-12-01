"""Bouppteckningar (inventaires après décès) des tribunaux suédois, séries F II (Riksarkivet, IIIF, domaine public).
Doc = 1 volume dont les dates couvrent la carotte ; les volumes étant chronologiques, la série de m vues est placée
à la position de l'année dans le volume (comme se_taxeringslangder)."""
from common import run_pages
from datasets import _ra
from plan import P

DATASET = "se_bouppteckningar"
FAMILLE = P[DATASET]["famille"]


def serie_f2(cote):
    return "/F II" in cote or "/F 2" in cote


def plan(rng):
    p, docs, vus = P[DATASET], [], set()
    f, m = p["fenetre"], p["m"]
    for a in range(p["debut"], p["fin"] + 1, p["pas"]):
        vols = [v for v in _ra.records("bouppteckningar", year_min=a - f, year_max=a + f)
                if serie_f2(v["cote"]) and v["debut"] - f <= a <= v["fin"] + f and v["id"] not in vus]
        for v in rng.sample(vols, min(p["k"], len(vols))):
            vus.add(v["id"])
            n = len(_ra.bildids(v))
            if v["fin"] > v["debut"]:
                fr = min(1, max(0, (a - v["debut"]) / (v["fin"] - v["debut"])))
                s = min(max(0, int(fr * n) - m // 2 + rng.randint(-m, m)), max(0, n - m))
                idx = list(range(s, min(n, s + m)))
            else:
                idx = run_pages(rng, n, m)
            docs.append(_ra.doc(v, a, idx))
    return docs
