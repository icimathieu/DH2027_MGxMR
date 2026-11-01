"""Aide Internet Archive : lister des items (API scrape) et produire des Docs carottés."""
import re

from common import DELAY, get, nearest, run_pages

DELAY["archive.org"] = 0.5


def items(q, fields=("identifier", "title", "date", "year", "imagecount")):
    out, cursor = [], None
    while True:
        params = {"q": q, "fields": ",".join(fields), "count": 1000}
        if cursor:
            params["cursor"] = cursor
        j = get("https://archive.org/services/search/v1/scrape", params=params).json()
        out += j.get("items", [])
        cursor = j.get("cursor")
        if not cursor:
            return out


def year_of(it):
    for k in ("year", "date"):
        v = it.get(k)
        if v:
            m = re.search(r"(1[5-9]\d\d|20[0-2]\d)", str(v))
            if m:
                return int(m.group(1))
    m = re.search(r"(1[5-9]\d\d|20[0-2]\d)", it.get("title", ""))
    return int(m.group(1)) if m else None


def page_url(ident, n):
    return f"https://archive.org/download/{ident}/page/n{n}.jpg"


def doc(it, annee, pages):
    return {"annee": annee, "doc_id": it["identifier"], "cote": it.get("title", ""),
            "source_url": f"https://archive.org/details/{it['identifier']}",
            "pages": [{"url": page_url(it["identifier"], n)} for n in pages]}


def carotter(rng, its, p):
    """Carottes de plan.P : k items à ±fenetre ans, m pages consécutives chacun."""
    for it in its:
        it["annee"] = year_of(it)
    docs = []
    for a in range(p["debut"], p["fin"] + 1, p["pas"]):
        for it in nearest(rng, its, a, p["k"], p["fenetre"]):
            n = int(it.get("imagecount") or 0)
            if n:
                docs.append(doc(it, a, run_pages(rng, n, p["m"])))
    return docs


def tout(its):
    """Tous les items, toutes les pages ; carotte = année de l'item."""
    docs = []
    for it in its:
        n = int(it.get("imagecount") or 0)
        if n:
            docs.append(doc(it, year_of(it) or "sans_date", range(n)))
    return docs
