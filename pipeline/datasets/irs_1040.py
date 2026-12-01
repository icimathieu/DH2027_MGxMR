"""IRS Prior-Year Forms : Form 1040 + ses annexes (Schedule A, B, C…) par millésime, sans instructions ni versions espagnoles.
Liste lue sur la page de recherche irs.gov. Exclus : 1864, et les recréations vectorielles de 2000-2001
(créateur « MECCA(TM) 2000 » : 1913, 1916, 1917, 1919, 1931, 1932).
Si le total dépasse X, plafond de pages par millésime (le f1040 est toujours gardé, annexes tirées au hasard)."""
import re

import fitz

from common import DELAY, get, pdf_local
from plan import P

DATASET = "irs_1040"
FAMILLE = P[DATASET]["famille"]
DELAY["www.irs.gov"] = 1
LISTE = "https://www.irs.gov/prior-year-forms-and-instructions"
ROW = re.compile(r'href="/pub/irs-prior/(f1040[a-z0-9]*--(\d{4})\.pdf)"[^>]*>([^<]*)</a>\s*</td>\s*<td[^>]*>([^<]*)</td>')


def _liste():
    out, page = [], 0
    while True:
        h = get(LISTE, params={"find": "1040", "items_per_page": 200, "page": page}).text
        rows = ROW.findall(h)
        if not rows:
            return out
        out += [(f, int(a), n.strip(), t.strip()) for f, a, n, t in rows
                if re.fullmatch(r"Form 1040( \(Schedule [^)]+\))?", n.strip())]
        page += 1


def _pdf(url):
    """(nombre de pages, recréation ?)"""
    with fitz.open(pdf_local(url)) as d:
        return d.page_count, "MECCA(TM) 2000" in (d.metadata.get("creator") or "")


def plan(rng):
    p = P[DATASET]
    an = {}
    for f, a, n, t in sorted(set(_liste())):
        if p["debut"] <= a <= p["fin"]:
            url = f"https://www.irs.gov/pub/irs-prior/{f}"
            npg, recree = _pdf(url)
            if recree:
                continue
            an.setdefault(a, []).append({"annee": a, "doc_id": f[:-4], "cote": f"{n} — {t}", "source_url": url,
                                         "pages": [{"pdf": url, "index": i} for i in range(npg)]})
    for a, ds in an.items():  # f1040 d'abord, puis les annexes dans un ordre aléatoire
        ds.sort(key=lambda d: not d["doc_id"].startswith("f1040--"))
        rest = ds[1:]
        rng.shuffle(rest)
        an[a] = ds[:1] + rest

    def garde(cap):
        out = []
        for ds in an.values():
            n = 0
            for i, d in enumerate(ds):
                if i and n + len(d["pages"]) > cap:
                    continue
                out.append(d)
                n += len(d["pages"])
        return out

    total = lambda c: sum(len(d["pages"]) for d in garde(c))
    cap = max(sum(len(d["pages"]) for d in ds) for ds in an.values())
    while cap > 1 and total(cap) > p["X"]:
        cap -= 1
    return sorted(garde(cap), key=lambda d: d["annee"])
