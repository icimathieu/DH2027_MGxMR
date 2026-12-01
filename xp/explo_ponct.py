"""Exploration 4.2.1 / 5.1 (ponctuation) -> ../viz/ponctuation/*.png ; resultats/ponctuation/*.csv, resume.txt

uv run --with pandas --with scipy --with matplotlib python explo_ponct.py
"""
import warnings

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy.stats import spearmanr

from explo import FAMILLES, NOMS, RAC, SUEDOIS, SUPPORT, XP, charger, par_doc
from style import ENCRE2, FOND, GRILLE, SERIES

warnings.filterwarnings("ignore")
OUT = RAC / "viz" / "ponctuation"                 # figures
TAB = RAC / "xp" / "resultats" / "ponctuation"   # tableaux et resume.txt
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
acc = pd.read_csv(XP / "accord_pages.csv").merge(e[["uuid", "famille", "dataset", "jeu", "chandra"]], on="uuid")
acc = acc[(acc.chandra == "ok") | (~acc.a.eq("chandra") & ~acc.b.eq("chandra"))]
CL = ["virgule", "point", "pv", "dp", "tiret", "parenth", "excl_int", "guillemets"]
SIG = {"virgule": ",", "point": ".", "pv": ";", "dp": ":", "tiret": "–", "parenth": "( )", "excl_int": "! ?", "guillemets": "« »"}

# ================================================================ 1. vérité terrain (manuscrits français)
log("=== 1. Vérité terrain : LECTAUREP Bronod (1742), répertoires (1830-1908), Testaments de Poilus (1909-1919)")
gt = acc[acc.a == "gt"]
rows = []
for (ds, b), d in gt.groupby(["dataset", "b"]):
    r = {"dataset": ds, "source": b, "pages": len(d), "J_lettres": d.J_let.median(), "J_ponct": d.J_ponct.median(),
         "rappel": d.ponct_min.sum() / d.ponct_a.sum(), "precision": d.ponct_min.sum() / d.ponct_b.sum()}
    for c in ("virgule", "point"):
        r[f"rappel_{c}"] = d[f"{c}_min"].sum() / d[f"{c}_a"].sum()
        r[f"precision_{c}"] = d[f"{c}_min"].sum() / d[f"{c}_b"].sum()
    rows.append(r)
vt = pd.DataFrame(rows).round(2)
vt.to_csv(TAB / "1_verite_terrain.csv", index=False)
log(vt.to_string(index=False))
# densités pour 100 lettres : vérité terrain, éditeurs, modèles
dens = []
for m in ("gt", "gtcorr", "chandra", "kraken", "pero"):
    d = pd.read_csv(XP / f"ponct_{m}.csv").merge(e[["uuid", "dataset", "chandra"]], on="uuid")
    d = d[d.dataset.isin(["lectaurep_bronod", "lectaurep_repertoires", "testaments_poilus"])]
    if m == "chandra":
        d = d[d.chandra == "ok"]
    g = d.groupby("dataset")[["n_lettres", "virgule", "point", "point_final", "point_abrev", "n_seg", "ponct_seg"]].sum()
    g["source"] = m
    dens.append(g.reset_index())
dens = pd.concat(dens)
for c in ("virgule", "point", "point_final", "point_abrev"):
    dens[f"{c}_100"] = 100 * dens[c] / dens.n_lettres
dens["seg_ponct_part"] = dens.ponct_seg / dens.n_seg
dens.round(3).to_csv(TAB / "1_densites_verite.csv", index=False)
log("Densités pour 100 lettres (gt = manuscrit, gtcorr = régularisé par les éditeurs) :")
log(dens[["dataset", "source", "virgule_100", "point_100", "point_final_100", "point_abrev_100"]].round(2).to_string(index=False))

fig, axs = plt.subplots(1, 2, figsize=(10, 3.8), sharey=True)
DS3 = ["lectaurep_bronod", "lectaurep_repertoires", "testaments_poilus"]
MOD = [("chandra", "Chandra", SERIES[0]), ("kraken", "Kraken", SERIES[1]), ("pero", "PERO (imprimé)", GRIS),
       ("gtcorr", "éditeurs (texte régularisé)", SERIES[2])]
for ax, c, titre in zip(axs, ("virgule_100", "point_100"), ("Virgules", "Points")):
    for i, ds in enumerate(DS3):
        ref = dens[(dens.dataset == ds) & (dens.source == "gt")][c].iloc[0]
        for j, (m, lab, col) in enumerate(MOD):
            v = dens[(dens.dataset == ds) & (dens.source == m)][c]
            if len(v):
                ax.scatter(v.iloc[0] / ref, i + (j - 1.5) * 0.17, s=60, color=col, edgecolors=FOND, linewidths=1.5, zorder=3,
                           label=lab if i == 0 else None)
    ax.axvline(1, color=ENCRE2, lw=1, ls=":")
    ax.set_xscale("log")
    ax.set_xticks([0.5, 0.75, 1, 1.5, 2, 3], ["÷2", "0,75", "= manuscrit", "×1,5", "×2", "×3"], fontsize=8)
    ax.set_title(f"{titre} pour 100 lettres, rapportés à la vérité terrain", fontsize=9.5)
    ax.set_yticks(range(3), DS3, fontsize=8.5)
    ax.grid(axis="y", visible=False)
axs[1].legend(fontsize=7.5, loc="lower right")
fig.tight_layout()
fig.savefig(OUT / "1_verite_terrain.png", dpi=160)
plt.close(fig)

# ================================================================ 2. accord entre modèles : lettres vs ponctuation
log("\n=== 2. Accord entre modèles (Jaccard pondéré, médiane des pages) : lettres vs ponctuation")
a2 = acc[~acc.a.str.startswith("gt") & (acc.let_a >= 50) & (acc.let_b >= 50)].copy()
a2["paire"] = a2.a + "–" + a2.b
med = a2.groupby(["jeu", "paire"]).agg(J_let=("J_let", "median"), J_ponct=("J_ponct", "median"), n=("uuid", "size")).reset_index()
med = med[med.n >= 30]


def paire_ref(j):
    """Paire de contrôle du jeu : Chandra–PERO pour l'imprimé, Kraken–HTRflow pour le suédois, Chandra–Kraken sinon."""
    if j in SUEDOIS:
        return "kraken–htrflow"
    return "chandra–kraken" if SUP[j] in ("M", "R", "P", "R>P", "M>P>T") else "chandra–pero"


ctrl = pd.DataFrame([{"jeu": j, "support": SUP[j], "paire": paire_ref(j)} for j in JEUX]).merge(med, on=["jeu", "paire"], how="left")
ctrl["niveau"] = np.select([ctrl.jeu.isin(["lectaurep_bronod", "lectaurep_repertoires", "testaments_poilus"]),
                            ctrl.J_ponct >= 0.8, ctrl.J_ponct >= 0.6], ["vérité terrain", "accord fort", "accord moyen"], "accord faible")
ctrl.round(2).to_csv(TAB / "2_controle_par_jeu.csv", index=False)
log(ctrl.round(2).to_string(index=False))
NIV = ctrl.set_index("jeu").niveau
FIABLES = [j for j in JEUX if NIV[j] in ("accord fort", "vérité terrain")]
log("Jeux retenus pour les mesures fines (accord fort ou vérité terrain) :", len(FIABLES), FIABLES)

fig, ax = plt.subplots(figsize=(7.5, 6.5))
MK = {"chandra–pero": "o", "chandra–kraken": "s", "kraken–htrflow": "^"}
for p, mk in MK.items():
    d = ctrl[ctrl.paire == p]
    ax.scatter(d.J_let, d.J_ponct, marker=mk, s=60, c=[COUL[FAM[j]] for j in d.jeu], edgecolors=FOND, linewidths=1.5, zorder=3)
    ax.scatter([], [], marker=mk, s=50, color=ENCRE2, label=p)
for r in ctrl.itertuples():
    if r.J_ponct < 0.85 or r.J_let < 0.9:
        ax.annotate(r.jeu, (r.J_let, r.J_ponct), xytext=(5, -3), textcoords="offset points", fontsize=6.5, color=ENCRE2)
ax.plot([0, 1], [0, 1], color=ENCRE2, lw=1, ls=":")
ax.set_xlim(0.2, 1.02)
ax.set_ylim(0.1, 1.02)
ax.set_xlabel("accord sur les lettres (Jaccard pondéré, médiane des pages)")
ax.set_ylabel("accord sur les signes de ponctuation")
ax.set_title("La ponctuation est moins stable que les lettres d'un modèle à l'autre")
for f in FAMILLES:
    ax.scatter([], [], s=40, color=COUL[f], label=NOMS[f])
ax.legend(fontsize=7.5, loc="upper left")
fig.tight_layout()
fig.savefig(OUT / "2_accord_lettres_ponctuation.png", dpi=160)
plt.close(fig)

# par signe
rows = []
for p, lab in (("chandra–pero", "imprimé (Chandra–PERO)"), ("chandra–kraken", "manuscrit (Chandra–Kraken)")):
    d = a2[(a2.paire == p) & a2.jeu.map(lambda j: paire_ref(j) == p)]
    for c in CL:
        rows.append({"paire": lab, "signe": SIG[c], "accord": d[f"{c}_min"].sum() / np.maximum(d[f"{c}_a"], d[f"{c}_b"]).sum(),
                     "n": int(d[f"{c}_a"].sum())})
sg = pd.DataFrame(rows)
sg.round(3).to_csv(TAB / "2_accord_par_signe.csv", index=False)
log("Accord par signe (somme des min / somme des max) :")
log(sg.pivot(index="signe", columns="paire", values="accord").round(2).to_string())
fig, ax = plt.subplots(figsize=(6.5, 3.6))
x = np.arange(len(CL))
for k, (lab, col) in enumerate(zip(sg.paire.unique(), (SERIES[0], SERIES[1]))):
    d = sg[sg.paire == lab]
    ax.bar(x + (k - 0.5) * 0.38, d.accord, width=0.36, color=col, label=lab)
ax.set_xticks(x, [SIG[c] for c in CL], fontsize=11)
ax.set_ylabel("accord (0 à 1)")
ax.set_title("Quels signes les modèles lisent-ils de la même façon ?")
ax.legend(fontsize=8)
ax.grid(axis="x", visible=False)
fig.tight_layout()
fig.savefig(OUT / "2_accord_par_signe.png", dpi=160)
plt.close(fig)

# ================================================================ 3. plan liste / phrase, un panneau par famille
IND = {"m_seg_ponct_part": "part des segments ponctués", "m_mots_seg": "mots par segment", "m_virgule_100": "virgules / 100 car.",
       "m_point_final_100": "points finaux / 100 car.", "m_point_abrev_100": "points d'abréviation / 100 car.",
       "m_sq_modal_part": "part du schéma de ponctuation dominant", "m_chiffres_part": "part de chiffres",
       "m_maj_part": "part de majuscules", "m_fin_point_part": "segments finis par un point", "m_ditto_100m": "répétitions / 100 mots"}
d = par_doc(e, list(IND), filtre="m_ok", cle="jeu")
d = d[d.m_mots_seg > 0]
d.round(4).to_csv(TAB / "indicateurs_par_document.csv", index=False)
fig, axs = plt.subplots(2, 3, figsize=(13, 8), sharex=True, sharey=True)
for ax, f in zip(axs.flat, FAMILLES):
    ax.scatter(d.m_mots_seg, d.m_seg_ponct_part, s=5, color=GRIS, alpha=0.25, linewidths=0, zorder=1)
    h = d[d.famille == f]
    jeux = sorted(h.jeu.unique(), key=str.lower)
    for k, j in enumerate(jeux):
        g = h[h.jeu == j]
        col = SERIES[k % len(SERIES)]
        ax.scatter(g.m_mots_seg, g.m_seg_ponct_part, s=11, color=col, alpha=0.55, linewidths=0, zorder=2)
        ax.scatter(g.m_mots_seg.median(), g.m_seg_ponct_part.median(), s=70, color=col, edgecolors=FOND, linewidths=1.8, zorder=4,
                   label=f"{j} ({SUP.get(j, 'I')})")
    ax.set_xscale("log")
    ax.set_title(NOMS[f], fontsize=10)
    ax.legend(fontsize=6.5, loc="lower right" if f not in ("annuaires_catalogues", "articles_scientifiques") else "lower left")
for ax in axs[1]:
    ax.set_xlabel("mots par segment (médiane du document, échelle log)")
for ax in axs[:, 0]:
    ax.set_ylabel("part des segments ponctués")
fig.suptitle("De la liste à la phrase, famille par famille : un point par document, en gris les autres familles",
             fontsize=11, fontweight="bold")
fig.tight_layout()
fig.savefig(OUT / "3_liste_phrase_par_famille.png", dpi=160)
plt.close(fig)

# ================================================================ 4. variance : pages / documents / jeux, par famille
log("\n=== 4. D'où vient la variance des indicateurs de ponctuation ? (somme des carrés emboîtée, pages)")
VAR = ["m_seg_ponct_part", "m_virgule_100", "m_point_final_100", "m_sq_modal_part", "m_mots_seg", "m_chiffres_part", "m_maj_part"]
pg = e[e.m_ok][["famille", "jeu", "annee", "doc", *VAR]].dropna().copy()
pg["m_mots_seg"] = np.log(pg.m_mots_seg.clip(lower=0.5))
for v in ("m_virgule_100", "m_point_final_100"):
    pg[v] = np.sqrt(pg[v])


def decomp(df, v):
    x = df[v]
    tot = ((x - x.mean()) ** 2).sum()
    mj = df.groupby("jeu")[v].transform("mean")
    md = df.groupby(["jeu", "annee", "doc"])[v].transform("mean")
    return [((mj - x.mean()) ** 2).sum() / tot, ((md - mj) ** 2).sum() / tot, ((x - md) ** 2).sum() / tot] if tot else [np.nan] * 3


NIVX = ["entre jeux de données", "entre documents d'un jeu", "entre pages d'un document"]
fig, axs = plt.subplots(2, 3, figsize=(13, 6.2), sharey=True)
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
        g += dec[col].values
    ax.set_yticks(range(len(VAR)), [IND[v] for v in VAR], fontsize=8)
    ax.set_xlim(0, 1)
    ax.set_title(f"{NOMS[f]} ({h.jeu.nunique()} jeux, {len(h):,} p.)".replace(",", " "), fontsize=9.5)
    ax.grid(visible=False)
    ax.invert_yaxis()
axs[1, 1].legend(loc="upper center", bbox_to_anchor=(0.5, -0.1), ncol=3, fontsize=8.5)
fig.suptitle("D'où vient la variance de la ponctuation ?", fontsize=11, fontweight="bold")
fig.tight_layout()
fig.savefig(OUT / "4_variance_par_famille.png", dpi=160)
plt.close(fig)
dec_all = pd.concat(dec_all).round(3)
dec_all.to_csv(TAB / "4_variance_par_famille.csv")
log(dec_all.to_string())

# diversité interne : par jeu, part de la variance (indicateurs standardisés) qui est entre pages d'un même document
z = pg.copy()
for v in VAR:
    z[v] = (z[v] - z[v].mean()) / z[v].std()
rows = []
for j, h in z.groupby("jeu"):
    if h.groupby(["annee", "doc"]).ngroups < 5:
        continue
    md = h.groupby(["annee", "doc"])[VAR].transform("mean")
    intra = ((h[VAR] - md) ** 2).sum().sum()
    inter = ((md - h[VAR].mean()) ** 2).sum().sum()
    rows.append({"jeu": j, "famille": FAM[j], "n_docs": h.groupby(["annee", "doc"]).ngroups, "n_pages": len(h),
                 "dispersion": (intra + inter) / len(h) / len(VAR), "part_intra_doc": intra / (intra + inter)})
dv = pd.DataFrame(rows)
dv.round(3).to_csv(TAB / "4_diversite_interne.csv", index=False)
fig, axs = plt.subplots(1, 2, figsize=(11, 7), sharey=True)
ordre = [j for j in JEUX if j in set(dv.jeu)]
y = {j: i for i, j in enumerate(ordre[::-1])}
for ax, c, lab in zip(axs, ("dispersion", "part_intra_doc"),
                      ("dispersion du jeu (1 = corpus entier)", "part de la dispersion entre pages d'un même document")):
    for r in dv.itertuples():
        ax.plot([0, getattr(r, c)], [y[r.jeu]] * 2, color=GRILLE, lw=2, zorder=1)
        ax.scatter(getattr(r, c), y[r.jeu], s=55, color=COUL[r.famille], edgecolors=FOND, linewidths=1.5, zorder=3)
    ax.set_xlabel(lab, fontsize=8.5)
    ax.grid(axis="y", visible=False)
axs[0].set_yticks(list(y.values()), [f"{j} ({SUP.get(j, 'I')})" for j in y], fontsize=8)
axs[1].set_xlim(0, 1)
for f in FAMILLES:
    axs[0].scatter([], [], s=40, color=COUL[f], label=NOMS[f])
axs[0].legend(fontsize=7.5, loc="lower right")
fig.suptitle("Diversité interne des jeux de données (ponctuation)", fontsize=11, fontweight="bold")
fig.tight_layout()
fig.savefig(OUT / "4_diversite_interne.png", dpi=160)
plt.close(fig)
log("Diversité interne (dispersion, part intra-document) :")
log(dv.round(2).to_string(index=False))

# ================================================================ 5. trajectoires : tous les jeux d'au moins 6 années
log("\n=== 5. Tendances avec l'année (rho de Spearman, documents) : source de référence / second modèle")
SECOND = {j: ("k_" if SUP[j] in ("M", "R", "P", "R>P", "M>P>T") else "p_") for j in JEUX}
T_IND = ["seg_ponct_part", "virgule_100", "point_final_100", "point_abrev_100", "fin_point_part", "sq_modal_part",
         "mots_seg", "chiffres_part", "ditto_100m", "maj_part"]
cols = [f"{p}{c}" for p in ("m_", "p_", "k_") for c in T_IND]
dd = e[e.m_ok].groupby(["famille", "jeu", "annee", "doc"], as_index=False)[cols].median()
longs = [j for j in JEUX if dd[dd.jeu == j].annee.nunique() >= 6 and len(dd[dd.jeu == j]) >= 20]   # assez de documents pour une tendance
rows = []
for j in longs:
    h = dd[dd.jeu == j]
    for c in T_IND:
        r1 = spearmanr(h.annee, h[f"m_{c}"], nan_policy="omit").statistic
        s2 = h[f"{SECOND[j]}{c}"]
        r2 = spearmanr(h.annee, s2, nan_policy="omit").statistic if s2.notna().sum() >= 10 else np.nan
        rows.append({"jeu": j, "indicateur": c, "rho_ref": r1, "rho_second": r2, "n_docs": len(h),
                     "debut": int(h.annee.min()), "fin": int(h.annee.max())})
tr = pd.DataFrame(rows)
tr["robuste"] = (np.sign(tr.rho_ref) == np.sign(tr.rho_second)) & (tr.rho_ref.abs() >= 0.3) & (tr.rho_second.abs() >= 0.2)
tr.round(2).to_csv(TAB / "5_tendances.csv", index=False)
piv = tr.pivot(index="jeu", columns="indicateur", values="rho_ref").reindex(index=longs, columns=T_IND)
rob = tr.pivot(index="jeu", columns="indicateur", values="robuste").reindex(index=longs, columns=T_IND)
log(piv.round(2).to_string())
log("Tendances confirmées par le second modèle (même signe, |rho| >= 0,3 et 0,2) :")
for r in tr[tr.robuste].sort_values("rho_ref").itertuples():
    log(f"   {r.jeu:32s} {r.indicateur:18s} {r.rho_ref:+.2f} / {r.rho_second:+.2f}  ({r.debut}-{r.fin}, {r.n_docs} doc.)")

fig, ax = plt.subplots(figsize=(10, 8))
im = ax.imshow(piv.values, cmap="RdBu_r", vmin=-0.8, vmax=0.8, aspect="auto")
for i in range(piv.shape[0]):
    for k in range(piv.shape[1]):
        v = piv.values[i, k]
        if not np.isnan(v):
            ax.text(k, i, f"{v:+.2f}" + ("*" if rob.values[i, k] else ""), ha="center", va="center", fontsize=7,
                    color="white" if abs(v) > 0.5 else ENCRE2, fontweight="bold" if rob.values[i, k] else "normal")
ax.set_xticks(range(len(T_IND)), [IND.get(f"m_{c}", c).replace(" / 100 car.", "\n/ 100 car.").replace(" du ", "\ndu ").replace("segments ", "segments\n")
                                  for c in T_IND], fontsize=7.5, rotation=30, ha="right")
ax.set_yticks(range(len(longs)), [f"{j} ({SUP.get(j, 'I')})" for j in longs], fontsize=8)
ax.grid(False)
fig.colorbar(im, ax=ax, shrink=0.6, label="ρ de Spearman avec l'année")
ax.set_title("Tendances de la ponctuation dans le temps, par jeu de données\n* : confirmée par un second modèle (PERO pour l'imprimé, Kraken pour le manuscrit)", fontsize=10)
fig.tight_layout()
fig.savefig(OUT / "5_tendances_heatmap.png", dpi=160)
plt.close(fig)


def grille(col, titre, fichier, ylim=None):
    n = len(longs)
    nc = 6
    fig, axs = plt.subplots(-(-n // nc), nc, figsize=(15, 2.3 * -(-n // nc)), sharey=ylim is not None)
    for ax, j in zip(axs.flat, longs):
        h = dd[dd.jeu == j].sort_values("annee")
        ax.scatter(h.annee, h[f"m_{col}"], s=6, color=COUL[FAM[j]], alpha=0.4, linewidths=0)
        for p, ls, c in (("m_", "-", COUL[FAM[j]]), (SECOND[j], "--", ENCRE2)):
            m = h.groupby("annee")[f"{p}{col}"].median()
            m = m.rolling(5, center=True, min_periods=2).median() if len(m) >= 8 else m
            ax.plot(m.index, m.values, ls=ls, color=c, lw=1.8)
        ax.set_title(f"{j} ({SUP.get(j, 'I')})", fontsize=7.5)
        ax.tick_params(labelsize=6.5)
        if ylim:
            ax.set_ylim(*ylim)
    for ax in list(axs.flat)[n:]:
        ax.set_visible(False)
    fig.suptitle(titre + " — trait plein : source de référence ; tirets : second modèle", fontsize=10.5, fontweight="bold")
    fig.tight_layout()
    fig.savefig(OUT / fichier, dpi=150)
    plt.close(fig)


grille("seg_ponct_part", "Part des segments ponctués, par document", "5_traj_segments_ponctues.png", (-0.03, 1.03))
grille("virgule_100", "Virgules pour 100 caractères, par document", "5_traj_virgules.png")
grille("fin_point_part", "Part des segments terminés par un point, par document", "5_traj_point_final.png", (-0.03, 1.03))
grille("sq_modal_part", "Part du schéma de ponctuation dominant de la page, par document", "5_traj_schema.png", (-0.03, 1.03))
grille("point_abrev_100", "Points d'abréviation pour 100 caractères, par document", "5_traj_abreviations.png")

# ================================================================ 6. schémas de ponctuation (squelettes) par jeu et période
log("\n=== 6. Schéma de ponctuation dominant (squelette le plus fréquent des segments d'une page), par jeu et demi-siècle")
e["periode"] = (e.annee // 50 * 50)
sq = e[e.m_ok].groupby(["jeu", "periode"]).agg(schema=("m_sq_modal", lambda s: " | ".join(f"{k} {v / len(s):.0%}" for k, v in s.value_counts().head(3).items())),
                                               part=("m_sq_modal_part", "median"), pages=("uuid", "size")).reset_index()
sq.to_csv(TAB / "6_schemas.csv", index=False)
log(sq[sq.jeu.isin([j for j in JEUX if FAM[j] in ("annuaires_catalogues", "fisc_roles", "PV_actes")])].round(2).to_string(index=False))

# ================================================================ 7. conventions : annuaires, deux façons de clore l'entrée
log("\n=== 7. Annuaires : fin d'entrée (PERO, lignes physiques) et marques de répétition, par demi-siècle")
an = e[(e.famille == "annuaires_catalogues") & (e.p_n_seg >= 10)]
cv = an.groupby(["jeu", "periode"])[["p_fin_point_part", "p_seg_ponct_part", "p_virgule_100", "p_point_abrev_100", "p_ditto_100m",
                                     "c_ditto_100m", "p_mots_seg"]].median().round(2)
cv.to_csv(TAB / "7_annuaires_conventions.csv")
log(cv.to_string())

# ================================================================ 8. Testaments de Poilus : manuscrit vs édition
log("\n=== 8. Testaments de Poilus : ce que les éditeurs ajoutent")
pe = acc[(acc.a == "gt") & (acc.b == "gtcorr")]
for c in ("virgule", "point", "pv", "dp", "tiret", "parenth"):
    log(f"   {SIG[c]:4s} manuscrit {int(pe[c + '_a'].sum()):6d}  édition {int(pe[c + '_b'].sum()):6d}  x{pe[c + '_b'].sum() / max(pe[c + '_a'].sum(), 1):.2f}")
g = e[e.dataset == "testaments_poilus"]
log("   pages sans aucune virgule dans le manuscrit :", f"{(g.g_virgule == 0).mean():.0%}", "; sans aucun point :", f"{(g.g_point == 0).mean():.0%}")

# ================================================================ 9. répertoires de notaires : texte pré-imprimé vs texte rempli à la main (vérité terrain)
log("\n=== 9. LECTAUREP répertoires (vérité terrain) : lignes pré-imprimées vs manuscrites")
import gzip
from feat_ponct import mesures
typ = {}
with gzip.open(XP / "lignes_gt.tsv.gz", "rt", encoding="utf-8") as g:
    next(g)
    for ligne in g:
        q = ligne.rstrip("\n").split("\t")
        if len(q) > 8 and q[8].strip():
            typ.setdefault((q[0], q[7] or "sans type"), []).append(q[8].strip())
rep = set(e[e.dataset == "lectaurep_repertoires"].uuid)
tot = {}
for (u, t), segs in typ.items():
    if u in rep:
        tot.setdefault("pré-imprimé" if t == "printed" else "manuscrit", []).extend(segs)
for k, segs in tot.items():
    r = mesures(segs)
    log(f"   {k:12s} {r['n_seg']:6d} lignes ; ponctuées {r['ponct_seg'] / r['n_seg']:.0%} ; virgules {100 * r['virgule'] / r['n_car']:.2f} / 100 car. ; "
        f"points {100 * r['point'] / r['n_car']:.2f} ; parenthèses {100 * r['parenth'] / r['n_car']:.2f} ; mots par ligne {r['n_mots'] / r['n_seg']:.1f}")

# ================================================================ 10. tableau descriptif : familles, puis familles x siècle (médiane des documents)
log("\n=== 10. Médiane des documents par famille (source de référence)")
D10 = ["m_seg_ponct_part", "m_mots_seg", "m_virgule_100", "m_point_final_100", "m_point_abrev_100", "m_fin_point_part", "m_sq_modal_part",
       "m_chiffres_part", "m_maj_part"]
fa = d.groupby("famille")[D10].median().reindex(FAMILLES)
fa.insert(0, "docs", d.groupby("famille").size())
fa.round(2).to_csv(TAB / "10_familles.csv")
log(fa.round(2).to_string())
d["siecle"] = (d.annee // 100 * 100).astype(int)
fs = d.groupby(["famille", "siecle"]).agg(docs=("doc", "size"), jeux=("jeu", "nunique"), seg_ponct=("m_seg_ponct_part", "median"),
                                           mots_seg=("m_mots_seg", "median"), virgules=("m_virgule_100", "median"),
                                           schema=("m_sq_modal_part", "median"), chiffres=("m_chiffres_part", "median"))
fs.round(2).to_csv(TAB / "10_familles_siecles.csv")
log(fs.round(2).to_string())

(TAB / "resume.txt").write_text("\n".join(res) + "\n")
