"""Variance entre datasets, entre documents d'un dataset et entre pages d'un même document, famille par famille.

Document = docNN (carotte de pages consécutives) ; doc_id = volume / numéro dont la carotte est tirée.
Entrées : data/feat_pero.csv, data/feat_chandra.csv, data/manifests/ ; sorties : ../viz/<famille>/*.png + ../viz/synthese_*.png

uv run --with pandas --with matplotlib python variance.py
"""
import glob
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from style import COUL, ENCRE2, FAMILLES, FOND, NOMS, OUT, SERIES

ICI = Path(__file__).parent
rng = np.random.default_rng(0)

man = pd.concat([pd.read_csv(f, dtype={"annee": str}) for f in glob.glob(str(ICI / "data/manifests/**/manifest.csv"), recursive=True)])
man = man[["uuid", "doc_id", "page"]]

p = pd.read_csv(ICI / "data/feat_pero.csv", dtype={"annee": str})
p = p[p.n_lignes > 0].copy()
p["log_lignes"] = np.log1p(p.n_lignes)
p["h_rel"] = p.h_med / p.H
p["log_regions"] = np.log1p(p.n_regions)
P_FEAT = {"log_lignes": "nb de lignes (log)", "taquets": "taquets d'alignement", "rangs": "lignes en rangée",
          "cv_larg": "irrégularité des largeurs", "couverture": "surface couverte", "h_rel": "hauteur de ligne",
          "conf": "confiance PERO", "log_regions": "nb de régions (log)"}

c = pd.read_csv(ICI / "data/feat_chandra.csv", dtype={"annee": str})
c = c[c.boucle == 0]   # sorties tronquées ou en boucle (feat_chandra.py) : hors figures
c["Texte"] = c["aire_Text"]
c["Liste"] = c["aire_List-Group"]
c["Tableau"] = c["aire_Table"] + c["aire_Table-Of-Contents"]
c["Formulaire"] = c["aire_Form"]
c["Titres"] = c["aire_Section-Header"] + c["aire_Page-Header"] + c["aire_Page-Footer"]
c["log_blocs"] = np.log1p(c.n_blocs)
c["log_cellules"] = np.log1p(c.n_td)
c["cell_vides"] = np.where(c.n_td > 0, c.n_td_vide / c.n_td.clip(lower=1), 0)
c["log_car"] = np.log1p(c.n_car)
C_FEAT = {"Texte": "surface texte", "Liste": "surface liste", "Tableau": "surface tableau", "Formulaire": "surface formulaire",
          "Titres": "surface titres", "log_blocs": "nb de blocs (log)", "log_cellules": "nb de cellules (log)",
          "cell_vides": "part de cellules vides", "log_car": "nb de caractères (log)"}

KEYS = ["famille", "dataset", "annee", "doc", "uuid"]


def rang(df):
    """Rang de la page dans son document (0 = première page de la carotte), d'après le n° de page du manifest."""
    df = df.merge(man, on="uuid", how="left")
    df["rang"] = df.groupby(["dataset", "annee", "doc"])["page"].rank(method="first").fillna(0).astype(int) - 1
    return df


P = rang(p[KEYS + list(P_FEAT)])
C = rang(c[KEYS + list(C_FEAT)])


def z(df, feats):
    """Standardise chaque caractéristique sur tout le corpus (distances comparables entre familles)."""
    out = df.copy()
    for f in feats:
        s = out[f].std()
        out[f] = (out[f] - out[f].mean()) / (s if s else 1)
    return out


def decomposition(df, feats):
    """Somme des carrés emboîtée : entre datasets / entre documents (même dataset) / entre pages (même document)."""
    res = {}
    for f in feats:
        x = df[f]
        tot = ((x - x.mean()) ** 2).sum()
        m_ds = df.groupby("dataset")[f].transform("mean")
        m_doc = df.groupby(["dataset", "annee", "doc"])[f].transform("mean")
        res[f] = [((m_ds - x.mean()) ** 2).sum() / tot, ((m_doc - m_ds) ** 2).sum() / tot, ((x - m_doc) ** 2).sum() / tot]
    return pd.DataFrame(res, index=["entre datasets", "entre documents", "entre pages d'un document"]).T


def distances(df, feats, n=3000):
    """Distance euclidienne moyenne (caractéristiques standardisées) entre paires de pages, à 4 niveaux."""
    X = df[feats].to_numpy()
    ds, doc = df.dataset.to_numpy(), (df.dataset + "|" + df.annee + "|" + df.doc).to_numpy()
    an, rg = df.annee.to_numpy(), df.rang.to_numpy()
    rows = []
    for d in sorted(set(ds)):
        idx = np.flatnonzero(ds == d)
        autres = np.flatnonzero(ds != d)
        i, j = rng.choice(idx, n * 8), rng.choice(idx, n * 8)
        ok = i != j
        meme_doc = ok & (doc[i] == doc[j])
        meme_an = ok & (doc[i] != doc[j]) & (an[i] == an[j])
        autre_an = ok & (an[i] != an[j])
        meme_rang = ok & (doc[i] != doc[j]) & (rg[i] == rg[j])
        # même document : tirer dans chaque document pour ne pas dépendre de la taille des carottes
        intra = []
        for _, g in pd.Series(idx).groupby(doc[idx]):
            g = g.to_numpy()
            if len(g) >= 2:
                a, b = rng.choice(g, 30), rng.choice(g, 30)
                k = a != b
                intra.append(np.linalg.norm(X[a[k]] - X[b[k]], axis=1).mean() if k.any() else np.nan)
        dist = lambda m: np.linalg.norm(X[i[m]] - X[j[m]], axis=1).mean() if m.sum() >= 20 else np.nan
        k = rng.choice(autres, n) if len(autres) else []
        rows.append(dict(dataset=d, n_pages=len(idx), n_docs=len(set(doc[idx])),
                         meme_doc=np.nanmean(intra) if intra else np.nan, meme_annee=dist(meme_an),
                         autre_annee=dist(autre_an), meme_rang=dist(meme_rang),
                         autres_datasets=np.linalg.norm(X[rng.choice(idx, n)] - X[k], axis=1).mean() if len(k) else np.nan))
    return pd.DataFrame(rows)


NIVEAUX = [("meme_doc", "pages d'un même document", SERIES[0]), ("meme_rang", "même n° de page, autre document", SERIES[6]),
           ("meme_annee", "documents différents, même année", SERIES[2]),
           ("autre_annee", "documents d'années différentes", SERIES[1]), ("autres_datasets", "autres datasets de la famille", "#a8a7a1")]


def fig_distances(ax, d, titre):
    d = d.sort_values("dataset", ascending=False).reset_index(drop=True)
    for i, r in d.iterrows():
        vals = [r[k] for k, _, _ in NIVEAUX if not np.isnan(r[k])]
        ax.plot([min(vals), max(vals)], [i, i], color="#d6d5d0", lw=1.2, zorder=1)
        for k, lab, col in NIVEAUX:
            if not np.isnan(r[k]):
                ax.scatter(r[k], i, s=46, color=col, edgecolor=FOND, lw=1.5, zorder=3)
    ax.set_yticks(range(len(d)), [f"{r.dataset}  ({r.n_docs} doc., {r.n_pages} p.)" for r in d.itertuples()], fontsize=8.5)
    for _, lab, col in NIVEAUX:
        ax.scatter([], [], s=46, color=col, label=lab)
    ax.set_xlabel("distance moyenne entre deux pages (z-scores)")
    ax.set_title(titre, loc="left", fontsize=10)
    ax.grid(axis="y", visible=False)


def fig_decomp(ax, dec, noms, titre):
    dec = dec.iloc[::-1]
    gauche = np.zeros(len(dec))
    for col, coul in zip(dec.columns, [SERIES[1], SERIES[2], SERIES[0]]):
        ax.barh(range(len(dec)), dec[col], left=gauche, color=coul, edgecolor=FOND, lw=1.5, height=0.72, label=col)
        for y, (g, v) in enumerate(zip(gauche, dec[col])):
            if v > 0.08:
                ax.text(g + v / 2, y, f"{v:.0%}", ha="center", va="center", fontsize=7.5, color="white")
        gauche += dec[col].values
    ax.set_yticks(range(len(dec)), [noms[f] for f in dec.index], fontsize=8.5)
    ax.set_xlim(0, 1)
    ax.xaxis.set_major_formatter(plt.matplotlib.ticker.PercentFormatter(1))
    ax.set_title(titre, loc="left", fontsize=10)
    ax.grid(visible=False)


def fig_profils(df, feats, noms, fam, fichier, titre):
    """Distribution de chaque caractéristique (non standardisée) par dataset : médiane + intervalle 25-75 %."""
    k = len(feats)
    ncol = 3
    fig, axs = plt.subplots(-(-k // ncol), ncol, figsize=(13, 2.1 + 0.32 * df.dataset.nunique() * -(-k // ncol)),
                            sharey=True)
    dss = sorted(df.dataset.unique(), reverse=True)
    for ax, f in zip(axs.flat, feats):
        for y, d in enumerate(dss):
            v = df.loc[df.dataset == d, f].dropna()
            q1, q2, q3 = v.quantile([0.25, 0.5, 0.75])
            ax.plot([v.quantile(0.1), v.quantile(0.9)], [y, y], color="#d6d5d0", lw=1.2)
            ax.plot([q1, q3], [y, y], color=COUL[fam], lw=4.5, solid_capstyle="round")
            ax.scatter(q2, y, s=26, color=FOND, edgecolor=COUL[fam], lw=1.6, zorder=3)
        ax.set_yticks(range(len(dss)), dss, fontsize=8)
        ax.set_title(noms[f], loc="left", fontsize=9.5)
        ax.grid(axis="y", visible=False)
    for ax in list(axs.flat)[k:]:
        ax.set_visible(False)
    fig.suptitle(titre + "  (point = médiane, trait épais = 25–75 %, trait fin = 10–90 %)", x=0.01, ha="left",
                 fontweight="bold", fontsize=11)
    fig.tight_layout()
    fig.savefig(fichier, dpi=150)
    plt.close(fig)


Pz, Cz = z(P, list(P_FEAT)), z(C, list(C_FEAT))
synth = []
for fam in FAMILLES:
    dossier = OUT / fam
    dossier.mkdir(exist_ok=True)
    pf, cf = P[P.famille == fam], C[C.famille == fam]
    pz, cz = Pz[Pz.famille == fam], Cz[Cz.famille == fam]

    fig_profils(pf, list(P_FEAT), P_FEAT, fam, dossier / "1_profils_pero.png", f"{NOMS[fam]} — géométrie PERO par dataset")
    if len(cf):
        fig_profils(cf, list(C_FEAT), C_FEAT, fam, dossier / "1_profils_chandra.png",
                    f"{NOMS[fam]} — mise en page Chandra par dataset")

    jeux = [("PERO (géométrie des lignes)", pz, P_FEAT)] + ([("Chandra (types de blocs)", cz, C_FEAT)] if len(cz) else [])
    fig, axs = plt.subplots(1, len(jeux), figsize=(6.6 * len(jeux), 0.5 + 0.42 * max(len(P_FEAT), len(C_FEAT))))
    axs = np.atleast_1d(axs)
    for ax, (nom, d, feats) in zip(axs, jeux):
        fig_decomp(ax, decomposition(d, list(feats)), feats, nom)
    axs[-1].legend(loc="upper left", bbox_to_anchor=(0, -0.08), ncol=3, fontsize=8.5)
    fig.suptitle(f"{NOMS[fam]} — d'où vient la variance de chaque caractéristique ?", x=0.01, ha="left", fontweight="bold")
    fig.tight_layout()
    fig.savefig(dossier / "2_decomposition_variance.png", dpi=150)
    plt.close(fig)

    fig, axs = plt.subplots(1, len(jeux), figsize=(7.2 * len(jeux), 1.6 + 0.42 * pf.dataset.nunique()))
    axs = np.atleast_1d(axs)
    for ax, (nom, d, feats) in zip(axs, jeux):
        dd = distances(d, list(feats))
        fig_distances(ax, dd, nom)
        dd["famille"], dd["jeu"] = fam, nom.split()[0]
        synth.append(dd)
    h, l = axs[0].get_legend_handles_labels()
    fig.legend(h, l, loc="lower center", ncol=3, fontsize=8.5)
    fig.suptitle(f"{NOMS[fam]} — deux pages se ressemblent-elles plus dans un même document ?", x=0.01, ha="left",
                 fontweight="bold")
    fig.tight_layout(rect=(0, 0.75 / (1.6 + 0.42 * pf.dataset.nunique()), 1, 1))
    fig.savefig(dossier / "3_distances_niveaux.png", dpi=150)
    plt.close(fig)

# Synthèse : rapport intra-document / inter-documents (même dataset), un point par dataset
s = pd.concat(synth)
s["ratio"] = s.meme_doc / s[["meme_annee", "autre_annee"]].mean(axis=1)
s.to_csv(ICI / "data/distances_niveaux.csv", index=False)
for jeu in ["PERO", "Chandra"]:
    d = s[(s.jeu == jeu) & s.ratio.notna()].sort_values(["famille", "ratio"])
    fig, ax = plt.subplots(figsize=(9, 0.8 + 0.27 * len(d)))
    y = 0
    ticks = []
    for fam in FAMILLES:
        g = d[d.famille == fam]
        for r in g.itertuples():
            ax.scatter(r.ratio, y, s=40, color=COUL[fam], edgecolor=FOND, lw=1.5, zorder=3,
                       label=NOMS[fam] if r.Index == g.index[0] else None)
            ticks.append((y, r.dataset))
            y += 1
        y += 0.6
    ax.axvline(1, color=ENCRE2, lw=0.8, ls="--")
    ax.set_yticks([t[0] for t in ticks], [t[1] for t in ticks], fontsize=8)
    ax.invert_yaxis()
    ax.set_xlim(0, max(1.15, d.ratio.max() + 0.05))
    ax.set_xlabel("distance entre pages d'un même document ÷ distance entre documents du dataset")
    ax.set_title(f"{jeu} — ressemblance des pages d'un même document\n< 1 : chaque document a sa mise en page\n"
                 "≈ 1 : les pages varient autant dedans qu'entre documents", loc="left", fontsize=9.5)
    ax.grid(axis="y", visible=False)
    ax.legend(loc="lower right", fontsize=8.5)
    fig.tight_layout()
    fig.savefig(OUT / f"synthese_intra_vs_inter_{jeu.lower()}.png", dpi=150)
    plt.close(fig)
print(sorted(str(x.relative_to(OUT)) for x in OUT.rglob("*.png")))
