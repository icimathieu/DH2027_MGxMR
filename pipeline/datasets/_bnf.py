"""Aide BnF : images via openapi.bnf.fr (IIIF v3, jamais gallica.bnf.fr), sources Nakala en cache, carottage par vues de listes."""
from common import DELAY, ROOT, get, run_pages

DELAY["openapi.bnf.fr"] = 15  # BnF : ≈ 5 req/min tolérées
DELAY["api.nakala.fr"] = 1


def img(ark, f):
    return {"url": f"https://openapi.bnf.fr/iiif/image/v3/ark:/12148/{ark}/f{f}/full/max/0/default.jpg"}


def nakala(slug, doi, name):
    """Fichier d'un dépôt Nakala, téléchargé une fois dans ROOT/_src/<slug>/."""
    dest = ROOT / "_src" / slug / name
    if not dest.exists():
        files = get(f"https://api.nakala.fr/datas/{doi}").json()["files"]
        sha1 = next(f["sha1"] for f in files if f["name"] == name)
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes(get(f"https://api.nakala.fr/data/{doi}/{sha1}").content)
    return dest


def merge(segs):
    """Fusionne les plages (ark, début, fin) qui se chevauchent ou se touchent."""
    out = []
    for ark, a, b in sorted(segs):
        if out and out[-1][0] == ark and a <= out[-1][2] + 1:
            out[-1][2] = max(out[-1][2], b)
        else:
            out.append([ark, a, b])
    return [tuple(s) for s in out]


def take(rng, segs, m):
    """m vues consécutives dans une plage assez longue ; sinon on enchaîne plusieurs plages."""
    longs = [s for s in segs if s[2] - s[1] + 1 >= m]
    if longs:
        ark, a, b = rng.choice(longs)
        return [(ark, a + i) for i in run_pages(rng, b - a + 1, m)]
    out = []
    for ark, a, b in rng.sample(segs, len(segs)):
        out += [(ark, f) for f in range(a, b + 1)][: m - len(out)]
    return sorted(out)


def carotter(rng, cands, p):
    """cands = [{"annee", "doc_id", "cote", "segs": [(ark, f_début, f_fin)], "liste": bool}].
    k docs à ±fenetre ans, docs de listes d'abord ; si moins de k docs, les k×m vues sont réparties sur ceux qui existent."""
    docs = []
    for a in range(p["debut"], p["fin"] + 1, p["pas"]):
        pool = [c for c in cands if abs(c["annee"] - a) <= p["fenetre"]]
        pool = rng.sample(pool, len(pool))
        pick, vus = [], set()
        for c in sorted(pool, key=lambda c: not c["liste"]):  # listes d'abord, 1 doc par groupe (doublons « _alt »)
            if len(pick) < p["k"] and c.get("groupe", c["doc_id"]) not in vus:
                pick.append(c)
                vus.add(c.get("groupe", c["doc_id"]))
        for c in pick:
            pages = take(rng, c["segs"], p["k"] * p["m"] // len(pick))
            docs.append({"annee": a, "doc_id": c["doc_id"], "cote": c["cote"],
                         "source_url": f"https://gallica.bnf.fr/ark:/12148/{pages[0][0]}/f{pages[0][1]}",
                         "pages": [img(ark, f) for ark, f in pages]})
    return docs
