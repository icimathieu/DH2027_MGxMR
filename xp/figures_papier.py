"""Figures du brouillon pour 5.1 / 5.2, sur les jeux de données retenus (explo.SECOND) -> ../viz/papier/*.pdf|png, copiées dans ../latex/figures/

uv run --with pandas --with scipy --with matplotlib --with adjustText python figures_papier.py
LANGUE=en … : libellés en anglais, figures dans ../viz/papier_en/ (et copiées dans ../latex/figures/).

Vocabulaire : famille > jeu de données > document (pages qui vont ensemble) > page (unité de calcul).
Texte : Chandra (segments = paragraphes, items, cellules). Lignes physiques : PERO (imprimé) ou Kraken (manuscrit), cf. explo.SECOND.
"""
import os
from adjustText import adjust_text
import shutil
import warnings

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy.stats import spearmanr

from explo import FAM_RETENUES as FAMILLES
from explo import NOMS, PONCT, RAC, charger
from style import ENCRE2, SERIES

warnings.filterwarnings("ignore")
EN = os.environ.get("LANGUE") == "en"
OUT = RAC / "viz" / ("papier_en" if EN else "papier")
TRAD = {"signes de ponctuation pour 100 caractères (Chandra)": "punctuation marks per 100 characters (Chandra)", "signe": "mark", "« »": "“ ” « »",
        "texte courant": "running text", "liste": "list", "tableau": "table", "formulaire": "form", "titres, en-têtes, pieds": "titles, headers, footers", "100 %": "100%",
        "autres (notes, figures…)": "other (notes, figures…)", "type de bloc": "block type",
        "part de la surface de la page (%), par type de bloc (Chandra)": "share of the page area (%), by block type (Chandra)",
        "part des lignes ponctuées": "share of punctuated lines", "autres familles": "other families", "un point = un document": "one dot = one document",
        "part de la page en tableau ou formulaire (Chandra)": "share of the page in tables or forms (Chandra)",
        "taquets d'alignement par page (PERO)": "alignment stops per page (PERO)",
        "XVIIe siècle": "17th century", "XVIIIe siècle": "18th century", "XIXe siècle": "19th century", "XXe siècle": "20th century", "XXIe siècle": "21st century",
        "PONCTUATION": "PUNCTUATION", "MISE EN PAGE": "LAYOUT", "segments ponctués": "punctuated segments", "signes / 100 car.": "marks / 100 char.",
        "virgules / 100 car.": "commas / 100 char.", "points / 100 car.": "full stops / 100 char.", "schéma dominant": "dominant pattern",
        "surface en tableau": "table area", "cellules par page": "cells per page", "lignes par page": "lines per page",
        "taquets d'alignement": "alignment stops", "lignes en rangée": "lines in a row",
        "entre jeux de données d'une famille": "between datasets of a family", "entre documents d'un jeu de données": "between documents of a dataset",
        "entre pages d'un document": "between pages of a document", "jeux de données": "datasets", "seul": "only",
        "part de la variance des pages d'une famille située…": "share of the variance of a family's pages lying…",
        "Entre les documents": "Between documents", "Entre les pages d'un même document": "Between pages of the same document",
        "dispersion de la mise en page": "dispersion of layout",
        "dispersion de la ponctuation\n(écart-type ; 1 = tout le corpus retenu)": "dispersion of punctuation\n(standard deviation; 1 = whole retained corpus)",
        "un point = un jeu de données": "one dot = one dataset",
        "mise en page : part de la variance du jeu de données\nsituée entre les pages d'un même document": "layout: share of the dataset's variance\nlying between pages of the same document",
        "ponctuation : part de la variance du jeu de données\nsituée entre les pages d'un même document": "punctuation: share of the dataset's variance\nlying between pages of the same document",
        "ponctuation : part\ndes lignes ponctuées": "punctuation: share\nof punctuated lines", "mise en page : ": "layout: ",
        "part de la page\nen tableau ou formulaire": "share of the page\nin tables or forms",
        "part des lignes\nen rangée (colonnes, tableaux)": "share of lines\nin a row (columns, tables)"}
if EN:
    NOMS = {**NOMS, "fisc_roles": "Tax rolls", "fisc_declarations": "Tax returns", "PV_actes": "Notarial deeds",
            "annuaires_catalogues": "Directories and catalogues", "articles_scientifiques": "Scientific articles"}


def T(s):
    """Libellé dans la langue de la figure."""
    return TRAD.get(s, s) if EN else s


TAB = RAC / "xp" / "resultats" / "papier"
LATEX = RAC / "latex" / "figures"
for d in (OUT, TAB):
    d.mkdir(parents=True, exist_ok=True)
L = 5.9   # largeur du texte en pouces
plt.rcParams.update({"font.size": 7, "axes.titlesize": 7.5, "axes.labelsize": 7, "xtick.labelsize": 6.5, "ytick.labelsize": 6.5,
                     "legend.fontsize": 6.5, "figure.facecolor": "white", "axes.facecolor": "white", "savefig.facecolor": "white",
                     "grid.linewidth": 0.4, "axes.linewidth": 0.6, "axes.titleweight": "bold"})
GRIS = "#d3d2cd"
COUL = dict(zip(FAMILLES, [SERIES[3], SERIES[2], SERIES[1], SERIES[0], SERIES[6]]))
SIECLES = [1600, 1700, 1800, 1900, 2000]
C_SIECLE = dict(zip(SIECLES, ["#f2c14e", "#e8833a", "#c8405a", "#7b2d8e", "#1f1a5e"]))
LAB_S = {1600: "XVIIe", 1700: "XVIIIe", 1800: "XIXe", 1900: "XXe", 2000: "XXIe"}
res = []


def log(*a):
    print(*a)
    res.append(" ".join(map(str, a)))


def sauve(fig, nom, papier=True):
    """papier=False : variante gardée dans viz/papier, non copiée dans latex/figures."""
    fig.savefig(OUT / f"{nom}.pdf", dpi=300)
    fig.savefig(OUT / f"{nom}.png", dpi=200)
    plt.close(fig)
    if papier and LATEX.parent.exists():
        LATEX.mkdir(exist_ok=True)
        shutil.copy(OUT / f"{nom}.pdf", LATEX / f"{nom}.pdf")


e = charger()
e = e[e.retenu & e.chandra_ok].copy()
e["cl_log_cellules"] = np.log1p(e.cl_n_td)
e["pl_log_lignes"] = np.log1p(e.pl_n_lignes)
DOC = ["famille", "dataset", "annee", "doc"]
JEUX = [j for f in FAMILLES for j in sorted(e[e.famille == f].dataset.unique(), key=str.lower)]
log(f"{len(e)} pages, {e.groupby(DOC).ngroups} documents, {len(JEUX)} jeux de données, {len(FAMILLES)} familles")

# ordonnées communes aux deux profils : un jeu de données par ligne, groupés par famille
Y, y = {}, 0
for f in FAMILLES:
    for j in [j for j in JEUX if e[e.dataset == j].famille.iat[0] == f]:
        Y[j] = y
        y += 1
    y += 0.7
FAM = e.groupby("dataset").famille.first()


def axe_jeux(ax, etiquettes=True):
    ax.set_ylim(max(Y.values()) + 0.6, -0.6)
    ax.set_yticks(list(Y.values()), list(Y) if etiquettes else [""] * len(Y))
    ax.tick_params(axis="y", length=0, pad=7)
    if etiquettes:
        for t, j in zip(ax.get_yticklabels(), Y):
            t.set_color(ENCRE2)
        for f in FAMILLES:
            ys = [Y[j] for j in Y if FAM[j] == f]
            ax.plot([-0.012] * 2, [min(ys) - 0.35, max(ys) + 0.35], color=COUL[f], lw=2.2, transform=ax.get_yaxis_transform(), clip_on=False,
                    solid_capstyle="butt")
    ax.grid(axis="y", visible=False)
    ax.grid(axis="x", color="#e4e3df")
    ax.set_axisbelow(True)
    for s in ("top", "right", "left"):
        ax.spines[s].set_visible(False)


def legende_familles(fig, y=0.0):
    h = [plt.Line2D([], [], color=COUL[f], lw=2.2) for f in FAMILLES]
    fig.legend(h, [NOMS[f] for f in FAMILLES], loc="lower left", ncol=5, handlelength=1, columnspacing=1.2, bbox_to_anchor=(0.01, y), frameon=False,
               fontsize=6)


# ---------------------------------------------------------------- 1. profil de ponctuation : signes pour 100 caractères, par jeu de données
SIG = {"virgule": ",", "point": ".", "pv": ";", "dp": ":", "tiret": "– —", "parenth": "( )", "guillemets": "« »", "excl_int": "! ?"}
C_SIG = dict(zip(SIG, [SERIES[0], SERIES[1], SERIES[2], SERIES[3], SERIES[4], SERIES[5], SERIES[6], SERIES[7]]))
s = e.groupby(DOC)[[f"c_{k}" for k in PONCT] + ["c_sep_num", "c_n_car"]].sum()
s = s[s.c_n_car >= 200]
prof = (100 * s.drop(columns="c_n_car").div(s.c_n_car, axis=0)).groupby("dataset").mean()
prof.round(3).to_csv(TAB / "profil_ponctuation.csv")
fig, a1 = plt.subplots(figsize=(L, 4.3))
g = np.zeros(len(Y))
for k, lab in SIG.items():
    v = prof.loc[list(Y), f"c_{k}"].values
    a1.barh(list(Y.values()), v, left=g, color=C_SIG[k], edgecolor="white", lw=0.6, height=0.72, label=T(lab))
    g += v
a1.set_xlabel(T("signes de ponctuation pour 100 caractères (Chandra)"))
a1.legend(ncol=2, loc="lower right", handlelength=1, columnspacing=1, title=T("signe"), title_fontsize=6.5, frameon=False)
axe_jeux(a1)
fig.tight_layout(pad=0.4, rect=(0, 0.035, 1, 1))
legende_familles(fig)
sauve(fig, "fig_profil_ponctuation")
log("\n=== 1. Profil de ponctuation (signes pour 100 caractères, Chandra, moyenne des documents)")
log(prof.assign(total=prof[[f"c_{k}" for k in PONCT]].sum(axis=1)).round(2).to_string())

# ---------------------------------------------------------------- 2. profil de mise en page : surface de la page par type de bloc, par jeu de données
BLOCS = {"texte courant": ["Text"], "liste": ["List-Group"], "tableau": ["Table", "Table-Of-Contents"], "formulaire": ["Form"],
         "titres, en-têtes, pieds": ["Section-Header", "Page-Header", "Page-Footer"],
         "autres (notes, figures…)": ["Footnote", "Caption", "Figure", "Image", "Diagram", "Equation-Block", "Bibliography", "Complex-Block"]}
C_BLOC = dict(zip(BLOCS, [SERIES[0], SERIES[2], SERIES[1], SERIES[7], SERIES[3], GRIS]))
for b, cl in BLOCS.items():
    e[f"b_{b}"] = e[[f"cl_aire_{c}" for c in cl]].sum(axis=1)
d = e.groupby(DOC)[[f"b_{b}" for b in BLOCS] + ["cl_n_td", "pl_n_lignes", "pl_taquets", "pl_rangs", "cl_n_case"]].mean()
pm = d.groupby("dataset").mean()
pm.round(3).to_csv(TAB / "profil_miseenpage.csv")
fig, a1 = plt.subplots(figsize=(L, 4.3))
g = np.zeros(len(Y))
for b in BLOCS:
    v = 100 * pm.loc[list(Y), f"b_{b}"].values
    a1.barh(list(Y.values()), v, left=g, color=C_BLOC[b], edgecolor="white", lw=0.6, height=0.72, label=T(b))
    g += v
a1.set_xlim(0, 100)
a1.set_xlabel(T("part de la surface de la page (%), par type de bloc (Chandra)"))
a1.legend(ncol=6, loc="lower center", bbox_to_anchor=(0.5, 1.0), handlelength=1, columnspacing=1.2, handletextpad=0.5, frameon=False)
axe_jeux(a1)
fig.tight_layout(pad=0.4, rect=(0, 0.035, 1, 1))
legende_familles(fig)
sauve(fig, "fig_profil_miseenpage")
log("\n=== 2. Profil de mise en page (part de la surface de la page par type de bloc, moyenne des documents)")
log(pm.round(2).to_string())

# ---------------------------------------------------------------- 3. ponctuation x mise en page : un point par document, couleur = siècle, un panneau par famille
e["l_log_mots"] = np.log(e.l_mots_seg.clip(lower=0.5))
doc = e.groupby(DOC, as_index=False)[["l_seg_ponct_part", "c_seg_ponct_part", "c_dens", "cl_tab_aire", "pl_taquets", "pl_taquets_n", "pl_rangs",
                                      "pl_n_lignes", "cl_n_td", "l_log_mots", "l_virgule_100", "c_virgule_100", "c_point_abrev_100", "c_n_car",
                                      "c_maj_part", "c_chiffres_part"]].median()
doc["siecle"] = (doc.annee // 100 * 100).astype(int)
doc.loc[doc.dataset == "PHIL_TRANS", "siecle"] = 1800   # abrégé de 1809 : daté de son édition, pas de l'année de l'article
doc.round(4).to_csv(TAB / "documents.csv", index=False)


def nuage(x, xlab, nom, xlim, y="l_seg_ponct_part", ylab="part des lignes ponctuées"):
    fams = [f for f in FAMILLES if (doc.famille == f).sum() >= 50]   # un nuage de moins de 50 documents ne montre rien
    fig, axs = plt.subplots(2, 2, figsize=(L, 4.7), sharex=True, sharey=True)
    for ax, f in zip(axs.flat, fams):
        ax.scatter(doc[x], doc[y], s=1.5, color=GRIS, alpha=0.35, linewidths=0, rasterized=True, zorder=1)
        h = doc[doc.famille == f]
        for sc in SIECLES:
            g = h[h.siecle == sc]
            ax.scatter(g[x], g[y], s=5, color=C_SIECLE[sc], alpha=0.8, linewidths=0.15, edgecolors="white", rasterized=True, zorder=2 + sc / 1e4)
        ax.set_title(NOMS[f])
        ax.text(0.97, 0.95, f"{len(h)} documents", transform=ax.transAxes, fontsize=5.8, color=ENCRE2, ha="right", va="top",
                bbox=dict(facecolor="white", edgecolor="none", pad=1, alpha=0.8))
        ax.set_xlim(*xlim)
        ax.set_ylim(-0.03, 1.03)
        ax.grid(color="#e4e3df")
        ax.set_axisbelow(True)
        ax.tick_params(labelbottom=True)
    h = [plt.Line2D([], [], marker="o", ls="", ms=4, color=C_SIECLE[sc]) for sc in SIECLES] + [plt.Line2D([], [], marker="o", ls="", ms=3, color=GRIS)]
    fig.legend(h, [T(f"{LAB_S[sc]} siècle") for sc in SIECLES] + [T("autres familles")], loc="lower center", ncol=6, frameon=False, handletextpad=0.1,
               columnspacing=1.2, title=T("un point = un document"), title_fontsize=6.5)
    for ax in axs[:, 0]:
        ax.set_ylabel(T(ylab))
    for ax in axs[1]:
        ax.set_xlabel(T(xlab))
    fig.tight_layout(pad=0.4, rect=(0, 0.075, 1, 1))
    sauve(fig, nom)


nuage("cl_tab_aire", "part de la page en tableau ou formulaire (Chandra)", "fig_ponctuation_tableau", (-0.03, 1.0))
nuage("pl_taquets", "taquets d'alignement par page (PERO)", "fig_ponctuation_taquets", (-0.5, 22))
log("\n=== 3. Ponctuation x mise en page (documents) : rho de Spearman, tous documents puis par famille")
for x in ("cl_tab_aire", "pl_taquets", "pl_rangs"):
    log(f"   {x:12s} tous {spearmanr(doc[x], doc.l_seg_ponct_part, nan_policy='omit').statistic:+.2f} ; " +
        " ; ".join(f"{NOMS[f]} {spearmanr(h[x], h.l_seg_ponct_part, nan_policy='omit').statistic:+.2f}" for f in FAMILLES for h in [doc[doc.famille == f]]))


def intra(d, a, b, controle=None):
    """rho de Spearman après centrage des rangs par jeu de données ; controle : résidus des rangs sur une 3e variable."""
    d = d[["dataset", a, b] + ([controle] if controle else [])].dropna()
    r = d.groupby("dataset")[[a, b] + ([controle] if controle else [])].rank()
    r = r - r.groupby(d.dataset).transform("mean")
    if controle:
        for c in (a, b):
            r[c] = r[c] - (r[c] * r[controle]).sum() / (r[controle] ** 2).sum() * r[controle]
    return np.corrcoef(r[a], r[b])[0, 1]


log("   à l'intérieur des jeux de données (rangs centrés), puis à longueur de ligne contrôlée :")
for x in ("cl_tab_aire", "pl_taquets", "pl_rangs"):
    log(f"   {x:12s} intra {intra(doc, x, 'l_seg_ponct_part'):+.2f} ; longueur contrôlée {intra(doc, x, 'l_seg_ponct_part', 'l_log_mots'):+.2f}")
fs = doc.groupby(["famille", "siecle"]).agg(documents=("doc", "size"), jeux=("dataset", "nunique"), lignes_ponctuees=("l_seg_ponct_part", "median"),
                                             signes_100=("c_dens", "median"), tableau=("cl_tab_aire", "median"), taquets=("pl_taquets", "median"),
                                             lignes=("pl_n_lignes", "median"), cellules=("cl_n_td", "median"))
fs.round(2).to_csv(TAB / "familles_siecles.csv")
log(fs.round(2).to_string())
fj = doc.groupby(["famille", "dataset"]).agg(documents=("doc", "size"), lignes_ponctuees=("l_seg_ponct_part", "median"), signes_100=("c_dens", "median"),
                                              tableau=("cl_tab_aire", "median"), taquets=("pl_taquets", "median"), lignes=("pl_n_lignes", "median"),
                                              cellules=("cl_n_td", "median"))
fj.round(2).to_csv(TAB / "jeux.csv")
log(fj.round(2).to_string())
ny = e[e.dataset == "nyc_directories"].groupby(["jeu", "annee"]).agg(pages=("uuid", "size"), lignes_ponctuees=("l_seg_ponct_part", "median"),
                                                                     virgules_100=("c_virgule_100", "median"), abrev_100=("c_point_abrev_100", "median"),
                                                                     car_page=("c_n_car", "median"), lignes=("pl_n_lignes", "median"),
                                                                     majuscules=("c_maj_part", "median"), chiffres=("c_chiffres_part", "median"))
ny.round(2).to_csv(TAB / "nyc_par_annee.csv")
log("Annuaires de New York, par volume :")
log(ny.round(2).to_string())

# ---------------------------------------------------------------- 4. variance : jeux de données / documents / pages, ponctuation et mise en page
V_P = {"c_seg_ponct_part": "segments ponctués", "c_dens": "signes / 100 car.", "c_virgule_100": "virgules / 100 car.", "c_point_100": "points / 100 car.",
       "c_sq_modal_part": "schéma dominant"}
V_M = {"cl_tab_aire": "surface en tableau", "cl_log_cellules": "cellules par page", "pl_log_lignes": "lignes par page", "pl_taquets_n": "taquets d'alignement",
       "pl_rangs": "lignes en rangée"}
pg = e[DOC + [*V_P, *V_M]].copy()
for v in ("c_dens", "c_virgule_100", "c_point_100"):
    pg[v] = np.sqrt(pg[v])


def decomp(df, v):
    df = df.dropna(subset=[v])
    x = df[v]
    tot = ((x - x.mean()) ** 2).sum()
    mj = df.groupby("dataset")[v].transform("mean")
    md = df.groupby(["dataset", "annee", "doc"])[v].transform("mean")
    return [((mj - x.mean()) ** 2).sum() / tot, ((md - mj) ** 2).sum() / tot, ((x - md) ** 2).sum() / tot] if tot else [np.nan] * 3


NIVX = ["entre jeux de données d'une famille", "entre documents d'un jeu de données", "entre pages d'un document"]
C_NIV = (SERIES[1], SERIES[2], SERIES[0])
lignes = []
# Actes notariés : 14 documents, trop peu pour une variance entre documents. Articles : JSFS seul, l'abrégé de 1809 ayant uniformisé
# la typographie de deux siècles de Philosophical Transactions.
FAM_V = [f for f in FAMILLES if f != "PV_actes"]
fig, axs = plt.subplots(2, 2, figsize=(L, 4.9), sharex=True)
for ax, f in zip(axs.flat, FAM_V):
    h = pg[(pg.famille == f) & (pg.dataset != "PHIL_TRANS")]
    dp, dm = np.array([decomp(h, v) for v in V_P]), np.array([decomp(h, v) for v in V_M])
    blocs = [("PONCTUATION", np.nanmean(dp, axis=0))] + list(zip(V_P.values(), dp)) + [("MISE EN PAGE", np.nanmean(dm, axis=0))] + list(zip(V_M.values(), dm))
    ys = [0] + [1.15 + i for i in range(len(V_P))] + [len(V_P) + 1.9] + [len(V_P) + 3.05 + i for i in range(len(V_M))]
    for (lab, d3), yy in zip(blocs, ys):
        gras = lab.isupper()
        g = 0
        for v, coul, niv in zip(d3, C_NIV, NIVX):
            if np.isnan(v) or v < 1e-9:
                continue
            ax.barh(yy, v, left=g, color=coul, edgecolor="white", lw=0.6, height=0.95 if gras else 0.72, alpha=1 if gras else 0.6)
            if v >= 0.14:
                ax.text(g + v / 2, yy, f"{100 * v:.0f}", ha="center", va="center", fontsize=5.5, color="white" if gras else "#222", fontweight="bold" if gras else "normal")
            g += v
        lignes.append({"famille": f, "indicateur": lab, **dict(zip(NIVX, np.round(d3, 3)))})
    ax.set_yticks(ys, [T(b[0]) for b in blocs])
    for t in ax.get_yticklabels():
        t.set_fontweight("bold" if t.get_text().isupper() else "normal")
        t.set_fontsize(5.5 if t.get_text().isupper() else 6)
    ax.set_xlim(0, 1)
    ax.set_xticks([0, 0.5, 1], ["0", "50", T("100 %")])
    nj = h.dataset.nunique()
    ax.set_title(NOMS[f], pad=9, x=0.35)
    ax.text(0.35, 1.01, (f"{nj} {T('jeux de données')}" if nj > 1 else f"{h.dataset.iat[0]} {T('seul')}") + f" · {h.groupby(['dataset', 'annee', 'doc']).ngroups} documents"
            f" · {len(h)} pages", transform=ax.transAxes, fontsize=5.3, color=ENCRE2, ha="center", va="bottom")
    ax.invert_yaxis()
    ax.tick_params(length=0, labelbottom=True)
    ax.grid(visible=False)
    for sp in ("left", "bottom", "top", "right"):
        ax.spines[sp].set_visible(False)
fig.legend([plt.Rectangle((0, 0), 1, 1, color=c) for c in C_NIV], [T(n) for n in NIVX], loc="lower center", frameon=False, ncol=3, handlelength=1,
           columnspacing=1.5, title=T("part de la variance des pages d'une famille située…"), title_fontsize=6.5)
fig.tight_layout(pad=0.4, rect=(0, 0.075, 1, 1))
sauve(fig, "fig_variance")
dv = pd.DataFrame(lignes)
dv.to_csv(TAB / "variance.csv", index=False)
log("\n=== 4. Décomposition de la variance des pages, par famille")
log(dv.to_string(index=False))

# ---------------------------------------------------------------- 5. homogénéité : un point par jeu de données
z = pg.copy()
for v in [*V_P, *V_M]:
    z[v] = (z[v] - z[v].mean()) / z[v].std()
rows = []
for j, h in z.groupby("dataset"):
    nd = h.groupby(["annee", "doc"]).ngroups
    if nd < 5:
        continue
    r = {"dataset": j, "famille": FAM[j], "documents": nd, "pages": len(h)}
    for nom, V in (("ponctuation", list(V_P)), ("mise_en_page", list(V_M))):
        hh = h.dropna(subset=V)
        md = hh.groupby(["annee", "doc"])[V].transform("mean")
        intra, inter = ((hh[V] - md) ** 2).sum().sum(), ((md - hh[V].mean()) ** 2).sum().sum()
        r[nom] = intra / (intra + inter)
    rows.append(r)
ho = pd.DataFrame(rows)
ho.round(3).to_csv(TAB / "homogeneite.csv", index=False)
rho = spearmanr(ho.ponctuation, ho.mise_en_page).statistic
log(f"\n=== 5. Part de la variance d'un jeu de données située entre les pages d'un même document : rho = {rho:.2f} ({len(ho)} jeux de données)")
log(ho.round(2).to_string(index=False))
rows = []
for j, h in z.groupby("dataset"):
    if h.groupby(["annee", "doc"]).ngroups < 5:
        continue
    r = {"dataset": j, "famille": FAM[j]}
    for nom, V in (("ponctuation", list(V_P)), ("mise_en_page", list(V_M))):
        hh = h.dropna(subset=V)
        md = hh.groupby(["annee", "doc"])[V].transform("mean")
        r[f"{nom}_pages"] = np.sqrt(((hh[V] - md) ** 2).sum().sum() / len(hh) / len(V))
        r[f"{nom}_documents"] = np.sqrt(((md - hh[V].mean()) ** 2).sum().sum() / len(hh) / len(V))
    rows.append(r)
di = pd.DataFrame(rows)
di.round(4).to_csv(TAB / "dispersion.csv", index=False)
log("\n=== 5 bis. Dispersion d'un jeu de données (écart-type, indicateurs standardisés ; 1 = écart-type du corpus retenu) : entre documents, entre pages")
log(di.round(3).to_string(index=False))
# noms courts : les étiquettes complètes se chevauchent dans le nuage
COURT = {"massachusetts_valuation_lists": "massachusetts", "wayland_valuation_lists": "wayland", "formulaires_1913_1919": "formulaires_1913", "huber_tax": "huber",
         "newark_eagles_tax": "newark", "nist_sd2_1040": "nist_1040", "formulaires_notariat": "notariat", "lectaurep_bronod": "bronod",
         "lectaurep_repertoires": "repertoires", "almanach_royal": "almanach", "annuaires_cinema": "cinema", "congressional_directory": "congressional",
         "leicester_directories": "leicester", "nyc_directories": "nyc", "soduco_paris": "soduco"}
fig, axs = plt.subplots(1, 2, figsize=(L, 3.7), sharex=True, sharey=True)
for ax, niv, titre in zip(axs, ("documents", "pages"), ("Entre les documents", "Entre les pages d'un même document")):
    x, y = di[f"mise_en_page_{niv}"], di[f"ponctuation_{niv}"]
    ax.plot([0, 1.1], [0, 1.1], color=ENCRE2, lw=0.6, ls=":")
    ax.scatter(x, y, s=20, c=di.famille.map(COUL), edgecolors="white", linewidths=0.7, zorder=3)
    ax.set_xlim(0, 1.1)
    ax.set_ylim(0, 1.1)
    textes = [ax.text(getattr(r, f"mise_en_page_{niv}"), getattr(r, f"ponctuation_{niv}"),
                      COURT.get(r.dataset, r.dataset), fontsize=4.8, color=ENCRE2) for r in di.itertuples()]
    adjust_text(textes, x=x.values, y=y.values, ax=ax, expand=(1.25, 1.6), force_text=(0.3, 0.5), force_static=(0.5, 0.8), min_arrow_len=4,
                arrowprops=dict(arrowstyle="-", color=ENCRE2, lw=0.3, shrinkA=1, shrinkB=2.5))
    ax.set_title(T(titre))
    ax.text(0.97, 0.04, f"ρ = {spearmanr(x, y).statistic:.2f}".replace(".", "." if EN else ","), transform=ax.transAxes, ha="right", fontsize=6.5, color=ENCRE2)
    ax.set_xlabel(T("dispersion de la mise en page"))
    ax.grid(color="#e4e3df")
    ax.set_axisbelow(True)
    for sp in ("top", "right"):
        ax.spines[sp].set_visible(False)
    log(f"   rho {niv} : {spearmanr(x, y).statistic:.2f}")
axs[0].set_ylabel(T("dispersion de la ponctuation\n(écart-type ; 1 = tout le corpus retenu)"))
fig.legend([plt.Line2D([], [], marker="o", ls="", ms=4, color=COUL[f]) for f in FAMILLES], [NOMS[f] for f in FAMILLES], loc="lower center", ncol=5,
           frameon=False, handletextpad=0.1, columnspacing=1.2, title=T("un point = un jeu de données"), title_fontsize=6.5)
fig.tight_layout(pad=0.4, rect=(0, 0.11, 1, 1))
sauve(fig, "fig_dispersion")
DEC = {"irs_1040": (3.5, -6, "left"), "leicester_directories": (3.5, -6, "left"), "nyc_directories": (3.5, -6, "left"), "ENPI": (3.5, -6, "left"),
       "impots_2042": (3.5, -8, "left"), "JSFS": (-4, 3, "right"), "PHIL_TRANS": (-4, -6.5, "right"), "congressional_directory": (-4, 3, "right"),
       "newark_eagles_tax": (4, 3.5, "left"), "almanach_royal": (4, 0, "left"), "huber_tax": (-4, 2, "right"), "indian_itr": (-4, 3, "right"), "nist_sd2_1040": (4, -6, "left"),
       "lectaurep_repertoires": (-4, 3, "right")}
fig, ax = plt.subplots(figsize=(L * 0.72, L * 0.66))
ax.plot([0, 1], [0, 1], color=ENCRE2, lw=0.6, ls=":")
ax.scatter(ho.mise_en_page, ho.ponctuation, s=22, c=ho.famille.map(COUL), edgecolors="white", linewidths=0.7, zorder=3)
for r in ho.itertuples():
    dx, dy, ha = DEC.get(r.dataset, (3.5, 2.5, "left"))
    ax.annotate(r.dataset, (r.mise_en_page, r.ponctuation), xytext=(dx, dy), textcoords="offset points", fontsize=5.3, color=ENCRE2, ha=ha)
for f in FAMILLES:
    ax.scatter([], [], s=18, color=COUL[f], label=NOMS[f])
ax.legend(loc="upper left", frameon=False, title=T("un point = un jeu de données"), title_fontsize=6.5)
ax.set_xlim(0, 1)
ax.set_ylim(0, 1)
ax.set_xlabel(T("mise en page : part de la variance du jeu de données\nsituée entre les pages d'un même document"))
ax.set_ylabel(T("ponctuation : part de la variance du jeu de données\nsituée entre les pages d'un même document"))
ax.grid(color="#e4e3df")
ax.set_axisbelow(True)
for sp in ("top", "right"):
    ax.spines[sp].set_visible(False)
fig.tight_layout(pad=0.4)
sauve(fig, "fig_homogeneite", papier=False)   # redondante avec fig_dispersion

# ---------------------------------------------------------------- 6. dans le temps : un panneau par jeu de données, une courbe ponctuation, une courbe mise en page
e["serie"] = np.where(e.dataset == "nyc_directories", e.jeu.str.replace("nyc ", "nyc_directories "), e.dataset)
dt = e.groupby(["famille", "serie", "annee", "doc"], as_index=False)[["l_seg_ponct_part", "cl_tab_aire", "pl_rangs", "c_dens", "c_virgule_100", "pl_n_lignes"]].median()
SANS_TEMPS = {"PHIL_TRANS"}   # volumes de l'abrégé de 1809 : typographie de 1809, pas de l'année de l'article
series = [s for f in FAMILLES for s in sorted(dt[dt.famille == f].serie.unique(), key=str.lower)
          if dt[dt.serie == s].annee.nunique() >= 8 and s not in SANS_TEMPS]
log("\n=== 6. Jeux de données suivis dans le temps (au moins 8 années) :", series)
C_P, C_M = "#c8405a", "#2a78d6"
rows = []


def temps(ym, lab_m, nom):
    nc = 4
    nl = -(-len(series) // nc)
    fig, axs = plt.subplots(nl, nc, figsize=(L, 1.33 * nl + 0.3), sharey=True)
    for ax, s in zip(axs.flat, series):
        h = dt[dt.serie == s]
        for col, coul in (("l_seg_ponct_part", C_P), (ym, C_M)):
            ax.scatter(h.annee, h[col], s=1.5, color=coul, alpha=0.25, linewidths=0, rasterized=True)
            m = h.groupby("annee")[col].median()
            if len(m) >= 12:
                m = m.rolling(3, center=True, min_periods=1).median()
            ax.plot(m.index, m.values, color=coul, lw=1.2)
            if nom == "fig_temps":
                rows.append({"serie": s, "mesure": col, "debut": int(h.annee.min()), "fin": int(h.annee.max()), "documents": len(h),
                             "rho_annee": spearmanr(h.annee, h[col], nan_policy="omit").statistic if h[col].std() > 0 else np.nan,
                             "mediane_premier_quart": h[h.annee <= h.annee.quantile(0.25)][col].median(),
                             "mediane_dernier_quart": h[h.annee >= h.annee.quantile(0.75)][col].median()})
        fam = h.famille.iat[0]
        ax.set_title(s.replace("_lists", "").replace("nyc_directories", "nyc"), fontsize=6, color="#222", fontweight="bold", loc="left", pad=9)
        ax.text(0, 1.03, NOMS[fam], transform=ax.transAxes, fontsize=5.3, color=ENCRE2, style="italic", va="bottom")
        ax.set_ylim(-0.04, 1.04)
        ax.set_yticks([0, 0.5, 1], ["0", "50", T("100 %")])
        ax.tick_params(labelsize=5.5, length=2)
        ax.grid(color="#e4e3df")
        ax.set_axisbelow(True)
        for sp in ("top", "right"):
            ax.spines[sp].set_visible(False)
    for ax in list(axs.flat)[len(series):]:
        ax.axis("off")
    h = [plt.Line2D([], [], color=C_P, lw=1.5), plt.Line2D([], [], color=C_M, lw=1.5)]
    axs.flat[-1].legend(h, [T("ponctuation : part\ndes lignes ponctuées"), T("mise en page : ") + T(lab_m)], loc="center", frameon=False, handlelength=1.2,
                        fontsize=6.5, labelspacing=0.9)
    fig.tight_layout(pad=0.4, h_pad=0.9)
    sauve(fig, nom, papier=nom == "fig_temps")


temps("cl_tab_aire", "part de la page\nen tableau ou formulaire", "fig_temps")
temps("pl_rangs", "part des lignes\nen rangée (colonnes, tableaux)", "fig_temps_rangees")
tt = pd.DataFrame(rows)
tt.round(3).to_csv(TAB / "temps.csv", index=False)
log(tt.round(2).to_string(index=False))
(TAB / "resume.txt").write_text("\n".join(res) + "\n")
print(sorted(p.name for p in OUT.glob("*.pdf")))
