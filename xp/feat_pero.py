"""Caractéristiques géométriques par page, depuis les PAGE XML de PERO (lignes : polygone, ligne de base, confiance).

python feat_pero.py <pero_data> <sortie.csv>

taquets  : nb de positions de début de ligne (x, tolérance 1 % de la largeur) partagées par >= 3 lignes
rangs    : part des lignes dont la ligne de base est à la même hauteur qu'une autre ligne (cellules d'une même rangée)
cv_larg  : coefficient de variation de la largeur des lignes (prose ≈ faible, formulaire ≈ fort)
"""
import csv
import statistics as st
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

NS = "{http://schema.primaresearch.org/PAGE/gts/pagecontent/2019-07-15}"


def pts(e):
    return [tuple(map(float, p.split(","))) for p in e.get("points").split()]


def grappes(vals, tol):
    """Nombre de grappes 1D (valeurs triées, écart < tol) de taille >= 3."""
    n, k, prec = 0, 0, None
    for v in sorted(vals):
        if prec is not None and v - prec > tol:
            n += k >= 3
            k = 0
        k, prec = k + 1, v
    return n + (k >= 3)


src, dst = Path(sys.argv[1]), Path(sys.argv[2])
cols = ["famille", "dataset", "annee", "doc", "uuid", "W", "H", "n_regions", "n_lignes", "n_car", "conf",
        "h_med", "cv_h", "cv_larg", "couverture", "taquets", "rangs"]
with open(dst, "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(cols)
    n = 0
    for x in sorted(src.rglob("*_pero.xml")):
        fam, ds, an, doc = x.relative_to(src).parts[:4]
        page = ET.parse(x).getroot().find(f"{NS}Page")
        W, H = float(page.get("imageWidth")), float(page.get("imageHeight"))
        L = []
        for tl in page.iter(f"{NS}TextLine"):
            c = pts(tl.find(f"{NS}Coords"))
            xs, ys = [p[0] for p in c], [p[1] for p in c]
            b = tl.find(f"{NS}Baseline")
            yb = st.median(p[1] for p in pts(b)) if b is not None else max(ys)
            te = tl.find(f"{NS}TextEquiv")
            txt = te.findtext(f"{NS}Unicode") or ""
            L.append((min(xs), max(xs) - min(xs), max(ys) - min(ys), yb, float(te.get("conf", 0)), len(txt.strip())))
        nr = len(page.findall(f"{NS}TextRegion"))
        if not L:
            w.writerow([fam, ds, an, doc, x.name[:36], W, H, nr, 0, 0, "", "", "", "", 0, 0, 0])
            continue
        x0, lg, h, yb, cf, nc = zip(*L)
        car = sum(nc)
        conf = sum(c * k for c, k in zip(cf, nc)) / car if car else st.mean(cf)
        hm = st.median(h)
        cv = lambda v: st.pstdev(v) / st.mean(v) if len(v) > 1 and st.mean(v) else 0
        ys = sorted(yb)
        tol = max(3.0, 0.5 * hm)
        rang = sum(1 for i, y in enumerate(ys) if (i and y - ys[i - 1] < tol) or (i + 1 < len(ys) and ys[i + 1] - y < tol))
        w.writerow([fam, ds, an, doc, x.name[:36], W, H, nr, len(L), car, round(conf, 3), round(hm, 1),
                    round(cv(h), 3), round(cv(lg), 3), round(sum(a * b for a, b in zip(lg, h)) / (W * H), 4),
                    grappes(x0, 0.01 * W), round(rang / len(L), 3)])
        n += 1
print(n, "pages")
