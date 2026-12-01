"""Segments de texte Chandra (paragraphe, item, cellule), au format de lignes_pero.py.

python lignes_chandra.py <chandra_data> <sortie.tsv.gz>

x0..y1 = boîte du bloc qui contient le segment ; colonne conf = type du bloc (Text, Table, Form, Page-Header…)
"""
import gzip
import html
import json
import re
import sys
from pathlib import Path

SEP = re.compile(r"<br\s*/?>|</(?:p|li|td|th|tr|h\d|div|caption)>", re.I)
TAG = re.compile(r"<[^>]+>")
src, dst = Path(sys.argv[1]), sys.argv[2]
n = 0
with gzip.open(dst, "wt", encoding="utf-8") as f:
    f.write("uuid\ti\tx0\ty0\tx1\ty1\tyb\tconf\ttexte\n")
    for j in sorted(src.rglob("*_chandra.json")):
        d = json.load(open(j))
        i = 0
        for c in d["chunks"]:
            x0, y0, x1, y1 = c["bbox"]
            for s in html.unescape(TAG.sub(" ", SEP.sub("\n", c.get("content") or ""))).split("\n"):
                s = " ".join(s.split())
                if s:
                    f.write(f"{d['uuid']}\t{i}\t{x0:.0f}\t{y0:.0f}\t{x1:.0f}\t{y1:.0f}\t{y1:.0f}\t{c['label']}\t{s}\n")
                    i += 1
        n += 1
print(n, "pages")
