"""Exploration 5.1 + 5.2 : la ponctuation recule-t-elle quand la structure passe dans le support ?
-> ../viz/transfert/*.png ; resultats/transfert/*.csv, resume.txt

uv run --with pandas --with scipy --with matplotlib python explo_transfert.py
"""
import warnings

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy.stats import spearmanr, wilcoxon

from explo import FAMILLES, NOMS, RAC, SUEDOIS, SUPPORT, XP, charger
from style import ENCRE2, FOND, GRILLE, SERIES

warnings.filterwarnings("ignore")
OUT = RAC / "viz" / "transfert"                 # figures
TAB = RAC / "xp" / "resultats" / "transfert"   # tableaux et resume.txt
OUT.mkdir(parents=True, exist_ok=True)
TAB.mkdir(parents=True, exist_ok=True)
COUL = dict(zip(FAMILLES, [SERIES[3], SERIES[2], SERIES[1], SERIES[4], SERIES[0], SERIES[6]]))
GRIS = "#c9c8c2"
res = []


def log(*a):
    print(*a)
    res.append(" ".join(map(str, a)))


e = charger().copy()
FAM = e.groupby("jeu").famille.first()
JEUX = [j for f in FAMILLES for j in sorted(e[e.famille == f].jeu.unique(), key=str.lower)]
SUP = {j: SUPPORT.get(j, "I") for j in JEUX}
MANU = {j for j in JEUX if SUP[j] in ("M", "R", "P", "R>P", "M>P>T")}
ctrl = pd.read_csv(RAC / "xp/resultats/ponctuation/2_controle_par_jeu.csv").set_index("jeu").niveau
FIABLES = [j for j in JEUX if ctrl.get(j) in ("accord fort", "vérité terrain")]
meta = e[["uuid", "famille", "jeu", "annee", "doc", "chandra", "pero_conf"]]
LONG = ["1-5", "6-10", "11-20", "21-40", "41-80", "81+"]

# ================================================================ 1. ligne par ligne : en tableau / hors tableau, à longueur égale
log("=== 1. Lignes en tableau (bloc Table/Form de Chandra) vs lignes de texte, à longueur de ligne égale")
log("    mise en page = Chandra ; texte = PERO (imprimé), Kraken (manuscrit non suédois), HTRflow (suédois)")
z = []
for m in ("pero", "kraken", "htrflow"):
    d = pd.read_csv(XP / f"zones_{m}.csv").merge(meta, on="uuid")
    d = d[d.chandra == "ok"]
    if m == "pero":
        d = d[~d.jeu.isin(MANU)]
    elif m == "kraken":
        d = d[d.jeu.isin(MANU - SUEDOIS)]
    else:
        d = d[d.jeu.isin(SUEDOIS)]
    d["modele"] = m
    z.append(d)
z = pd.concat(z)
z = z[z.zone.isin(["tab", "texte"])]
z["longueur"] = pd.Categorical(z.longueur, LONG, ordered=True)
NUMS = ["lignes", "car", "ponct", "signes", "virgule", "point", "fin_point", "chiffres"]


def taux(d, par):
    g = d.groupby(par, observed=True)[NUMS].sum()
    g["part_ponct"] = g.ponct / g.lignes
    g["virg_100"] = 100 * g.virgule / g.car
    g["signes_100"] = 100 * g.signes / g.car
    g["chiffres_part"] = g.chiffres / g.car
    return g


t = taux(z, ["famille", "zone", "longueur"])
t.round(3).to_csv(TAB / "1_lignes_par_zone_famille.csv")
tg = taux(z, ["zone", "longueur"])
log(tg[["lignes", "part_ponct", "virg_100", "signes_100", "chiffres_part"]].round(3).to_string())

fig, axs = plt.subplots(2, 4, figsize=(14, 6.4), sharex=True, sharey=True)
panneaux = [("Tout le corpus", z)] + [(NOMS[f], z[z.famille == f]) for f in FAMILLES]
for ax, (titre, d) in zip(axs.flat, panneaux):
    g = taux(d, ["zone", "longueur"])
    for zone, col, lab in (("texte", SERIES[0], "ligne dans un bloc de texte"), ("tab", SERIES[1], "ligne dans un tableau ou un formulaire")):
        if zone in g.index.get_level_values(0):
            h = g.loc[zone]
            h = h[h.lignes >= 200]
            ax.plot([LONG.index(i) for i in h.index], h.part_ponct, "-o", color=col, lw=2, ms=5, label=lab)
    ax.set_title(titre, fontsize=9.5)
    ax.set_xticks(range(len(LONG)), LONG, fontsize=8)
    ax.set_ylim(0, 1.02)
axs.flat[-1].set_visible(False)
axs[0, 0].legend(fontsize=7.5, loc="upper left")
for ax in axs[1]:
    ax.set_xlabel("longueur de la ligne (caractères)")
for ax in axs[:, 0]:
    ax.set_ylabel("part des lignes ponctuées")
fig.suptitle("Part des lignes ponctuées selon leur longueur, en tableau et hors tableau", fontsize=11, fontweight="bold")
fig.tight_layout()
fig.savefig(OUT / "1_lignes_tableau_vs_texte.png", dpi=160)
plt.close(fig)

# écart apparié dans une même page (pages qui ont les deux zones), standardisé sur la longueur
pp = z.groupby(["uuid", "jeu", "zone", "longueur"], observed=True)[["lignes", "ponct"]].sum().reset_index()
piv = pp.pivot_table(index=["uuid", "jeu", "longueur"], columns="zone", values=["lignes", "ponct"], observed=True).dropna()
piv.columns = [f"{a}_{b}" for a, b in piv.columns]
piv = piv[(piv.lignes_tab >= 3) & (piv.lignes_texte >= 3)].reset_index()
piv["ecart"] = piv.ponct_tab / piv.lignes_tab - piv.ponct_texte / piv.lignes_texte
piv["poids"] = np.minimum(piv.lignes_tab, piv.lignes_texte)
pg = piv.groupby(["uuid", "jeu"]).apply(lambda d: np.average(d.ecart, weights=d.poids)).rename("ecart").reset_index()
rows = []
for j, d in pg.groupby("jeu"):
    if len(d) >= 20:
        rows.append({"jeu": j, "pages": len(d), "ecart_median": d.ecart.median(), "part_negatif": (d.ecart < 0).mean(),
                     "p_wilcoxon": wilcoxon(d.ecart).pvalue})
ap = pd.DataFrame(rows).sort_values("ecart_median")
ap.round(4).to_csv(TAB / "1_ecart_apparie_par_jeu.csv", index=False)
log("Écart apparié dans une même page, à longueur égale (part ponctuée en tableau − en texte) :")
log(ap.round(3).to_string(index=False))
log(f"   toutes pages : médiane {pg.ecart.median():+.3f}, {(pg.ecart < 0).mean():.0%} des {len(pg)} pages ont un écart négatif")

# ================================================================ 2. corrélations par document, à l'intérieur des jeux
log("\n=== 2. Documents : ponctuation (PERO/Kraken/HTRflow, lignes) vs mise en page (Chandra, PERO, D-FINE), intra-jeu")
e["l_seg_ponct"] = np.where(e.jeu.isin(SUEDOIS), e.h_seg_ponct_part, np.where(e.jeu.isin(MANU), e.k_seg_ponct_part, e.p_seg_ponct_part))
e["l_virg"] = np.where(e.jeu.isin(SUEDOIS), e.h_virgule_100, np.where(e.jeu.isin(MANU), e.k_virgule_100, e.p_virgule_100))
e["l_mots"] = np.log(np.where(e.jeu.isin(SUEDOIS), e.h_mots_seg, np.where(e.jeu.isin(MANU), e.k_mots_seg, e.p_mots_seg)).clip(0.5))
e["d_entrees"] = np.log1p(e.d_nb_Entry)
LAY = {"cl_tab_aire": "surface en tableau (Chandra)", "cl_vides": "cellules vides (Chandra)", "pl_taquets_n": "taquets d'alignement (PERO)",
       "pl_rangs": "lignes en rangée (PERO)", "pl_cv_larg": "irrégularité des largeurs (PERO)", "d_entrees": "entrées (D-FINE)"}
TXT = {"l_seg_ponct": "part des lignes ponctuées", "l_virg": "virgules / 100 car.", "l_mots": "mots par ligne (log)"}
ok = e[(e.chandra == "ok") & e.l_seg_ponct.notna()]
doc = ok.groupby(["famille", "jeu", "annee", "doc"], as_index=False)[[*LAY, *TXT]].median()
doc.round(4).to_csv(TAB / "2_documents.csv", index=False)


def intra(d, a, b, controle=None):
    """rho de Spearman après centrage des rangs par jeu ; controle : résidus des rangs sur une 3e variable."""
    d = d[["jeu", a, b] + ([controle] if controle else [])].dropna()
    r = d.groupby("jeu")[[a, b] + ([controle] if controle else [])].rank()
    r = r - r.groupby(d.jeu).transform("mean")
    if controle:
        for c in (a, b):
            beta = (r[c] * r[controle]).sum() / (r[controle] ** 2).sum()
            r[c] = r[c] - beta * r[controle]
    return np.corrcoef(r[a], r[b])[0, 1], len(d)


rows = []
for lay in LAY:
    for txt in ("l_seg_ponct", "l_virg"):
        for nom, d in (("tous", doc), ("fiables", doc[doc.jeu.isin(FIABLES)])):
            g = spearmanr(d[lay], d[txt], nan_policy="omit").statistic
            w, n = intra(d, lay, txt)
            wc, _ = intra(d, lay, txt, "l_mots")
            rows.append({"mise_en_page": LAY[lay], "ponctuation": TXT[txt], "jeux": nom, "rho_global": g, "rho_intra_jeu": w,
                         "rho_intra_longueur_controlee": wc, "n_docs": n})
co = pd.DataFrame(rows)
co.round(3).to_csv(TAB / "2_correlations.csv", index=False)
log(co.round(2).to_string(index=False))

# par jeu : rho(surface en tableau, part ponctuée)
rows = []
for j, d in doc.groupby("jeu"):
    d = d.dropna(subset=["cl_tab_aire", "l_seg_ponct"])
    if len(d) >= 20 and d.cl_tab_aire.std() > 0.02:
        rows.append({"jeu": j, "docs": len(d), "tab_moy": d.cl_tab_aire.mean(), "rho_tab": spearmanr(d.cl_tab_aire, d.l_seg_ponct).statistic,
                     "rho_taquets": spearmanr(d.pl_taquets_n, d.l_seg_ponct, nan_policy="omit").statistic,
                     "rho_tab_virg": spearmanr(d.cl_tab_aire, d.l_virg, nan_policy="omit").statistic})
pj = pd.DataFrame(rows)
pj.round(3).to_csv(TAB / "2_correlations_par_jeu.csv", index=False)
fig, ax = plt.subplots(figsize=(7.5, 6.5))
pj = pj.sort_values("rho_tab")
y = np.arange(len(pj))
ax.barh(y, pj.rho_tab, color=[COUL[FAM[j]] for j in pj.jeu], height=0.7)
ax.scatter(pj.rho_taquets, y, marker="D", s=26, color=ENCRE2, zorder=3, label="avec les taquets d'alignement (PERO)")
ax.set_yticks(y, [f"{j} ({SUP.get(j, 'I')}, {n} doc.)" for j, n in zip(pj.jeu, pj.docs)], fontsize=8)
ax.axvline(0, color=ENCRE2, lw=1)
ax.set_xlabel("ρ de Spearman entre documents d'un même jeu")
ax.set_title("Part des lignes ponctuées vs surface en tableau, jeu par jeu\n(barre : surface en tableau de Chandra ; losange : taquets PERO)", fontsize=10)
ax.legend(fontsize=7.5, loc="lower right")
ax.grid(axis="y", visible=False)
fig.tight_layout()
fig.savefig(OUT / "2_correlations_par_jeu.png", dpi=160)
plt.close(fig)
log("Par jeu (documents) :")
log(pj.round(2).to_string(index=False))

# ================================================================ 3. trajectoires conjointes : tableau × ponctuation, par quart de siècle
log("\n=== 3. Trajectoires conjointes par quart de siècle (médiane des documents)")
doc["periode"] = doc.annee // 25 * 25
tj = doc.groupby(["famille", "jeu", "periode"]).agg(tab=("cl_tab_aire", "median"), ponct=("l_seg_ponct", "median"),
                                                    taquets=("pl_taquets_n", "median"), virg=("l_virg", "median"), docs=("doc", "size")).reset_index()
tj = tj[tj.docs >= 3]
tj.round(3).to_csv(TAB / "3_trajectoires.csv", index=False)
fig, axs = plt.subplots(2, 3, figsize=(13, 8), sharex=True, sharey=True)
for ax, f in zip(axs.flat, FAMILLES):
    ax.scatter(doc.cl_tab_aire, doc.l_seg_ponct, s=4, color=GRIS, alpha=0.2, linewidths=0)
    for k, j in enumerate([j for j in JEUX if FAM[j] == f]):
        h = tj[tj.jeu == j].sort_values("periode")
        if not len(h):
            continue
        col = SERIES[k % len(SERIES)]
        ax.plot(h.tab, h.ponct, "-", color=col, lw=1.6, alpha=0.9)
        ax.scatter(h.tab, h.ponct, s=22, color=col, edgecolors=FOND, linewidths=1, zorder=3, label=f"{j} ({SUP.get(j, 'I')})")
        if len(h) > 1:
            ax.annotate("", xy=(h.tab.iloc[-1], h.ponct.iloc[-1]), xytext=(h.tab.iloc[-2], h.ponct.iloc[-2]),
                        arrowprops=dict(arrowstyle="-|>", color=col, lw=1.6))
        ax.annotate(str(int(h.periode.iloc[0])), (h.tab.iloc[0], h.ponct.iloc[0]), xytext=(3, 3), textcoords="offset points", fontsize=6, color=ENCRE2)
        ax.annotate(str(int(h.periode.iloc[-1])), (h.tab.iloc[-1], h.ponct.iloc[-1]), xytext=(3, 3), textcoords="offset points", fontsize=6, color=ENCRE2)
    ax.set_title(NOMS[f], fontsize=10)
    ax.legend(fontsize=6.5, loc="upper right")
for ax in axs[1]:
    ax.set_xlabel("surface de la page en tableau ou formulaire (Chandra)")
for ax in axs[:, 0]:
    ax.set_ylabel("part des lignes ponctuées")
fig.suptitle("Où se loge la structure ? Trajectoire de chaque jeu par quart de siècle (flèche = sens du temps)", fontsize=11, fontweight="bold")
fig.tight_layout()
fig.savefig(OUT / "3_trajectoires_conjointes.png", dpi=160)
plt.close(fig)
rows = []
for j, h in tj.groupby("jeu"):
    h = h.sort_values("periode")
    if len(h) >= 2:
        rows.append({"jeu": j, "de": int(h.periode.iloc[0]), "a": int(h.periode.iloc[-1]), "d_tab": h.tab.iloc[-1] - h.tab.iloc[0],
                     "d_ponct": h.ponct.iloc[-1] - h.ponct.iloc[0], "d_taquets": h.taquets.iloc[-1] - h.taquets.iloc[0],
                     "d_virg": h.virg.iloc[-1] - h.virg.iloc[0]})
dl = pd.DataFrame(rows)
dl.round(3).to_csv(TAB / "3_deltas.csv", index=False)
log(dl.round(2).to_string(index=False))
log("   rho entre jeux (variation de la surface en tableau, variation de la part ponctuée) :",
    round(spearmanr(dl.d_tab, dl.d_ponct).statistic, 2), "; avec les taquets :", round(spearmanr(dl.d_taquets, dl.d_ponct, nan_policy="omit").statistic, 2),
    f"({len(dl)} jeux)")

# ================================================================ 4. passage du manuscrit à l'imprimé dans une même série (confiance PERO comme indice)
log("\n=== 4. Séries qui changent de support : pages « imprimées » (confiance PERO >= 0,85) vs « manuscrites » (< 0,6)")
rows = []
for j in ("massachusetts_valuation_lists", "wayland_valuation_lists", "se_taxeringslangder", "kalix_bouppteckningar",
          "ontario_assessment_rolls", "huber_tax", "nist_sd2_1040", "lectaurep_repertoires"):
    h = e[(e.jeu == j) & (e.chandra == "ok")]
    for nom, d in (("imprimé", h[h.pero_conf >= 0.85]), ("manuscrit", h[h.pero_conf < 0.6])):
        if len(d) >= 20:
            rows.append({"jeu": j, "etat": nom, "pages": len(d), "annee_med": d.annee.median(), "tab": d.cl_tab_aire.median(),
                         "ponct_C": d.c_seg_ponct_part.median(), "ponct_K": d.k_seg_ponct_part.median(), "virg_C": d.c_virgule_100.median(),
                         "virg_K": d.k_virgule_100.median(), "chiffres": d.c_chiffres_part.median(), "ditto": d.c_ditto_100m.mean()})
sp = pd.DataFrame(rows)
sp.round(3).to_csv(TAB / "4_changement_de_support.csv", index=False)
log(sp.round(2).to_string(index=False))

# ================================================================ 5. les chiffres passent dans les cases
log("\n=== 5. Chiffres et séparateurs numériques, en tableau / hors tableau (lignes)")
log(taux(z, ["famille", "zone"])[["lignes", "chiffres_part", "virg_100", "part_ponct"]].round(3).to_string())

(TAB / "resume.txt").write_text("\n".join(res) + "\n")
