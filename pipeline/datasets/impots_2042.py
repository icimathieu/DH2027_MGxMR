"""impots.gouv.fr, famille 2042 : millésimes en ligne (page statique) + antérieurs via la Wayback Machine (CDX).
Formulaires seulement : les notices (2041-NOT…) sont exclues. Avant 2011 : rien de récupérable par le CDX."""
import html
import json
import re

import fitz

from common import DELAY, ROOT, get, pdf_local
from plan import P

DATASET = "impots_2042"
FAMILLE = P[DATASET]["famille"]
DELAY["www.impots.gouv.fr"] = 1
DELAY["web.archive.org"] = 2
SITE = "https://www.impots.gouv.fr"
DOSSIERS = ("2042", "2042-nr", "2042-ifi")


def _live():
    h = get(f"{SITE}/formulaire/2042/declaration-des-revenus").text
    out = {}
    for href, lab in re.findall(r'<a[^>]+href="(/sites/default/files/formulaires/2042/\d{4}/[^"]+\.pdf)"[^>]*>(.*?)</a>', h, re.S):
        lab = html.unescape(re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", lab))).strip()
        if lab.startswith("Formulaire"):
            out[href.split("/formulaires/")[1]] = (SITE + href, lab)
    return out


def _wayback():
    cache = ROOT / "_cache" / f"{DATASET}_cdx.json"  # liste figée au premier succès complet du CDX
    if cache.exists():
        return json.loads(cache.read_text())
    out = {}
    for base in ("portail/files", "sites/default/files"):
        for dos in DOSSIERS:
            r = get("https://web.archive.org/cdx/search/cdx", params={
                "url": f"impots.gouv.fr/{base}/formulaires/{dos}/", "matchType": "prefix", "collapse": "urlkey",
                "filter": ["statuscode:200", "mimetype:application/pdf"], "fl": "timestamp,original"}, timeout=300)
            for ts, orig in (l.split() for l in r.text.splitlines() if l.strip()):
                m = re.search(r"/formulaires/((2042[^/]*)/(\d{4})/[^/]+\.pdf)$", orig)
                if m and m.group(2) == dos:
                    out.setdefault(m.group(1), (f"https://web.archive.org/web/{ts}id_/{orig}", ""))
    cache.parent.mkdir(parents=True, exist_ok=True)
    cache.write_text(json.dumps(out))
    return out


def _notice(src):
    with fitz.open(pdf_local(src)) as d:
        t = d[0].get_text().upper()
        notice = "NOTICE" in t[:600] or "CALENDRIER POUR DÉCLARER" in t or re.search(r"-NOT\b|\bNOT-|N[°O]\s*2041", t)
        return d.page_count, bool(notice), " ".join(t.split()[:12])


def plan(rng):
    cands = _wayback()
    try:
        cands.update(_live())
    except Exception as e:
        print(f"[{DATASET}] page en ligne inaccessible : {e}")
    docs = []
    for rel, (src, lab) in sorted(cands.items()):
        try:
            n, notice, debut = _notice(src)
        except Exception as e:
            print(f"[{DATASET}] PDF illisible {src} : {e}")
            continue
        if notice:
            continue
        dos, an, fic = rel.split("/")
        docs.append({"annee": int(an), "doc_id": f"{dos}_{an}_{fic[:-4]}", "cote": lab or debut, "source_url": src,
                     "pages": [{"pdf": src, "index": i, "key": f"{rel}#{i}"} for i in range(n)]})
    return docs
