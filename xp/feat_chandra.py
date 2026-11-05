"""Caractéristiques de mise en page par page, depuis les JSON Chandra (chunks : label + bbox en pixels).

python feat_chandra.py <chandra_data> <sortie.csv>
"""
import csv
import json
import re
import sys
from collections import defaultdict
from pathlib import Path

src, dst = Path(sys.argv[1]), Path(sys.argv[2])
BOUCLE = 10000
rows, labels = [], set()
for j in sorted(src.rglob("*_chandra.json")):
    fam, ds, an, doc = j.relative_to(src).parts[:4]
    d = json.load(open(j))
    W, H = d["page_box"][2], d["page_box"][3]
    aire, nb = defaultdict(float), defaultdict(int)
    for c in d["chunks"]:
        x0, y0, x1, y1 = c["bbox"]
        aire[c["label"]] += max(0, x1 - x0) * max(0, y1 - y0) / (W * H)
        nb[c["label"]] += 1
    labels |= set(aire)
    html = d.get("html") or ""
    r = {"famille": fam, "dataset": ds, "annee": an, "doc": doc, "uuid": d["uuid"], "W": W, "H": H,
         "n_blocs": len(d["chunks"]), "n_td": html.count("<td"), "n_tr": html.count("<tr"),
         "n_td_vide": len(re.findall(r"<td[^>]*>\s*</td>", html)), "n_case": html.count('type="checkbox"'),
         "n_car": len("".join((d.get("markdown") or "").split())), "tokens": d.get("token_count"),
         # sortie tronquée ou en boucle de répétition (ex. <th>-</th> x 1 875) : proche du plafond de 12 384 tokens
         "boucle": int((d.get("token_count") or 0) >= BOUCLE)}
    r.update({f"aire_{k}": round(v, 4) for k, v in aire.items()})
    r.update({f"nb_{k}": v for k, v in nb.items()})
    rows.append(r)

cols = list(rows[0])[:15] + sorted(f"aire_{k}" for k in labels) + sorted(f"nb_{k}" for k in labels)
with open(dst, "w", newline="") as f:
    w = csv.DictWriter(f, cols, restval=0)
    w.writeheader()
    w.writerows(rows)
print(len(rows), "pages ;", sorted(labels))
