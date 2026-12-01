"""Exploration 4.2.2 / 5.2 (mise en page) -> ../viz/mise_en_page/*.png ; resultats/mise_en_page/*.csv, resume.txt

uv run --with pandas --with scipy --with matplotlib python explo_miseenpage.py
"""
import warnings

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.colors import ListedColormap
from scipy.stats import spearmanr

from explo import FAMILLES, NOMS, RAC, SUEDOIS, SUPPORT, XP, charger
from style import ENCRE2, FOND, GRILLE, SERIES

warnings.filterwarnings("ignore")
OUT = RAC / "viz" / "mise_en_page"
TAB = RAC / "xp" / "resultats" / "mise_en_page"
OUT.mkdir(parents=True, exist_ok=True)
TAB.mkdir(parents=True, exist_ok=True)
COUL = dict(zip(FAMILLES, [SERIES[3], SERIES[2], SERIES[1], SERIES[4], SERIES[0], SERIES[6]]))
GRIS = "#c9c8c2"
SIECLES = [1600, 1700, 1800, 1900, 2000]
C_SIECLE = dict(zip(SIECLES, ["#f2c14e", "#e8833a", "#c8405a", "#7b2d8e", "#1f1a5e"]))   # clair -> sombre, du plus ancien au plus récent
res = []


def log(*a):
    print(*a)
    res.append(" ".join(map(str, a)))


e = charger().copy()
FAM = e.groupby("jeu").famille.first()
JEUX = [j for f in FAMILLES for j in sorted(e[e.famille == f].jeu.unique(), key=str.lower)]
SUP = {j: SUPPORT.get(j, "I") for j in JEUX}
MANU = {j for j in JEUX if SUP[j] in ("M", "R", "P", "R>P", "M>P>T")}
nl = pd.read_csv(XP / "n_lignes.csv")
e = e.merge(nl, on="uuid", how="left")
aires = [c for c in e.columns if c.startswith("cl_aire_")]
p = e[aires].div(e[aires].sum(axis=1).where(e[aires].sum(axis=1) > 0), axis=0)
e["cl_entropie"] = -(p * np.log2(p.where(p > 0))).sum(axis=1)
e["cl_log_cellules"] = np.log1p(e.cl_n_td)
e["cl_cases"] = np.log1p(e.cl_n_case)
e["pl_log_lignes"] = np.log1p(e.pl_n_lignes)
e["d_entrees"] = np.log1p(e.d_nb_Entry)
e["l_seg_ponct"] = np.where(e.jeu.isin(SUEDOIS), e.h_seg_ponct_part, np.where(e.jeu.isin(MANU), e.k_seg_ponct_part, e.p_seg_ponct_part))
e["siecle"] = (e.annee // 100 * 100)
ok = e[e.chandra == "ok"]

# ================================================================ 1. garde-fou : accord entre modèles sur la mise en page
log("=== 1. Accord entre modèles sur la mise en page (médiane des pages)")
az = pd.read_csv(XP / "accord_zones.csv").merge(e[["uuid", "jeu", "dataset", "chandra"]], on="uuid")
az = az[(az.chandra == "ok") | ((az.a != "chandra") & (az.b != "chandra"))]
az["paire"] = az.a + ">" + az.b
vt = az[az.a == "gt"].groupby(["dataset", "paire"])[["iou", "couv_a", "couv_b"]].median().round(2)
vt.to_csv(TAB / "1_verite_terrain_lignes.csv")
log("Vérité terrain LECTAUREP (lignes de référence) : iou, part des lignes de référence couvertes (couv_a), part du masque du modèle sur des lignes (couv_b)")
log(vt.to_string())
rows = []
for j in JEUX:
    h, g = az[az.jeu == j], ok[ok.jeu == j]
    med = lambda paire, col: h[h.paire == paire][col].median()
    n = e[(e.jeu == j)].dropna(subset=["n_pero", "n_kraken"])
    rows.append({"jeu": j, "support": SUP[j], "lignes_PERO_dans_blocs_Chandra": med("pero>chandra", "couv_a"),
                 "lignes_PERO_dans_regions_DFINE": med("pero>dfine", "couv_a"), "iou_lignes_PERO_Kraken": med("pero>kraken", "iou"),
                 "rho_nb_lignes_PERO_Kraken": spearmanr(n.n_pero, n.n_kraken).statistic if len(n) >= 30 else np.nan,
                 "rho_tableau_Chandra_rangees_PERO": spearmanr(g.cl_tab_aire, g.pl_rangs, nan_policy="omit").statistic if g.cl_tab_aire.std() > 0.02 else np.nan})
ct = pd.DataFrame(rows)
ct.round(2).to_csv(TAB / "1_controle_par_jeu.csv", index=False)
log(ct.round(2).to_string(index=False))
DFINE_OK = ct[ct.lignes_PERO_dans_regions_DFINE >= 0.7].jeu.tolist()
log("D-FINE couvre au moins 70 % des lignes PERO dans", len(DFINE_OK), "jeux :", DFINE_OK)

# ================================================================ 2. profils : médiane des documents par famille et par jeu
IND = {"cl_tab_aire": "surface en tableau ou formulaire", "cl_log_cellules": "cellules par page (log)", "cl_vides": "part de cellules vides",
       "cl_cases": "cases à cocher (log)", "cl_entropie": "diversité des types de blocs (bits)", "pl_log_lignes": "lignes par page (log)",
       "pl_taquets_n": "taquets d'alignement", "pl_rangs": "lignes en rangée", "pl_cv_larg": "irrégularité des largeurs de ligne",
       "pl_couverture": "surface couverte par les lignes"}
doc = ok.groupby(["famille", "jeu", "annee", "doc"], as_index=False)[[*IND, "l_seg_ponct", "m_mots_seg", "cl_n_td", "cl_n_case", "pl_n_lignes"]].median()
doc["siecle"] = (doc.annee // 100 * 100).astype(int)
doc.round(4).to_csv(TAB / "documents.csv", index=False)
log("\n=== 2. Médiane des documents par famille")
fa = doc.groupby("famille")[[*IND, "cl_n_td", "pl_n_lignes"]].median().reindex(FAMILLES)
fa.round(2).to_csv(TAB / "2_familles.csv")
log(fa.round(2).T.to_string())
pj = doc.groupby(["famille", "jeu"])[[*IND, "cl_n_td", "pl_n_lignes"]].median()
pj.round(2).to_csv(TAB / "2_jeux.csv")
fs = doc.groupby(["famille", "siecle"])[["cl_tab_aire", "cl_n_td", "cl_vides", "pl_n_lignes", "pl_taquets_n", "pl_cv_larg"]].median()
fs.insert(0, "docs", doc.groupby(["famille", "siecle"]).size())
fs.round(2).to_csv(TAB / "2_familles_siecles.csv")
log("Par famille et siècle :")
log(fs.round(2).to_string())

# ================================================================ 3. variance : jeux / documents / pages, par famille
log("\n=== 3. D'où vient la variance de la mise en page ? (pages)")
VAR = ["cl_tab_aire", "cl_log_cellules", "cl_entropie", "pl_log_lignes", "pl_taquets_n", "pl_rangs", "pl_cv_larg", "pl_couverture"]
pg = ok[["famille", "jeu", "annee", "doc", *VAR]].dropna().copy()


def decomp(df, v):
    x = df[v]
    tot = ((x - x.mean()) ** 2).sum()
    mj = df.groupby("jeu")[v].transform("mean")
    md = df.groupby(["jeu", "annee", "doc"])[v].transform("mean")
    return [((mj - x.mean()) ** 2).sum() / tot, ((md - mj) ** 2).sum() / tot, ((x - md) ** 2).sum() / tot] if tot else [np.nan] * 3


NIVX = ["entre jeux de données", "entre documents d'un jeu", "entre pages d'un document"]
fig, axs = plt.subplots(2, 3, figsize=(13, 6.6), sharey=True)
dec_all = []
for ax, f in zip(axs.flat, FAMILLES):
    h = pg[pg.famille == f]
    dec = pd.DataFrame({v: decomp(h, v) for v in VAR}, index=NIVX).T
    dec["famille"] = f
    dec_all.append(dec)
    g = np.zeros(len(VAR))
    for col, coul in zip(NIVX, (SERIES[1], SERIES[2], SERIES[0])):
        ax.barh(range(len(VAR)), dec[col], left=g, color=coul, edgecolor=FOND, lw=1.5, height=0.72, label=col)
        for y, (g0, v) in enumerate(zip(g, dec[col])):
            if v > 0.1:
                ax.text(g0 + v / 2, y, f"{v:.0%}", ha="center", va="center", fontsize=7, color="white")
        g += dec[col].fillna(0).values
    ax.set_yticks(range(len(VAR)), [IND[v] for v in VAR], fontsize=8)
    ax.set_xlim(0, 1)
    ax.set_title(f"{NOMS[f]} ({h.jeu.nunique()} jeux)", fontsize=9.5)
    ax.grid(visible=False)
    ax.invert_yaxis()
axs[1, 1].legend(loc="upper center", bbox_to_anchor=(0.5, -0.1), ncol=3, fontsize=8.5)
fig.suptitle("D'où vient la variance de la mise en page ?", fontsize=11, fontweight="bold")
fig.tight_layout()
fig.savefig(OUT / "3_variance_par_famille.png", dpi=160)
plt.close(fig)
dec_all = pd.concat(dec_all).round(3)
dec_all.to_csv(TAB / "3_variance_par_famille.csv")
log(dec_all.to_string())

z = pg.copy()
for v in VAR:
    z[v] = (z[v] - z[v].mean()) / z[v].std()
rows = []
for j, h in z.groupby("jeu"):
    if h.groupby(["annee", "doc"]).ngroups < 5:
        continue
    md = h.groupby(["annee", "doc"])[VAR].transform("mean")
    intra, inter = ((h[VAR] - md) ** 2).sum().sum(), ((md - h[VAR].mean()) ** 2).sum().sum()
    rows.append({"jeu": j, "famille": FAM[j], "n_docs": h.groupby(["annee", "doc"]).ngroups, "n_pages": len(h),
                 "dispersion": (intra + inter) / len(h) / len(VAR), "part_intra_doc": intra / (intra + inter)})
dv = pd.DataFrame(rows)
dv.round(3).to_csv(TAB / "3_diversite_interne.csv", index=False)
log("Diversité interne (dispersion du jeu ; part entre pages d'un même document) :")
log(dv.round(2).to_string(index=False))
dp = pd.read_csv(RAC / "xp/resultats/ponctuation/4_diversite_interne.csv").merge(dv, on="jeu", suffixes=("_ponct", "_page"))
log("   rho entre jeux, dispersion ponctuation vs dispersion mise en page :", round(spearmanr(dp.dispersion_ponct, dp.dispersion_page).statistic, 2),
    "; part intra-document :", round(spearmanr(dp.part_intra_doc_ponct, dp.part_intra_doc_page).statistic, 2), f"({len(dp)} jeux)")
fig, ax = plt.subplots(figsize=(7, 6))
for r in dp.itertuples():
    ax.scatter(r.part_intra_doc_page, r.part_intra_doc_ponct, s=60, color=COUL[r.famille_page], edgecolors=FOND, linewidths=1.5, zorder=3)
    ax.annotate(r.jeu, (r.part_intra_doc_page, r.part_intra_doc_ponct), xytext=(5, 2), textcoords="offset points", fontsize=6.5, color=ENCRE2)
ax.plot([0, 1], [0, 1], color=ENCRE2, lw=1, ls=":")
for f in FAMILLES:
    ax.scatter([], [], s=40, color=COUL[f], label=NOMS[f])
ax.legend(fontsize=7.5, loc="lower right")
ax.set_xlabel("mise en page : part de la variance du jeu de données située entre les pages d'un même document", fontsize=8)
ax.set_ylabel("ponctuation : part de la variance du jeu de données située entre les pages d'un même document", fontsize=8)
ax.set_title("Un point = un jeu de données : où se loge sa variance, pour la ponctuation et pour la mise en page", fontsize=9.5)
ax.set_xlim(0, 1)
ax.set_ylim(0, 1)
fig.tight_layout()
fig.savefig(OUT / "3_homogeneite_jeux_de_donnees.png", dpi=160)
plt.close(fig)

# ================================================================ 4. tendances dans le temps
log("\n=== 4. Tendances de la mise en page avec l'année (rho de Spearman, documents)")
longs = [j for j in JEUX if doc[doc.jeu == j].annee.nunique() >= 6 and len(doc[doc.jeu == j]) >= 20]
rows = []
for j in longs:
    h = doc[doc.jeu == j]
    for c in IND:
        v = h[c]
        rows.append({"jeu": j, "indicateur": c, "rho": spearmanr(h.annee, v, nan_policy="omit").statistic if v.notna().sum() >= 15 and v.std() > 0 else np.nan,
                     "n_docs": len(h), "debut": int(h.annee.min()), "fin": int(h.annee.max())})
tr = pd.DataFrame(rows)
tr.round(2).to_csv(TAB / "4_tendances.csv", index=False)
piv = tr.pivot(index="jeu", columns="indicateur", values="rho").reindex(index=longs, columns=list(IND))
log(piv.round(2).to_string())
fig, ax = plt.subplots(figsize=(10, 8))
im = ax.imshow(piv.values.astype(float), cmap="RdBu_r", vmin=-0.8, vmax=0.8, aspect="auto")
for i in range(piv.shape[0]):
    for k in range(piv.shape[1]):
        v = piv.values[i, k]
        if not np.isnan(v):
            ax.text(k, i, f"{v:+.2f}", ha="center", va="center", fontsize=7, color="white" if abs(v) > 0.5 else ENCRE2)
ax.set_xticks(range(len(IND)), list(IND.values()), fontsize=7.5, rotation=30, ha="right")
ax.set_yticks(range(len(longs)), [f"{j} ({SUP.get(j, 'I')})" for j in longs], fontsize=8)
ax.grid(False)
fig.colorbar(im, ax=ax, shrink=0.6, label="ρ de Spearman avec l'année")
ax.set_title("Tendances de la mise en page dans le temps, par jeu de données", fontsize=10)
fig.tight_layout()
fig.savefig(OUT / "4_tendances_heatmap.png", dpi=160)
plt.close(fig)


def grille(col, titre, fichier):
    n, nc = len(longs), 6
    fig, axs = plt.subplots(-(-n // nc), nc, figsize=(15, 2.3 * -(-n // nc)))
    for ax, j in zip(axs.flat, longs):
        h = doc[doc.jeu == j].sort_values("annee")
        ax.scatter(h.annee, h[col], s=6, color=COUL[FAM[j]], alpha=0.4, linewidths=0)
        m = h.groupby("annee")[col].median()
        m = m.rolling(5, center=True, min_periods=2).median() if len(m) >= 8 else m
        ax.plot(m.index, m.values, color=COUL[FAM[j]], lw=1.8)
        ax.set_title(f"{j} ({SUP.get(j, 'I')})", fontsize=7.5)
        ax.tick_params(labelsize=6.5)
    for ax in list(axs.flat)[n:]:
        ax.set_visible(False)
    fig.suptitle(titre, fontsize=10.5, fontweight="bold")
    fig.tight_layout()
    fig.savefig(OUT / fichier, dpi=150)
    plt.close(fig)


grille("pl_n_lignes", "Lignes par page (PERO), par document", "4_traj_lignes.png")
grille("cl_tab_aire", "Surface de la page en tableau ou formulaire (Chandra), par document", "4_traj_tableau.png")
grille("pl_taquets_n", "Taquets d'alignement (PERO), par document", "4_traj_taquets.png")
grille("cl_n_td", "Cellules par page (Chandra), par document", "4_traj_cellules.png")

# ================================================================ 5. formulaires : ce que le support demande de remplir
log("\n=== 5. Déclarations fiscales : cellules, cellules vides, cases à cocher, blancs, par jeu et quart de siècle (médiane des pages)")
fd = ok[ok.famille == "fisc_declarations"].copy()
fd["periode"] = fd.annee // 25 * 25
t5 = fd.groupby(["jeu", "periode"]).agg(pages=("uuid", "size"), cellules=("cl_n_td", "median"), vides=("cl_vides", "median"), cases=("cl_n_case", "mean"),
                                         blancs=("c_n_blancs", "mean"), conduite=("c_n_conduite", "mean"), lignes=("pl_n_lignes", "median"),
                                         chiffres=("c_chiffres_part", "median"))
t5.round(2).to_csv(TAB / "5_formulaires.csv")
log(t5.round(2).to_string())

# ================================================================ 6. ponctuation x mise en page, un point par document, couleur = siècle
log("\n=== 6. Ponctuation et mise en page par document, par siècle")
X = {"cl_tab_aire": "surface de la page en tableau ou formulaire (Chandra)", "pl_cv_larg": "irrégularité des largeurs de ligne (PERO)",
     "pl_taquets_n": "taquets d'alignement (PERO)"}
for x, xlab in X.items():
    fig, axs = plt.subplots(2, 3, figsize=(13, 8), sharex=True, sharey=True)
    for ax, f in zip(axs.flat, FAMILLES):
        ax.scatter(doc[x], doc.l_seg_ponct, s=4, color=GRIS, alpha=0.2, linewidths=0, zorder=1)
        h = doc[doc.famille == f]
        for s in SIECLES:
            g = h[h.siecle == s]
            if len(g):
                ax.scatter(g[x], g.l_seg_ponct, s=13, color=C_SIECLE[s], alpha=0.75, linewidths=0.3, edgecolors=FOND, zorder=2 + s / 1000)
        ax.set_title(f"{NOMS[f]} ({len(h)} documents)", fontsize=10)
    for s in SIECLES:
        axs[0, 0].scatter([], [], s=30, color=C_SIECLE[s], label=f"{s}-{s + 99}")
    axs[0, 0].legend(fontsize=7.5, loc="upper right", title="siècle", title_fontsize=7.5)
    for ax in axs[1]:
        ax.set_xlabel(xlab, fontsize=8.5)
    for ax in axs[:, 0]:
        ax.set_ylabel("part des lignes ponctuées")
    fig.suptitle("Ponctuation et mise en page : un point par document, couleur = siècle, en gris les autres familles", fontsize=11, fontweight="bold")
    fig.tight_layout()
    fig.savefig(OUT / f"6_ponctuation_x_{x}.png", dpi=160)
    plt.close(fig)
rows = []
for (f, s), h in doc.groupby(["famille", "siecle"]):
    if len(h) >= 15:
        rows.append({"famille": f, "siecle": s, "docs": len(h), "jeux": h.jeu.nunique(), "ponct": h.l_seg_ponct.median(), "tableau": h.cl_tab_aire.median(),
                     "cv_larg": h.pl_cv_larg.median(), "taquets": h.pl_taquets_n.median(),
                     "rho_ponct_tableau": spearmanr(h.cl_tab_aire, h.l_seg_ponct, nan_policy="omit").statistic if h.cl_tab_aire.std() > 0.02 else np.nan,
                     "rho_ponct_cv_larg": spearmanr(h.pl_cv_larg, h.l_seg_ponct, nan_policy="omit").statistic})
t6 = pd.DataFrame(rows)
t6.round(2).to_csv(TAB / "6_familles_siecles.csv", index=False)
log(t6.round(2).to_string(index=False))

(TAB / "resume.txt").write_text("\n".join(res) + "\n")
