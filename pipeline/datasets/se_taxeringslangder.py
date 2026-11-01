"""Peu de volumes numérisés : Härjedalen 1748-1807 (3 vol. pluriannuels), Lövånger 1862-1910 (1 vol.),
Västerbotten E IV 1887-1915 (vol. annuels). Rien entre 1808 et 1861.
Dans un volume pluriannuel, la série de pages est placée au prorata de l'année de la carotte."""
from common import run_pages
from datasets import _ra
from plan import P

DATASET = "se_taxeringslangder"
FAMILLE = P[DATASET]["famille"]
COTES = {"SE/ÖLA/10867/VOL./239", "SE/ÖLA/10867/VOL./240", "SE/ÖLA/10867/VOL./241", "SE/HLA/1100017/Vol/438"}


def plan(rng):
    p = P[DATASET]
    f = p["fenetre"]
    vols = [v for v in _ra.records("taxeringslängder") if v["cote"] in COTES]
    vols += [v for v in _ra.records("1030006") if v["cote"].startswith("SE/HLA/1030006/E IV/")]
    car = {a: [v for v in vols if v["debut"] - f <= a <= v["fin"] + f]
           for a in range(p["debut"], p["fin"] + 1, p["pas"])}
    par_carotte = round(p["X"] / sum(1 for c in car.values() if c))
    docs, vus = [], set()
    for a, c in car.items():
        c = [v for v in c if v["id"] not in vus]
        choix = rng.sample(c, min(p["k"], len(c)))
        for v in choix:
            n, m = len(_ra.bildids(v)), -(-par_carotte // len(choix))
            if v["fin"] > v["debut"]:
                fr = min(1, max(0, (a - v["debut"]) / (v["fin"] - v["debut"])))
                s = int(fr * max(0, n - m))
                idx = list(range(s, min(n, s + m)))
            else:
                vus.add(v["id"])
                idx = run_pages(rng, n, m)
            docs.append(_ra.doc(v, a, idx))
    return docs
