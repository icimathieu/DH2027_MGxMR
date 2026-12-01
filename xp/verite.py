"""Vérités terrain disponibles, au format de lignes_pero.py (une ligne TSV par ligne de texte).

python verite.py <data/gt> <sortie_dir>

LECTAUREP Bronod et répertoires : ALTO du dépôt HTR-United (type de ligne dans la colonne conf : Print / Handwritten / …).
Testaments de Poilus : TEI de l'édition ; texte découpé aux <pb> et <lb> ; deux versions :
  gt      = état du manuscrit (<sic>, <orig>, <abbr>)
  gtcorr  = texte régularisé par les éditeurs (<corr>, <reg>, <expan>)
Sorties : lignes_gt.tsv.gz, lignes_gtcorr.tsv.gz (Poilus seulement)
"""
import csv
import gzip
import re
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

GT, OUT = Path(sys.argv[1]), Path(sys.argv[2])
TEI = "{http://www.tei-c.org/ns/1.0}"
ENT = "uuid\ti\tx0\ty0\tx1\ty1\tyb\tconf\ttexte\n"


def manifest(nom):
    return list(csv.DictReader(open(GT / "manifests" / f"{nom}.csv", encoding="utf-8")))


def alto(f):
    root = ET.parse(f).getroot()
    ns = re.match(r"\{.*\}", root.tag).group(0)
    tags = {t.get("ID"): t.get("LABEL") for t in root.iter(f"{ns}OtherTag")}
    for tl in root.iter(f"{ns}TextLine"):
        t = " ".join(s.get("CONTENT", "") for s in tl.findall(f"{ns}String")).replace("\t", " ")
        g = lambda k: float(tl.get(k, 0) or 0)
        yield (g("HPOS"), g("VPOS"), g("HPOS") + g("WIDTH"), g("VPOS") + g("HEIGHT"), tags.get(tl.get("TAGREFS"), ""), t)


def tei_pages(f, corr):
    """{id du graphic: [lignes]} ; corr=False : état du manuscrit, True : texte régularisé."""
    root = ET.parse(f).getroot()
    garde, jette = ("corr", "reg", "expan") if corr else ("sic", "orig", "abbr"), ("sic", "orig", "abbr") if corr else ("corr", "reg", "expan")
    pages, cur = {}, [None]

    def ecrit(t):
        if cur[0] is not None and t:
            pages[cur[0]][-1] += re.sub(r"\s+", " ", t)

    def marche(e):
        nom = e.tag.replace(TEI, "")
        if nom == "pb":
            cur[0] = (e.get("facs") or "").lstrip("#")
            pages.setdefault(cur[0], [""])
        elif nom == "lb" and cur[0] is not None:
            pages[cur[0]].append("")
        elif nom in jette or nom in ("note", "fw"):
            pass
        else:
            ecrit(e.text)
            for c in e:
                marche(c)
            if nom in ("p", "head", "signed", "dateline", "item", "closer", "opener") and cur[0] is not None:
                pages[cur[0]].append("")
        ecrit(e.tail)

    txt = root.find(f"{TEI}text")
    if txt is not None:
        marche(txt)
    urls = {g.get("{http://www.w3.org/XML/1998/namespace}id"): g.get("url") for g in root.iter(f"{TEI}graphic")}
    return {urls.get(k, k): [l.strip() for l in v if l.strip()] for k, v in pages.items()}


n = {"bronod": 0, "repertoires": 0, "poilus": 0}
with gzip.open(OUT / "lignes_gt.tsv.gz", "wt", encoding="utf-8") as f, gzip.open(OUT / "lignes_gtcorr.tsv.gz", "wt", encoding="utf-8") as fc:
    f.write(ENT)
    fc.write(ENT)
    for nom, dossier in (("lectaurep_bronod", "bronod"), ("lectaurep_repertoires", "repertoires")):
        for r in manifest(nom):
            p = r["page_url"].split("/data/")[1].rsplit(".", 1)[0]          # bronod1/0001
            a, b = p.rsplit("/", 1)
            x = GT / dossier / f"data__{a.replace('/', '__')}__alto__{b}.xml"
            if not x.exists():
                continue
            for i, (x0, y0, x1, y1, typ, t) in enumerate(alto(x)):
                f.write(f"{r['uuid']}\t{i}\t{x0:.0f}\t{y0:.0f}\t{x1:.0f}\t{y1:.0f}\t{y1:.0f}\t{typ}\t{t}\n")
            n[dossier] += 1
    par_url = {}
    for r in manifest("testaments_poilus"):
        par_url[re.search(r"/iiif/2/([^/]+)/", r["page_url"]).group(1)] = r["uuid"]
    for x in sorted((GT / "poilus").rglob("will_*.xml")):
        for sortie, corr in ((f, False), (fc, True)):
            for url, lignes in tei_pages(x, corr).items():
                u = par_url.get(url)
                if not u:
                    continue
                for i, t in enumerate(lignes):
                    sortie.write(f"{u}\t{i}\t0\t0\t0\t0\t0\t\t{t}\n")
                n["poilus"] += not corr
print(n)
