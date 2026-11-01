"""Aide Riksarkivet : recherche data.riksarkivet.se (≤ 1000 notices par requête) + IIIF lbiiif."""
import re

from common import DELAY, get

DELAY["data.riksarkivet.se"] = 1
DELAY["lbiiif.riksarkivet.se"] = 1
SIZE = "!3000,3000"


def records(text, **kw):
    """Volumes numérisés (avec manifeste) ; tri déterministe par cote."""
    j = get("https://data.riksarkivet.se/api/records",
            params={"text": text, "only_digitised_materials": "true", "limit": 1000,
                    "facet": "ObjectType:Record", "sort": "alphaAsc", **kw}).json()
    if j["totalHits"] > 1000:
        print(f"[ra] attention : {j['totalHits']} notices pour {text} {kw}, 1000 lues", flush=True)
    out = []
    for it in j["items"]:
        m, img = it["metadata"], it["_links"].get("image")
        ys = [int(y) for y in re.findall(r"\b(1[5-9]\d\d)\b", m.get("date") or "")]
        if img and ys:
            out.append({"id": it["id"], "cote": m.get("referenceCode", ""), "date": m.get("date", ""),
                        "debut": ys[0], "fin": ys[-1], "manifest": img[0]})
    return sorted(out, key=lambda v: v["cote"])


def bildids(v):
    if "bild" not in v:
        v["bild"] = [c["id"].split("arkis!")[1].split("/")[0] for c in get(v["manifest"]).json()["items"]]
    return v["bild"]


def doc(v, annee, idx):
    b = bildids(v)
    return {"annee": annee, "doc_id": v["manifest"].split("arkis!")[1].split("/")[0],
            "cote": f'{v["cote"]} ({v["date"].strip(" -")})',
            "source_url": f'https://sok.riksarkivet.se/arkiv/{v["id"]}',
            "pages": [{"url": f"https://lbiiif.riksarkivet.se/arkis!{b[i]}/full/{SIZE}/0/default.jpg"} for i in idx]}
