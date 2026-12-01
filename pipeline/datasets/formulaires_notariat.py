"""Formulaires et manuels imprimés du notariat (IA), 1618-1896 : chaque volume = 1 doc,
3 séries de m/3 pages consécutives (une par tiers du volume : modèles d'actes, corps, tables)."""
from plan import P
from datasets import _ia, _ia_pages

DATASET = "formulaires_notariat"
FAMILLE = P[DATASET]["famille"]
IDS = ["bub_gb_i1qO9pKlvOsC", "1715lasciencepar01ferr", "lascienceparfait02ferr", "1771lasciencepar02ferr",
       "leparfaitnotaire01mass", "formulairegn00prud", "lemanueldunotai00hubegoog", "manuelthoriquee00frangoog"]


def plan(rng):
    m = P[DATASET]["m"] // 3
    docs = []
    for it in _ia.items("identifier:(" + " OR ".join(IDS) + ")"):
        n = _ia_pages.npages(it["identifier"])
        if not n:
            continue
        pages = []
        for t in range(3):
            lo, hi = t * n // 3, (t + 1) * n // 3 - m
            s = rng.randint(lo, max(lo, hi))
            pages += range(s, min(s + m, n))
        docs.append(_ia.doc(it, _ia.year_of(it), sorted(set(pages))))
    return docs
