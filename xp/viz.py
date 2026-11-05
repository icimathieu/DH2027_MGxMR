"""Figures de structuration au cours du temps, depuis data/feat_chandra.csv et data/feat_pero.csv -> ../viz/*.png

uv run --with pandas --with matplotlib python viz.py
"""
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from style import *  # noqa: F401,F403
from style import COUL, ENCRE2, FAMILLES, FOND, ICI, NOMS, OUT, PAS, SERIES


def charger(nom):
    p = ICI / "data" / nom
    if not p.exists():
        return None
    d = pd.read_csv(p)
    d["annee"] = pd.to_numeric(d["annee"], errors="coerce")
    d = d.dropna(subset=["annee"])
    d["tranche"] = (d["annee"] // PAS * PAS).astype(int)
    return d


def familles(d):
    return [f for f in FAMILLES if f in set(d["famille"])]


def etiquettes(ax, items, ecart=13):
    """Étiquettes directes en bout de ligne, écartées verticalement (en points) pour ne pas se chevaucher."""
    ax.figure.canvas.draw()
    pix = sorted(((ax.transData.transform((x, y))[1], x, y, t) for x, y, t in items))
    prec = None
    for yp, x, y, t in pix:
        yp2 = yp if prec is None else max(yp, prec + ecart * ax.figure.dpi / 72)
        prec = yp2
        ax.annotate(t, (x, y), xytext=(6, (yp2 - yp) * 72 / ax.figure.dpi), textcoords="offset points",
                    va="center", fontsize=8.5, color=ENCRE2)


def courbe_famille(ax, d, col, agg="median", min_n=20):
    """Une ligne par famille : statistique de `col` par tranche de PAS ans (tranches avec >= min_n pages)."""
    fins = []
    for f in familles(d):
        g = d[d.famille == f].groupby("tranche")[col].agg([agg, "size"])
        g = g[g["size"] >= min_n]
        if g.empty:
            continue
        x = g.index + PAS / 2
        ax.plot(x, g[agg], color=COUL[f], lw=2, marker="o", ms=4.5, mec=FOND, mew=1.5, label=NOMS[f])
        fins.append((x[-1], g[agg].iloc[-1], NOMS[f]))
    etiquettes(ax, fins)


# ---------- Chandra ----------
c = charger("feat_chandra.csv")
if c is not None:
    c = c[c.boucle == 0]   # sorties tronquées ou en boucle (feat_chandra.py) : hors figures
    A = [k for k in c if k.startswith("aire_")]
    c["tableau_form"] = c[["aire_Table", "aire_Form", "aire_Table-Of-Contents"]].sum(axis=1)
    groupes = {"Texte": ["aire_Text"], "Liste": ["aire_List-Group"], "Tableau": ["aire_Table", "aire_Table-Of-Contents"],
               "Formulaire": ["aire_Form"], "Titres, en-têtes": ["aire_Section-Header", "aire_Page-Header", "aire_Page-Footer"]}
    groupes["Autre"] = [k for k in A if not any(k in v for v in groupes.values())]
    for g, cols in groupes.items():
        c["g_" + g] = c[cols].sum(axis=1)

    # 1. Composition de la page par famille et par tranche (aire moyenne de chaque type de bloc Chandra)
    fs = familles(c)
    fig, axs = plt.subplots(1, len(fs), figsize=(4.2 * len(fs), 4.2), sharey=True)
    coul_g = SERIES[:5] + ["#a8a7a1"]
    for ax, f in zip(axs, fs):
        t = c[c.famille == f].groupby("tranche")[["g_" + g for g in groupes]].mean()
        n = c[c.famille == f].groupby("tranche").size()
        t = t[n >= 20]
        bas = np.zeros(len(t))
        for (g, _), col in zip(groupes.items(), coul_g):
            ax.bar(t.index + PAS / 2, t["g_" + g], bottom=bas, width=PAS * 0.82, color=col, edgecolor=FOND, lw=1,
                   label=g)
            bas += t["g_" + g].values
        ax.set_title(NOMS[f], loc="left")
        ax.grid(axis="x", visible=False)
    axs[0].set_ylabel("part moyenne de la surface de la page")
    axs[-1].legend(loc="upper left", bbox_to_anchor=(1, 1), fontsize=9)
    fig.suptitle(f"Ce que Chandra voit sur la page, par tranche de {PAS} ans", x=0.01, ha="left", fontweight="bold")
    fig.tight_layout()
    fig.savefig(OUT / "01_chandra_composition.png", dpi=150)
    plt.close(fig)

    # 2. Trans-familles : part de la page en tableau ou formulaire
    fig, axs = plt.subplots(1, 2, figsize=(12, 4.4))
    courbe_famille(axs[0], c, "tableau_form", agg="mean")
    axs[0].set_title("Surface en tableau ou formulaire (moyenne par page)", loc="left")
    axs[0].set_ylim(0, 1)
    axs[0].yaxis.set_major_formatter(plt.matplotlib.ticker.PercentFormatter(1))
    c["a_tableau"] = (c["tableau_form"] > 0.05).astype(float)
    courbe_famille(axs[1], c, "a_tableau", agg="mean")
    axs[1].set_ylim(0, 1)
    axs[1].yaxis.set_major_formatter(plt.matplotlib.ticker.PercentFormatter(1))
    axs[1].set_title("Pages avec un tableau ou formulaire (> 5 % de la page)", loc="left")
    for ax in axs:
        ax.set_xlabel("année")
    fig.tight_layout()
    fig.savefig(OUT / "02_chandra_tableaux_temps.png", dpi=150)
    plt.close(fig)

    # 2b. Cellules vides : la structure imprimée qui attend d'être remplie
    t = c[c.n_td >= 10].copy()
    t["vide"] = t.n_td_vide / t.n_td
    fig, ax = plt.subplots(figsize=(8, 4.4))
    courbe_famille(ax, t, "vide", agg="mean")
    ax.set_ylim(0, 1)
    ax.yaxis.set_major_formatter(plt.matplotlib.ticker.PercentFormatter(1))
    ax.set_xlabel("année")
    ax.set_title("Part de cellules vides dans les tableaux (pages avec ≥ 10 cellules)", loc="left")
    fig.tight_layout()
    fig.savefig(OUT / "02b_chandra_cellules_vides.png", dpi=150)
    plt.close(fig)

    # 3. Variance inter-pages : distance moyenne entre pages consécutives d'un même document
    V = [k for k in c if k.startswith("g_")]
    rows = []
    for (f, ds, an, doc), g in c.groupby(["famille", "dataset", "annee", "doc"]):
        if len(g) < 4:
            continue
        m = g[V].to_numpy()
        m = m / np.clip(m.sum(1, keepdims=True), 1e-9, None)
        dist = np.abs(np.diff(m, axis=0)).sum(1).mean() / 2  # 0 = pages identiques, 1 = rien en commun
        rows.append((f, ds, an, dist, np.std(np.log1p(g["n_blocs"]))))
    v = pd.DataFrame(rows, columns=["famille", "dataset", "annee", "dist", "sd_blocs"])
    fig, ax = plt.subplots(figsize=(11, 4.6))
    for f in familles(v):
        g = v[v.famille == f]
        ax.scatter(g.annee, g.dist, s=16, color=COUL[f], alpha=0.55, lw=0, label=NOMS[f])
    ax.set_ylim(-0.02, 1)
    ax.set_xlabel("année du document")
    ax.set_ylabel("dissemblance entre pages voisines")
    ax.set_title("Variance inter-pages : un document structuré se répète d'une page à l'autre (0 = pages identiques)",
                 loc="left")
    ax.legend(loc="upper left", markerscale=1.6, fontsize=9, ncol=len(familles(v)))
    fig.tight_layout()
    fig.savefig(OUT / "03_chandra_variance_interpages.png", dpi=150)
    plt.close(fig)
    v.to_csv(ICI / "data" / "variance_interpages_chandra.csv", index=False)

    # 4. Par dataset (pour voir la confusion dataset/période) : part tableau+formulaire
    fig, ax = plt.subplots(figsize=(11, 6))
    st = c.groupby(["famille", "dataset"]).agg(a0=("annee", "min"), a1=("annee", "max"), t=("tableau_form", "mean"),
                                                n=("uuid", "size")).reset_index()
    st = st.sort_values(["famille", "a0"])
    for i, r in enumerate(st.itertuples()):
        ax.plot([r.a0, r.a1], [i, i], color=COUL[r.famille], lw=5, solid_capstyle="round")
        ax.scatter([r.a0, r.a1], [i, i], color=COUL[r.famille], s=30, zorder=3)
        ax.annotate(f"{r.dataset}  ({r.t:.0%} tableau/form., {r.n} p.)", (r.a1, i), xytext=(8, 0),
                    textcoords="offset points", va="center", fontsize=8, color=ENCRE2)
    ax.set_yticks([])
    ax.invert_yaxis()
    ax.set_xlabel("années couvertes")
    ax.set_xlim(st.a0.min() - 10, st.a1.max() + 120)
    ax.set_title("Couverture temporelle des datasets (couleur = famille) et part moyenne de tableau/formulaire",
                 loc="left")
    for f in familles(st):
        ax.plot([], [], color=COUL[f], lw=5, label=NOMS[f])
    ax.legend(loc="lower left", fontsize=9)
    fig.tight_layout()
    fig.savefig(OUT / "04_datasets_couverture.png", dpi=150)
    plt.close(fig)

# ---------- PERO ----------
p = charger("feat_pero.csv")
if p is not None:
    p = p[p.n_lignes > 0]
    fig, axs = plt.subplots(2, 2, figsize=(12, 8.4))
    for ax, (col, titre, agg) in zip(axs.flat, [
        ("taquets", "Taquets d'alignement (débuts de ligne partagés par ≥ 3 lignes)", "median"),
        ("rangs", "Lignes qui partagent leur rangée avec une autre (cellules)", "mean"),
        ("cv_larg", "Irrégularité de la largeur des lignes (CV)", "median"),
        ("conf", "Confiance PERO (≈ imprimé si > 0,9 ; manuscrit ≈ 0,5–0,7)", "mean")]):
        courbe_famille(ax, p, col, agg=agg)
        ax.set_title(titre, loc="left", fontsize=10)
        ax.set_xlabel("année")
    fig.suptitle(f"Géométrie des lignes PERO, par tranche de {PAS} ans", x=0.01, ha="left", fontweight="bold")
    fig.tight_layout()
    fig.savefig(OUT / "05_pero_geometrie.png", dpi=150)
    plt.close(fig)

    # 6. Un point par dataset : imprimé/manuscrit (confiance PERO) vs alignement en colonnes
    g = p.groupby(["famille", "dataset"]).agg(conf=("conf", "mean"), taquets=("taquets", "mean"),
                                             rangs=("rangs", "mean"), n=("uuid", "size")).reset_index()
    fig, ax = plt.subplots(figsize=(10, 6.5))
    for f in familles(g):
        h = g[g.famille == f]
        ax.scatter(h.conf, h.taquets, s=np.sqrt(h.n) * 3, color=COUL[f], edgecolor=FOND, lw=1.5, label=NOMS[f], zorder=3)
        for r in h.itertuples():
            ax.annotate(r.dataset, (r.conf, r.taquets), xytext=(6, 3), textcoords="offset points", fontsize=7.5,
                        color=ENCRE2)
    ax.set_xlabel("confiance PERO moyenne (manuscrit ← → imprimé)")
    ax.set_ylabel("taquets d'alignement (moyenne par page)")
    ax.set_title("Un point par dataset (taille = nb de pages) : main et presse vs alignement en colonnes", loc="left")
    ax.legend(loc="upper left", fontsize=9, markerscale=0.6)
    fig.tight_layout()
    fig.savefig(OUT / "06_pero_conf_vs_taquets.png", dpi=150)
    plt.close(fig)
print(sorted(x.name for x in OUT.glob("*.png")))
