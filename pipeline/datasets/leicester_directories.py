"""Doc = 1 manifeste IIIF (un annuaire ou une partie d'annuaire). Carottes creuses avant 1820 :
on y prend plus de pages par annuaire pour viser X / (carottes non vides) images par carotte."""
import re

from common import DELAY, get, run_pages
from plan import P

DATASET = "leicester_directories"
FAMILLE = P[DATASET]["famille"]
DELAY["leicester.contentdm.oclc.org"] = 1
DELAY["cdm16445.contentdm.oclc.org"] = 1
COLL = "https://leicester.contentdm.oclc.org/iiif/2/p16445coll4/manifest.json"


def pages(url):
    out = []
    for c in get(url).json()["sequences"][0]["canvases"]:
        s = c["images"][0]["resource"]["service"]
        size = "full" if max(s["width"], s["height"]) <= 3000 else "!3000,3000"
        out.append(f'{s["@id"]}/full/{size}/0/default.jpg')
    return out


def plan(rng):
    p, docs = P[DATASET], []
    its = []
    for m in get(COLL).json()["manifests"]:
        y = re.search(r"\b(1[6-9]\d\d)\b", m["label"])
        if "reprint" in m["label"]:  # Gore 1766 : réédition moderne recomposée, pas le document d'époque
            continue
        its.append({"annee": int(y.group(1)) if y else None, "label": m["label"],
                    "url": m["@id"].replace("http://", "https://")})
    its.sort(key=lambda x: x["url"])
    car = range(p["debut"], p["fin"] + 1, p["pas"])
    cible = round(p["X"] / sum(any(x["annee"] and abs(x["annee"] - a) <= p["fenetre"] for x in its) for a in car))
    for a in car:
        pool = [x for x in its if x["annee"] and abs(x["annee"] - a) <= p["fenetre"] and "vu" not in x]
        choix = rng.sample(pool, min(p["k"], len(pool)))
        for x in choix:
            x["vu"] = True
            pg = pages(x["url"])
            idx = run_pages(rng, len(pg), -(-cible // len(choix)))
            docs.append({"annee": a, "doc_id": x["url"].split(":")[-1].split("/")[0], "cote": x["label"],
                         "source_url": "https://leicester.contentdm.oclc.org/digital/collection/p16445coll4/id/"
                                       + x["url"].split(":")[-1].split("/")[0],
                         "pages": [{"url": pg[i]} for i in idx]})
    return docs
