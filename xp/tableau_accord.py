"""Lignes LaTeX du tableau d'accord (tab:accord) : référence, accord entre modèles et données retenues, par jeu de données.

uv run --with pandas python tableau_accord.py > resultats/ponctuation/tab_accord.tex

Accord = indice de Jaccard pondéré sur les caractères de la page (accord.py), médiane des pages ; L = lettres, S = signes.
Référence = transcription publique, ou couche texte du PDF source pour les pages nativement numériques (verite_pdf.py).
Une paire n'est donnée que si au moins 10 pages ont été lues par les deux sources.
Trois dernières colonnes : modèles dont les sorties sont utilisées dans les analyses (explo.SECOND) ; aucune coche = jeu de données écarté.
"""
import sys

import pandas as pd

from explo import FAMILLES, RAC, SECOND, XP

COUL = dict(zip(FAMILLES, "RDAICS"))
TITRE = {"fisc_roles": "Rôles d'impôt", "fisc_declarations": "Déclarations fiscales", "PV_actes": "Actes notariés",
         "inventaires_apres_deces": "Inventaires après décès", "annuaires_catalogues": "Annuaires et catalogues",
         "articles_scientifiques": "Articles scientifiques"}
PAIRES = [("gt", "chandra"), ("gt", "pero"), ("gt", "kraken"), ("chandra", "pero"), ("chandra", "kraken")]
NCOL = 1 + 2 * len(PAIRES) + 3
e = pd.read_csv(RAC / "data/infer/etat_pages.csv")[["uuid", "famille", "dataset", "chandra"]]
a = pd.read_csv(XP / "accord_pages.csv").merge(e, on="uuid")
a = a[(a.chandra == "ok") | (~a.a.eq("chandra") & ~a.b.eq("chandra"))]
a = a[(a.let_a >= 50) & (a.let_b >= 50)]
g = a.groupby(["dataset", "a", "b"]).agg(L=("J_let", "median"), S=("J_ponct", "median"), n=("uuid", "size"))
fr = lambda v: f"{v:.2f}".replace(".", ",")
OUI = "$\\checkmark$"
for f in FAMILLES:
    print(f"\\rowcolor{{fam{COUL[f]}}}\\multicolumn{{{NCOL}}}{{@{{}}l}}{{\\textbf{{{TITRE[f]}}}}} \\\\")
    for ds in sorted(e[e.famille == f].dataset.unique(), key=str.lower):
        c = []
        for p in PAIRES:
            if (ds, *p) in g.index and g.loc[(ds, *p)].n >= 10:
                r = g.loc[(ds, *p)]
                c += [fr(r.L), fr(r.S)]
                if p[0] == "gt":
                    print(f"   {ds} : référence / {p[1]} sur {int(r.n)} pages", file=sys.stderr)
            else:
                c += ["--", "--"]
        s = SECOND.get(ds)
        c += [OUI if s else "", OUI if s == "pero" else "", OUI if s == "kraken" else ""]
        nom = ds.replace("_", "\\_")
        print(f"\\rowcolor{{fam{COUL[f]}}}\\texttt{{{nom}}} & " + " & ".join(c) + " \\\\")
