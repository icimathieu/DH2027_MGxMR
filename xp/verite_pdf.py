"""Référence pour les pages nativement numériques : couche texte du PDF source, au format de lignes_pero.py.

python verite_pdf.py <raw_data> <_pdf_cache> <sortie.tsv.gz>      (sur rog : PDF déjà en cache, pymupdf dans ~/dh2027/.venv)

Jeux de données tirés de PDF : irs_1040, impots_2042, indian_itr, congressional_directory.
Une page n'est retenue que si elle est nativement numérique : du texte dans le PDF et aucune image couvrant plus de 30 % de la page
(un PDF numérisé porte une image pleine page et, parfois, un OCR invisible : ce n'est pas une référence).
Colonne conf : « pdf ». Les valeurs des champs de formulaire remplis sont ajoutées (elles sont visibles sur l'image).
"""
import csv
import gzip
import hashlib
import re
import sys
from pathlib import Path

import pymupdf as fitz

RAW, CACHE, OUT = Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3]
JEUX = ["fisc_declarations/irs_1040", "fisc_declarations/impots_2042", "fisc_declarations/indian_itr",
        "annuaires_catalogues/congressional_directory"]


POINTS = re.compile(r"[.\s]+")


def cache(url):
    return CACHE / (hashlib.sha1(url.encode()).hexdigest() + ".pdf")


n = {}
with gzip.open(OUT, "wt", encoding="utf-8") as g:
    g.write("uuid\ti\tx0\ty0\tx1\ty1\tyb\tconf\ttexte\n")
    for j in JEUX:
        ds = j.split("/")[1]
        n[ds] = [0, 0, 0]   # pages, PDF trouvés, pages nativement numériques
        ouverts = {}
        for r in csv.DictReader(open(RAW / j / "manifest.csv", encoding="utf-8")):
            n[ds][0] += 1
            url, _, idx = r["page_url"].rpartition("#")
            f = next((c for c in (cache(url), cache(r["source_url"])) if c.exists()), None)
            if f is None or not idx.isdigit():
                continue
            n[ds][1] += 1
            if f not in ouverts:
                if len(ouverts) > 20:
                    ouverts.popitem()[1].close()
                ouverts[f] = fitz.open(f)
            page = ouverts[f][int(idx)]
            aire = abs(page.rect)
            d = page.get_text("dict")
            if any(b["type"] == 1 and abs(fitz.Rect(b["bbox"])) > 0.3 * aire for b in d["blocks"]):
                continue
            L = [(l["bbox"], "".join(s["text"] for s in l["spans"])) for b in d["blocks"] if b["type"] == 0 for l in b["lines"]]
            L += [(tuple(w.rect), str(w.field_value)) for w in page.widgets() if w.field_type_string == "Text" and w.field_value]
            L = [(b, " ".join(t.split())) for b, t in L if t.strip() and not POINTS.fullmatch(t)]   # points de conduite isolés
            if sum(len(t) for _, t in L) < 50:
                continue
            n[ds][2] += 1
            sx, sy = float(r["width"]) / page.rect.width, float(r["height"]) / page.rect.height
            for i, ((x0, y0, x1, y1), t) in enumerate(L):
                g.write(f"{r['uuid']}\t{i}\t{x0 * sx:.0f}\t{y0 * sy:.0f}\t{x1 * sx:.0f}\t{y1 * sy:.0f}\t{y1 * sy:.0f}\tpdf\t{t}\n")
for ds, v in n.items():
    print(ds, "pages", v[0], "PDF en cache", v[1], "nativement numériques", v[2])
