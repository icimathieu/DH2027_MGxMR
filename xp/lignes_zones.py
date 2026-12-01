"""Croise les lignes d'un modèle de lignes (PERO, Kraken, HTRflow) avec les blocs de Chandra : ponctuation par zone.

python lignes_zones.py <lignes_chandra.tsv.gz> <lignes_modele.tsv.gz> <sortie.csv>

Chaque ligne est rattachée au plus petit bloc Chandra qui contient son centre : zone = tab (Table, Form,
Table-Of-Contents), texte (les autres blocs de texte), marge (Page-Header, Page-Footer), hors (aucun bloc).
Sortie : effectifs par page, zone et classe de longueur de ligne (caractères hors espaces).
"""
import csv
import gzip
import sys
from collections import Counter, defaultdict

from feat_ponct import BLANC, CONDUITE, FILET, NUM, SQ

TAB = {"Table", "Form", "Table-Of-Contents"}
MARGE = {"Page-Header", "Page-Footer"}
BORNES = [(1, 5), (6, 10), (11, 20), (21, 40), (41, 80), (81, 10 ** 6)]


def classe(n):
    for a, b in BORNES:
        if a <= n <= b:
            return f"{a}-{b}" if b < 10 ** 6 else f"{a}+"


blocs = defaultdict(set)
with gzip.open(sys.argv[1], "rt", encoding="utf-8") as g:
    next(g)
    for ligne in g:
        p = ligne.split("\t", 8)
        blocs[p[0]].add((float(p[2]), float(p[3]), float(p[4]), float(p[5]), p[7]))

agg = defaultdict(Counter)
with gzip.open(sys.argv[2], "rt", encoding="utf-8") as g:
    next(g)
    for ligne in g:
        p = ligne.rstrip("\n").split("\t")
        if len(p) < 9 or p[0] not in blocs:
            continue
        s = NUM.sub("", FILET.sub(" ", BLANC.sub(" ", CONDUITE.sub(" ", p[8])))).strip()
        n = len("".join(s.split()))
        if not n:
            continue
        cx, cy = (float(p[2]) + float(p[4])) / 2, (float(p[3]) + float(p[5])) / 2
        dans = [(((x1 - x0) * (y1 - y0)), lab) for x0, y0, x1, y1, lab in blocs[p[0]] if x0 <= cx <= x1 and y0 <= cy <= y1]
        lab = min(dans)[1] if dans else None
        zone = "hors" if lab is None else "tab" if lab in TAB else "marge" if lab in MARGE else "texte"
        sq = SQ.findall(s)
        a = agg[(p[0], zone, classe(n))]
        a["lignes"] += 1
        a["car"] += n
        a["ponct"] += bool(sq)
        a["signes"] += len(sq)
        a["virgule"] += s.count(",")
        a["point"] += s.count(".")
        a["fin_point"] += s[-1] in ".!?"
        a["chiffres"] += sum(ch.isdigit() for ch in s)

cols = ["lignes", "car", "ponct", "signes", "virgule", "point", "fin_point", "chiffres"]
with open(sys.argv[3], "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["uuid", "zone", "longueur", *cols])
    for (u, z, c), a in agg.items():
        w.writerow([u, z, c, *(a[k] for k in cols)])
print(len(agg), "lignes de sortie")
