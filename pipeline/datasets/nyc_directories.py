"""Annuaires de New York : Manhattan (NYPL, PDF sur S3, 1849-1923) + Brooklyn (BPL sur Internet Archive, 1822-1908).
Par carotte : 1 volume de chaque ville quand les deux existent (sinon 2 de la même), 25 pages consécutives.
Nombre de pages d'un PDF NYPL = nombre de sauts de page (\\f) de son .txt OCR (bien plus léger que le PDF).
Annuaires téléphoniques de la collection BPL exclus. ⚠️ Le scraping télécharge les PDF entiers (0,25-3,8 Go)."""
import json
import re

from common import DELAY, ROOT, get, nearest, run_pages
from datasets import _ia
from plan import P

DATASET = "nyc_directories"
FAMILLE = P[DATASET]["famille"]
S3 = "https://spacetime-nypl-org.s3.amazonaws.com/city-directories"
README = "https://raw.githubusercontent.com/hadro/new-york-city-directories/master/readme.md"
DELAY["spacetime-nypl-org.s3.amazonaws.com"] = 1


def _nypl():
    noms = sorted(set(re.findall(r"/pdfs/([0-9][0-9.\-a-z]*)\.pdf", get(README).text)))
    return [{"annee": int(n[:4]), "nom": n} for n in noms]


def _npages(nom, cache):
    if nom not in cache:
        r = get(f"{S3}/txt/{nom}.txt", stream=True, timeout=600)
        cache[nom] = sum(c.count(b"\f") for c in r.iter_content(1 << 20))
    return cache[nom]


def plan(rng):
    p = P[DATASET]
    bk = [it for it in _ia.items("collection:brooklynpubliclibrary AND title:directory")
          if "telephone" not in it.get("title", "").lower() and int(it.get("imagecount") or 0)]
    for it in bk:
        it["annee"] = _ia.year_of(it)
    ny = _nypl()
    fcache = ROOT / "_cache" / f"{DATASET}_npages.json"
    cache = json.loads(fcache.read_text()) if fcache.exists() else {}
    docs = []
    for a in range(p["debut"], p["fin"] + 1, p["pas"]):
        cb, cn = (nearest(rng, pool, a, p["k"], p["fenetre"]) for pool in (bk, ny))
        if cb and cn:
            cb, cn = cb[:1], cn[:1]
        for it in cb:
            docs.append(_ia.doc(it, a, run_pages(rng, int(it["imagecount"]), p["m"], marge=10)))
        for v in cn:
            pdf = f"{S3}/pdfs/{v['nom']}.pdf"
            docs.append({"annee": a, "doc_id": f"nypl_{v['nom']}", "cote": f"New York City Directory {v['nom']}",
                         "source_url": pdf, "pages": [{"pdf": pdf, "index": i}
                                                      for i in run_pages(rng, _npages(v["nom"], cache), p["m"], marge=10)]})
    fcache.parent.mkdir(parents=True, exist_ok=True)
    fcache.write_text(json.dumps(cache))
    return docs
