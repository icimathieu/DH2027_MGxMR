"""Régions D-FINE LADaS par page (boîtes de score >= 0,5, seuil du predict officiel), regroupées par classe SegmOnto.

python feat_dfine.py <dfine_data> <sortie.csv>

cv_h_entry : coefficient de variation de la hauteur des entrées (MainZone-Entry) : faible = entrées régulières
"""
import csv
import json
import statistics as st
import sys
from collections import defaultdict
from pathlib import Path

GROUPES = {"Entry": ("MainZone-Entry",), "P": ("MainZone-P", "MainZone-Continued", "MainZone-Lg", "MainZone-Sp"),
           "ListItem": ("MainZone-ListItem",), "Head": ("MainZone-Head",), "Table": ("TableZone",), "Form": ("FormZone",),
           "Marge": ("MarginTextZone",), "Paratexte": ("NumberingZone", "RunningTitleZone", "QuireMarksZone"),
           "Signature": ("MainZone-Signature",), "Graphique": ("GraphicZone", "FigureZone", "DropCapitalZone"),
           "Tampon": ("StampZone",)}


def groupe(lab):
    for g, pref in GROUPES.items():
        if lab.startswith(pref):
            return g
    return "Autre"


src, dst = Path(sys.argv[1]), Path(sys.argv[2])
cols = ["uuid", "n_boites"] + [f"{p}_{g}" for g in [*GROUPES, "Autre"] for p in ("nb", "aire")] + ["cv_h_entry"]
with open(dst, "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(cols)
    n = 0
    for j in sorted(src.rglob("*_dfine.json")):
        d = json.load(open(j))
        W, H = d["image_size"]
        nb, aire, he = defaultdict(int), defaultdict(float), []
        bs = [b for b in d["boxes"] if b["score"] >= 0.5]
        for b in bs:
            x0, y0, x1, y1 = b["bbox"]
            g = groupe(b["label"])
            nb[g] += 1
            aire[g] += max(0, x1 - x0) * max(0, y1 - y0) / (W * H)
            if g == "Entry":
                he.append(y1 - y0)
        cv = st.pstdev(he) / st.mean(he) if len(he) > 2 and st.mean(he) else ""
        w.writerow([d["uuid"], len(bs)] + [x for g in [*GROUPES, "Autre"] for x in (nb[g], round(aire[g], 4))]
                   + [round(cv, 3) if cv != "" else ""])
        n += 1
print(n, "pages")
