"""Accord entre modèles sur la mise en page : recouvrement des zones de texte, page par page.

python accord_zones.py <data/xp> <dfine_data> <sortie.csv> <sortie_lignes.csv>

Chaque source donne un masque de la page (grille 120 x 160) = union de ses boîtes :
  pero, kraken, htrflow, gt : boîtes des lignes ; chandra : blocs porteurs de texte ; dfine : régions de score >= 0,5.
Pour chaque paire (a, b) : iou = |A∩B| / |A∪B| ; couv_a = part de A couverte par B ; couv_b = part de B couverte par A.
Un bloc contient l'interligne : entre lignes et blocs, c'est couv_a (lignes couvertes par les blocs) qui se lit.
Vérité terrain : lignes des ALTO LECTAUREP (Bronod, répertoires).
sortie_lignes : nombre de lignes par page et par modèle de lignes.
"""
import csv
import gzip
import json
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np

GW, GH = 120, 160
XP, DF = Path(sys.argv[1]), Path(sys.argv[2])
PAIRES = [("pero", "chandra"), ("pero", "dfine"), ("chandra", "dfine"), ("pero", "kraken"), ("kraken", "chandra"),
          ("kraken", "dfine"), ("htrflow", "kraken"), ("htrflow", "chandra"), ("gt", "pero"), ("gt", "kraken"),
          ("gt", "chandra"), ("gt", "dfine")]

dim = {}
with open(XP / "feat_pero.csv") as f:
    for r in csv.DictReader(f):
        dim[r["uuid"]] = (float(r["W"]), float(r["H"]))


def lignes(nom):
    b = defaultdict(set)
    with gzip.open(XP / f"lignes_{nom}.tsv.gz", "rt", encoding="utf-8") as g:
        next(g)
        for ligne in g:
            p = ligne.split("\t", 8)
            x0, y0, x1, y1 = map(float, p[2:6])
            if x1 > x0 and y1 > y0 and not (nom == "chandra" and p[7] in ("Figure", "Image", "Diagram", "Picture")):
                b[p[0]].add((x0, y0, x1, y1))
    return b


B = {m: lignes(m) for m in ("pero", "kraken", "htrflow", "gt", "chandra")}
B["dfine"] = defaultdict(set)
for j in DF.rglob("*_dfine.json"):
    d = json.load(open(j))
    B["dfine"][d["uuid"]] = {tuple(x["bbox"]) for x in d["boxes"] if x["score"] >= 0.5}
    dim.setdefault(d["uuid"], tuple(d["image_size"]))
print({m: len(v) for m, v in B.items()})


def masque(boites, W, H):
    m = np.zeros((GH, GW), bool)
    for x0, y0, x1, y1 in boites:
        a, b = int(max(0, x0) / W * GW), int(np.ceil(min(W, x1) / W * GW))
        c, d = int(max(0, y0) / H * GH), int(np.ceil(min(H, y1) / H * GH))
        m[c:max(d, c + 1), a:max(b, a + 1)] = True
    return m


with open(sys.argv[3], "w", newline="") as f, open(sys.argv[4], "w", newline="") as fl:
    w, wl = csv.writer(f), csv.writer(fl)
    w.writerow(["uuid", "a", "b", "iou", "couv_a", "couv_b", "aire_a", "aire_b"])
    wl.writerow(["uuid", "n_pero", "n_kraken", "n_htrflow", "n_gt", "n_chandra_blocs", "n_dfine"])
    for u, (W, H) in dim.items():
        M = {m: masque(B[m][u], W, H) for m in B if u in B[m]}
        wl.writerow([u] + [len(B[m][u]) if u in B[m] else "" for m in ("pero", "kraken", "htrflow", "gt", "chandra", "dfine")])
        for a, b in PAIRES:
            if a in M and b in M:
                A, Bm = M[a], M[b]
                i, un = (A & Bm).sum(), (A | Bm).sum()
                if un:
                    w.writerow([u, a, b, round(i / un, 4), round(i / A.sum(), 4) if A.sum() else "", round(i / Bm.sum(), 4) if Bm.sum() else "",
                                round(A.mean(), 4), round(Bm.mean(), 4)])
