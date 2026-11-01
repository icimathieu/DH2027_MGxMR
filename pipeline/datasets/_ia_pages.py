"""Compléments à _ia : nombre réel de pages (imagecount compte aussi les mires et cartons non affichés)
et carottes disjointes (chaque item ne sert qu'à la carotte la plus proche)."""
import json
import re
from urllib.parse import quote

from common import DELAY, ROOT, get, run_pages
from datasets import _ia

CACHE = ROOT / "_ia_npages.json"  # comptes gardés d'un lancement à l'autre
_n = json.loads(CACHE.read_text()) if CACHE.exists() else {}


def _compte(ident):
    """Pages affichées : scandata, sinon contenu du zip JP2, lus sur le serveur principal de l'item
    (les miroirs de /download et le IIIF renvoient parfois 500)."""
    j = get(f"https://archive.org/metadata/{ident}", timeout=30).json()
    if "d1" not in j:
        return 0
    DELAY.setdefault(j["d1"], 0.5)
    noms = [f["name"] for f in j.get("files", [])]
    sd = [n for n in noms if n.endswith("_scandata.xml")]
    if sd:
        xml = get(f"https://{j['d1']}{j['dir']}/{quote(sd[0])}", timeout=60).text
        return sum("<addToAccessFormats>false" not in pg for pg in re.findall(r"<page .*?</page>", xml, re.S))
    z = [n for n in noms if n.endswith("_jp2.zip")]
    if z:
        html = get(f"https://{j['d1']}/view_archive.php?archive={quote(j['dir'] + '/' + z[0])}", timeout=60).text
        return len(set(re.findall(r"_(\d{4})\.jp2<", html)))
    return 0


def npages(ident):
    if ident not in _n:
        _n[ident] = _compte(ident)
        try:
            CACHE.write_text(json.dumps(_n))
        except OSError:
            pass
    return _n[ident]


def carotter(rng, its, p):
    cs = list(range(p["debut"], p["fin"] + 1, p["pas"]))
    bins = {a: [] for a in cs}
    for it in sorted(its, key=lambda x: x["identifier"]):
        y = it.get("annee") or _ia.year_of(it)
        if y is None:
            continue
        a = min(cs, key=lambda c: abs(c - y))
        if abs(a - y) <= p["fenetre"]:
            bins[a].append(it)
    docs = []
    for a in cs:
        pool, got = bins[a], 0
        rng.shuffle(pool)
        for it in pool:
            if got == p["k"]:
                break
            n = npages(it["identifier"])
            if n:
                docs.append(_ia.doc(it, a, run_pages(rng, n, p["m"])))
                got += 1
    return docs


def tout(its):
    docs = []
    for it in sorted(its, key=lambda x: x["identifier"]):
        n = npages(it["identifier"])
        if n:
            docs.append(_ia.doc(it, it.get("annee") or _ia.year_of(it) or "sans_date", range(n)))
    return docs
