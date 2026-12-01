"""Steuerakten jüdischer Bürger (Staatsarchiv Ludwigsburg) : métadonnées via l'API Europeana,
images sur www2.landesarchiv-bw.de.
BLOQUÉ : le robots.txt de www2.landesarchiv-bw.de interdit tout (User-agent: * / Disallow: /).
Ne pas lever ce verrou sans accord écrit du Landesarchiv BW.
Plan : dossiers entiers ; carotte = début de la plage de dates arrondi à 5 ans ;
dossiers répartis à parts égales entre carottes jusqu'à ≈ X / 10 dossiers."""
import re

from common import DELAY, get
from plan import P

DATASET = "steuerakten_bw"
FAMILLE = P[DATASET]["famille"]
DELAY["api.europeana.eu"] = 1
DELAY["www2.landesarchiv-bw.de"] = 2
BLOQUE = "robots.txt de www2.landesarchiv-bw.de : Disallow: / pour tout robot (vérifié le 31/10/2026)"
API = "https://api.europeana.eu/record/v2"
KEY = "api2demo"


def items():
    out, cur = [], "*"
    while cur:
        j = get(f"{API}/search.json", params={"wskey": KEY, "query": '"Steuerakten jüdischer"', "rows": 100,
                                              "cursor": cur, "profile": "rich"}).json()
        out += j["items"]
        cur = j.get("nextCursor")
    return sorted(out, key=lambda i: i["id"])


def notice(eid):
    """(cote d'archive, vues triées) ; la cote évite de mettre le nom de la personne dans le manifest."""
    o = get(f"{API}{eid}.json", params={"wskey": KEY}).json()["object"]
    a = o["aggregations"][0]
    cote = next((v[0] for p in o["proxies"] for v in [p.get("dcIdentifier", {}).get("def", [])]
                 if v and "Bü" in v[0]), eid)
    urls = sorted(set([a["edmIsShownBy"]] + (a.get("hasView") or [])),
                  key=lambda u: int(re.search(r"_(\d{4})_2-", u).group(1)))
    return cote, urls


def _plan(rng):
    p = P[DATASET]
    car = {}
    for it in items():
        d = [t["def"] for t in it.get("edmTimespanLabel", []) if re.match(r"\d{4}-\d\d-\d\d", t["def"])]
        if not d:
            continue
        a = min(p["fin"], max(p["debut"], p["debut"] + p["pas"] * round((int(d[0][:4]) - p["debut"]) / p["pas"])))
        car.setdefault(a, []).append((it, d[0]))
    for c in car.values():
        rng.shuffle(c)
    choix, n = [], p["X"] // 10
    while len(choix) < n and any(car.values()):
        for a in sorted(car):
            if car[a] and len(choix) < n:
                choix.append((a, *car[a].pop()))
    docs = []
    for a, it, d in sorted(choix, key=lambda x: x[0]):
        cote, urls = notice(it["id"])
        docs.append({"annee": a, "doc_id": it["id"].split("/")[-1], "cote": f"{cote} [{d}]",
                     "source_url": it["edmIsShownAt"][0], "pages": [{"url": u} for u in urls]})
    return docs


def plan(rng):
    raise SystemExit(f"[{DATASET}] BLOQUÉ : {BLOQUE}")
