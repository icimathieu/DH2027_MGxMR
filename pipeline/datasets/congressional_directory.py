"""Congressional Directory (GovInfo, collection CDIR) : 2 éditions par carotte, 30 pages consécutives dans le PDF entier.
Liste via l'API (clé api.data.gov dans GOVINFO_KEY, sinon DEMO_KEY) ; nombre de pages via le MODS (sans clé)."""
import os
import re

from common import DELAY, get, nearest, pdf_npages, run_pages
from plan import P

DATASET = "congressional_directory"
FAMILLE = P[DATASET]["famille"]
DELAY["api.govinfo.gov"] = 4
DELAY["www.govinfo.gov"] = 1
GOV = "https://www.govinfo.gov"


def _editions():
    url = "https://api.govinfo.gov/collections/CDIR/1860-01-01T00:00:00Z"
    params = {"offsetMark": "*", "pageSize": 1000, "api_key": os.environ.get("GOVINFO_KEY", "DEMO_KEY")}
    out = []
    while True:
        j = get(url, params=params).json()
        out += j["packages"]
        if not j.get("nextPage") or not j["packages"]:
            break
        params["offsetMark"] = re.search(r"offsetMark=([^&]+)", j["nextPage"]).group(1)
    for e in out:
        e["annee"] = int(e["dateIssued"][:4])
    return sorted(out, key=lambda e: e["packageId"])


def _npages(pid, pdf):
    m = re.search(r"<extent>(\d+) digital object pages", get(f"{GOV}/metadata/pkg/{pid}/mods.xml").text)
    return int(m.group(1)) if m else pdf_npages(pdf)


def plan(rng):
    p = P[DATASET]
    eds, docs, vus = _editions(), [], set()
    for a in range(p["debut"], p["fin"] + 1, p["pas"]):
        for e in nearest(rng, [e for e in eds if e["packageId"] not in vus], a, p["k"], p["fenetre"]):
            pid = e["packageId"]
            vus.add(pid)
            pdf = f"{GOV}/content/pkg/{pid}/pdf/{pid}.pdf"
            pages = run_pages(rng, _npages(pid, pdf), p["m"], marge=10)
            docs.append({"annee": a, "doc_id": pid, "cote": e["title"], "source_url": f"{GOV}/app/details/{pid}",
                         "pages": [{"pdf": pdf, "index": i} for i in pages]})
    return docs
