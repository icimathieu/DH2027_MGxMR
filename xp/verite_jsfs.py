"""Référence pour JSFS 2009-2020 : couche texte des PDF natifs (LaTeX) de Numdam, au format de lignes_pero.py.

uv run --with pymupdf python verite_jsfs.py <manifest JSFS> <dossier des PDF (rempli au besoin)> <sortie.tsv.gz>

Numdam ajoute une page de garde : le décalage (0 ou 1) est déduit du nombre de pages du PDF, par article.
Avant 2009, les PDF sont des numérisations avec OCR : pas une référence.
"""
import csv
import gzip
import re
import sys
import time
import urllib.request
from collections import defaultdict
from pathlib import Path

import pymupdf as fitz

MAN, PDF, OUT = sys.argv[1], Path(sys.argv[2]), sys.argv[3]
PDF.mkdir(parents=True, exist_ok=True)
POINTS = re.compile(r"[.\s]+")
docs = defaultdict(list)
for r in csv.DictReader(open(MAN, encoding="utf-8")):
    if int(r["annee"]) >= 2009:
        docs[r["doc_id"]].append(r)
n = [0, 0]
with gzip.open(OUT, "wt", encoding="utf-8") as g:
    g.write("uuid\ti\tx0\ty0\tx1\ty1\tyb\tconf\ttexte\n")
    for doc_id, rows in sorted(docs.items()):
        f = PDF / f"{doc_id}.pdf"
        if not f.exists():
            req = urllib.request.Request(f"https://www.numdam.org/item/{doc_id}.pdf", headers={"User-Agent": "Mozilla/5.0 (recherche)"})
            f.write_bytes(urllib.request.urlopen(req, timeout=120).read())
            time.sleep(1.5)
        d = fitz.open(f)
        dec = d.page_count - len(rows)
        print(doc_id, "pages PDF", d.page_count, "pages du manifest", len(rows), "décalage", dec)
        if dec not in (0, 1):
            continue
        for r in rows:
            n[0] += 1
            page = d[int(r["page"]) + dec]
            dd = page.get_text("dict")
            if any(b["type"] == 1 and abs(fitz.Rect(b["bbox"])) > 0.3 * abs(page.rect) for b in dd["blocks"]):
                continue
            L = [(l["bbox"], " ".join("".join(s["text"] for s in l["spans"]).split())) for b in dd["blocks"] if b["type"] == 0 for l in b["lines"]]
            L = [(b, t) for b, t in L if t and not POINTS.fullmatch(t)]
            if sum(len(t) for _, t in L) < 50:
                continue
            n[1] += 1
            for i, ((x0, y0, x1, y1), t) in enumerate(L):
                g.write(f"{r['uuid']}\t{i}\t{x0:.0f}\t{y0:.0f}\t{x1:.0f}\t{y1:.0f}\t{y1:.0f}\tpdf\t{t}\n")
print("pages", n[0], "nativement numériques", n[1])
