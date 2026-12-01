"""Texte et géométrie de chaque ligne PERO (PAGE XML), une ligne TSV par ligne de texte.

python lignes_pero.py <pero_data> <sortie.tsv.gz>

colonnes : uuid, i (ordre dans le XML), x0, y0, x1, y1, yb (ligne de base), conf, texte
"""
import gzip
import statistics as st
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

NS = "{http://schema.primaresearch.org/PAGE/gts/pagecontent/2019-07-15}"


def pts(e):
    return [tuple(map(float, p.split(","))) for p in e.get("points").split()]


src, dst = Path(sys.argv[1]), sys.argv[2]
n = 0
with gzip.open(dst, "wt", encoding="utf-8") as f:
    f.write("uuid\ti\tx0\ty0\tx1\ty1\tyb\tconf\ttexte\n")
    for x in sorted(src.rglob("*_pero.xml")):
        page = ET.parse(x).getroot().find(f"{NS}Page")
        for i, tl in enumerate(page.iter(f"{NS}TextLine")):
            c = pts(tl.find(f"{NS}Coords"))
            xs, ys = [p[0] for p in c], [p[1] for p in c]
            b = tl.find(f"{NS}Baseline")
            yb = st.median(p[1] for p in pts(b)) if b is not None else max(ys)
            te = tl.find(f"{NS}TextEquiv")
            t = (te.findtext(f"{NS}Unicode") or "").replace("\t", " ").replace("\n", " ")
            f.write(f"{x.name[:36]}\t{i}\t{min(xs):.0f}\t{min(ys):.0f}\t{max(xs):.0f}\t{max(ys):.0f}\t{yb:.0f}\t{float(te.get('conf', 0)):.3f}\t{t}\n")
        n += 1
print(n, "pages")
