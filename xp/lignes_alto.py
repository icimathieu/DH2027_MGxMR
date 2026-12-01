"""Texte et géométrie de chaque ligne ALTO (Kraken, HTRflow), même format TSV que lignes_pero.py.

python lignes_alto.py <dossier> <suffixe, ex. _kraken.alto.xml> <sortie.tsv.gz>

conf = moyenne des WC des String (vide si absent) ; yb = bas de la ligne
"""
import gzip
import re
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

src, suf, dst = Path(sys.argv[1]), sys.argv[2], sys.argv[3]
n = 0
with gzip.open(dst, "wt", encoding="utf-8") as f:
    f.write("uuid\ti\tx0\ty0\tx1\ty1\tyb\tconf\ttexte\n")
    for x in sorted(src.rglob(f"*{suf}")):
        try:
            root = ET.parse(x).getroot()
        except ET.ParseError:
            continue
        ns = re.match(r"\{.*\}", root.tag).group(0) if root.tag.startswith("{") else ""
        for i, tl in enumerate(root.iter(f"{ns}TextLine")):
            ss = tl.findall(f"{ns}String")
            t = " ".join(s.get("CONTENT", "") for s in ss).replace("\t", " ").replace("\n", " ")
            wc = [float(s.get("WC")) for s in ss if s.get("WC")]
            g = lambda k: float(tl.get(k, 0) or 0)
            x0, y0 = g("HPOS"), g("VPOS")
            x1, y1 = x0 + g("WIDTH"), y0 + g("HEIGHT")
            conf = f"{sum(wc) / len(wc):.3f}" if wc else ""
            f.write(f"{x.name[:36]}\t{i}\t{x0:.0f}\t{y0:.0f}\t{x1:.0f}\t{y1:.0f}\t{y1:.0f}\t{conf}\t{t}\n")
        n += 1
print(n, "pages")
