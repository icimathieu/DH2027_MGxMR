"""Accord entre deux sources de texte, page par page, sans alignement : sacs de caractères.

python accord.py <dossier des lignes_*.tsv.gz> <sortie.csv>

Pour chaque paire (a, b) et chaque page lue par les deux :
  J_let   : Jaccard pondéré des lettres et chiffres (minuscules) = somme des min / somme des max
  J_ponct : idem sur les signes de ponctuation ; rappel = min / a, precision = min / b (a = référence)
  <signe>_a, <signe>_b, <signe>_min : effectifs par signe
Séparateurs numériques, points de conduite, blancs et filets retirés (comme feat_ponct.py).
Chandra : tous les blocs sauf images et figures.
gt = transcription de référence publique, ou couche texte du PDF source pour les pages nativement numériques.
"""
import csv
import gzip
import sys
from collections import Counter, defaultdict
from pathlib import Path

from feat_ponct import BLANC, CONDUITE, FILET, NUM

SIGNES = {",": "virgule", ".": "point", ";": "pv", ":": "dp", "-": "tiret", "(": "parenth", ")": "parenth", "!": "excl_int",
          "?": "excl_int", '"': "guillemets", "«": "guillemets", "»": "guillemets"}
NORM = str.maketrans({"–": "-", "—": "-", "“": '"', "”": '"', "„": '"', "’": "'", "[": "(", "]": ")"})
PAIRES = [("gt", "chandra"), ("gt", "kraken"), ("gt", "pero"), ("gt", "gtcorr"), ("gtcorr", "chandra"), ("gtcorr", "kraken"),
          ("chandra", "pero"), ("chandra", "kraken"), ("chandra", "htrflow"), ("kraken", "htrflow"), ("pero", "kraken"),
          ("pero", "htrflow")]
CL = ["virgule", "point", "pv", "dp", "tiret", "parenth", "excl_int", "guillemets"]


def sacs(fichiers, chandra=False):
    let, pon = defaultdict(Counter), defaultdict(Counter)
    for f in fichiers:
        with gzip.open(f, "rt", encoding="utf-8") as g:
            next(g)
            for ligne in g:
                p = ligne.rstrip("\n").split("\t")
                if len(p) < 9 or (chandra and p[7] in ("Figure", "Image", "Diagram", "Picture")):
                    continue
                s = NUM.sub("", FILET.sub(" ", BLANC.sub(" ", CONDUITE.sub(" ", p[8])))).translate(NORM)
                for ch in s.lower():
                    if ch.isalnum():
                        let[p[0]][ch] += 1
                    elif ch in SIGNES:
                        pon[p[0]][SIGNES[ch]] += 1
    return let, pon


def jac(a, b):
    k = set(a) | set(b)
    mx = sum(max(a[x], b[x]) for x in k)
    return sum(min(a[x], b[x]) for x in k) / mx if mx else float("nan")


src, dst = Path(sys.argv[1]), sys.argv[2]
S = {}
for m in sorted({x for p in PAIRES for x in p}):
    # gt : transcriptions publiques (verite.py) + couche texte des PDF nativement numériques (verite_pdf.py, verite_jsfs.py)
    S[m] = sacs([src / f"lignes_{m}.tsv.gz"] + (sorted(src.glob("lignes_gtpdf*.tsv.gz")) if m == "gt" else []), m == "chandra")
    print(m, len(S[m][0]), "pages")
with open(dst, "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["uuid", "a", "b", "let_a", "let_b", "J_let", "ponct_a", "ponct_b", "ponct_min", "J_ponct"]
               + [f"{c}_{x}" for c in CL for x in ("a", "b", "min")])
    for a, b in PAIRES:
        (la, pa), (lb, pb) = S[a], S[b]
        for u in la.keys() & lb.keys():
            A, B = pa.get(u, Counter()), pb.get(u, Counter())
            w.writerow([u, a, b, sum(la[u].values()), sum(lb[u].values()), round(jac(la[u], lb[u]), 4),
                        sum(A.values()), sum(B.values()), sum(min(A[c], B[c]) for c in CL), round(jac(A, B), 4)]
                       + [x for c in CL for x in (A[c], B[c], min(A[c], B[c]))])
