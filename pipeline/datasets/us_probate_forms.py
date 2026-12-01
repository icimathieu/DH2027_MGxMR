"""Recueils imprimés de formulaires de probate américains (Internet Archive, 1830-1920), domaine public.
k recueils par décennie ; dans chacun, m pages consécutives à partir de la 1re page dont l'OCR IA mentionne
« inventory » ou « appraisement » (index hOCR d'IA), sinon m pages au hasard."""
import gzip
import json
import re

from common import get, run_pages
from datasets import _ia, _ia_pages
from plan import P

DATASET = "us_probate_forms"
FAMILLE = P[DATASET]["famille"]


def page_inventaire(ident):
    try:
        base = f"https://archive.org/download/{ident}/{ident}"
        txt = gzip.decompress(get(f"{base}_hocr_searchtext.txt.gz").content).decode("utf-8", "replace")
        idx = json.loads(gzip.decompress(get(f"{base}_hocr_pageindex.json.gz").content))
    except Exception:
        return None
    m = re.search(r"\binventor(y|ies)\b|\bappraise?ment\b", txt, re.I)
    if not m:
        return None
    return next((i for i, r in enumerate(idx) if r[0] <= m.start() < r[1]), None)


def plan(rng):
    p = P[DATASET]
    its = [it for it in _ia.items("title:probate AND title:(forms OR blanks)")
           if (y := _ia.year_of(it)) and p["debut"] - 5 <= y <= p["fin"] + 5]
    for it in its:
        it["annee"] = _ia.year_of(it)
    its.sort(key=lambda x: x["identifier"])
    docs = []
    for a in range(p["debut"], p["fin"] + 1, p["pas"]):
        pool = [it for it in its if abs(it["annee"] - a) <= p["fenetre"]]
        for it in rng.sample(pool, min(p["k"], len(pool))):
            n = _ia_pages.npages(it["identifier"])
            if not n:
                continue
            s = page_inventaire(it["identifier"])
            idx = list(range(s, min(n, s + p["m"]))) if s is not None else run_pages(rng, n, p["m"])
            docs.append(_ia.doc(it, a, idx))
    return docs
