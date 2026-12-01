"""Ponctuation par page, depuis un fichier de lignes (lignes_pero.py, lignes_alto.py, lignes_chandra.py, verite.py).

python feat_ponct.py <lignes.tsv.gz> <sortie.csv> [--chandra]

Segment = ligne physique (PERO, Kraken, HTRflow, vérité terrain) ; paragraphe, item ou cellule (Chandra).
--chandra : en-têtes et pieds de page, figures et images exclus ; « tab » = blocs Table, Form, Table-Of-Contents.
Comptés à part puis retirés du texte : points de conduite (. . . ou …), blancs à remplir (___), filets (---),
séparateurs numériques (12.50, 1,000, 3/4, 10:30), marques de répétition (" 〃 „ seuls ; do, ditto, id, idem).
point_abrev : point suivi d'une minuscule, d'un chiffre ou d'un autre signe ; point_final : les autres.
Squelette d'un segment = suite de ses signes (ex. « ,,. ») ; sq_H : entropie (bits) des squelettes de la page,
sq_modal_part : part des segments qui ont le squelette le plus fréquent.
"""
import csv
import gzip
import math
import re
import sys
from collections import Counter

CONDUITE = re.compile(r"(?:\.\s?){3,}|…+")
BLANC = re.compile(r"_{3,}")
FILET = re.compile(r"[-–—=]{3,}")
NUM = re.compile(r"(?<=\d)[.,:/](?=\d)")
DITTO_S = re.compile(r'(?:(?<=\s)|^)(?:["〃„”“]{1,2}|\'\')(?=\s|$)')
DITTO_M = re.compile(r"(?:(?<=\s)|^)(?:do|d[°o]|ditto|id|idem)\.?(?=\s|$)", re.I)
ABREV = re.compile(r"\.(?=\s?[a-zà-ÿ0-9,;:)\-])")
TIRET = re.compile(r"[–—]|(?<!\w)-|-(?!\w)")
CLASSES = {"virgule": ",", "point": ".", "pv": ";", "dp": ":", "excl_int": "!?", "parenth": "()[]", "guillemets": "«»“”„\""}
SQ = re.compile(r"[.,;:!?()]|[–—]|(?<!\w)-|-(?!\w)")
EXCLUS = {"Page-Header", "Page-Footer", "Figure", "Image", "Diagram", "Picture"}
TAB = {"Table", "Form", "Table-Of-Contents"}
COLS = ["n_car", "n_seg", "n_seg_tab", "car_tab", "car_seg_med", "n_mots", "n_lettres", "n_maj", "n_chiffres", *CLASSES, "tiret",
        "point_abrev", "point_final", "sep_num", "n_conduite", "n_blancs", "n_filets", "n_ditto", "ditto_signe", "ditto_mot",
        "fin_point", "fin_virg", "fin_sans", "ponct_seg", "seg_2signes", "sq_n", "sq_H", "sq_modal_part", "sq_modal"]


def mesures(segs, tab=()):
    """segs : liste de segments ; tab : indices des segments en tableau."""
    r = Counter()
    long, sq = [], Counter()
    for i, s in enumerate(segs):
        ds, dm = len(DITTO_S.findall(s)), len(DITTO_M.findall(s))
        r["ditto_signe"] += ds
        r["ditto_mot"] += dm
        s = DITTO_M.sub(" ", DITTO_S.sub(" ", s)).strip()
        if not s:
            r["n_ditto"] += 1          # segment réduit à une marque de répétition
            continue
        r["n_conduite"] += len(CONDUITE.findall(s))
        r["n_blancs"] += len(BLANC.findall(s))
        r["n_filets"] += len(FILET.findall(s))
        s = FILET.sub(" ", BLANC.sub(" ", CONDUITE.sub(" ", s))).strip()
        r["sep_num"] += len(NUM.findall(s))
        s = NUM.sub("", s)
        if not s:
            continue
        nc = len("".join(s.split()))
        r["n_seg"] += 1
        r["n_car"] += nc
        r["n_mots"] += len(s.split())
        long.append(nc)
        if i in tab:
            r["n_seg_tab"] += 1
            r["car_tab"] += nc
        r["n_lettres"] += sum(ch.isalpha() for ch in s)
        r["n_maj"] += sum(ch.isupper() for ch in s)
        r["n_chiffres"] += sum(ch.isdigit() for ch in s)
        for k, cs in CLASSES.items():
            r[k] += sum(s.count(ch) for ch in cs)
        r["tiret"] += len(TIRET.findall(s))
        ab = len(ABREV.findall(s))
        r["point_abrev"] += ab
        r["point_final"] += s.count(".") - ab
        fin = s[-1]
        r["fin_point"] += fin in ".!?"
        r["fin_virg"] += fin in ",;:"
        r["fin_sans"] += fin.isalnum()
        k = "".join("-" if m in "–—-" else m for m in SQ.findall(s))[:8]
        sq[k] += 1
        r["ponct_seg"] += bool(k)
        r["seg_2signes"] += len(k) >= 2
    long.sort()
    r["car_seg_med"] = long[len(long) // 2] if long else 0
    n = sum(sq.values())
    if n:
        r["sq_n"] = len(sq)
        r["sq_H"] = round(-sum(v / n * math.log2(v / n) for v in sq.values()), 3)
        m, v = sq.most_common(1)[0]
        r["sq_modal_part"] = round(v / n, 3)
        r["sq_modal"] = m or "∅"
    return r


if __name__ == "__main__":
    src, dst, chandra = sys.argv[1], sys.argv[2], "--chandra" in sys.argv
    with open(dst, "w", newline="") as f, gzip.open(src, "rt", encoding="utf-8") as g:
        w = csv.writer(f)
        w.writerow(["uuid", *COLS])
        next(g)
        n, cur, segs, tab = 0, None, [], set()

        def vide():
            global n
            if cur:
                r = mesures(segs, tab)
                w.writerow([cur, *(r[k] for k in COLS)])
                n += 1

        for ligne in g:
            p = ligne.rstrip("\n").split("\t")
            u, typ, t = p[0], p[7], p[8].strip() if len(p) > 8 else ""
            if u != cur:
                vide()
                cur, segs, tab = u, [], set()
            if not t or (chandra and typ in EXCLUS):
                continue
            if chandra and typ in TAB:
                tab.add(len(segs))
            segs.append(t)
        vide()
    print(n, "pages")
