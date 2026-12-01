"""Tableau commun par page : état des modèles + ponctuation (toutes sources) + mise en page (Chandra, D-FINE, PERO).

from explo import charger ; e = charger()
Entrées : ../data/infer/etat_pages.csv, ../data/xp/{ponct_*,feat_chandra,feat_dfine,feat_pero}.csv
Préfixes : c_ Chandra, p_ PERO, k_ Kraken, h_ HTRflow, g_ vérité terrain, m_ source de référence du jeu de données
(Chandra, sauf registres suédois : HTRflow) ; cl_ blocs Chandra, d_ D-FINE, pl_ géométrie PERO.
"""
from pathlib import Path

import numpy as np
import pandas as pd

RAC = Path(__file__).parent.parent
XP = RAC / "data" / "xp"
SUPPORT = {"se_mantalslangder": "R", "brookline_tax_lists": "R", "massachusetts_valuation_lists": "M>I",
           "ontario_assessment_rolls": "P", "se_taxeringslangder": "R>P", "wayland_valuation_lists": "M>I",
           "formulaires_1913_1919": "I", "huber_tax": "P", "impots_2042": "N", "indian_itr": "N", "irs_1040": "I>N",
           "newark_eagles_tax": "P", "nist_sd2_1040": "P", "formulaires_notariat": "I", "lectaurep_bronod": "R",
           "lectaurep_repertoires": "P", "ohg_girona": "R", "testaments_poilus": "M", "kalix_bouppteckningar": "M>P>T",
           "se_bouppteckningar": "M", "us_probate_forms": "I", "almanach_royal": "I", "annuaires_cinema": "I",
           "congressional_directory": "I>N", "ENPI": "I", "leicester_directories": "I", "nyc_directories": "I",
           "soduco_paris": "I", "JSFS": "I>N", "PHIL_TRANS": "I"}
# Données retenues pour les analyses (décision du 15/11, d'après le tableau d'accord) : second modèle utilisé à côté de Chandra.
# Les 9 autres jeux de données (registres suédois, Ontario, Brookline, inventaires après décès, Girona, Testaments de Poilus) sont écartés.
SECOND = {**{d: "pero" for d in ("massachusetts_valuation_lists", "formulaires_1913_1919", "huber_tax", "impots_2042", "indian_itr", "irs_1040",
                                 "newark_eagles_tax", "nist_sd2_1040", "formulaires_notariat", "almanach_royal", "annuaires_cinema",
                                 "congressional_directory", "ENPI", "leicester_directories", "nyc_directories", "soduco_paris", "JSFS", "PHIL_TRANS")},
          **{d: "kraken" for d in ("wayland_valuation_lists", "lectaurep_bronod", "lectaurep_repertoires")}}
# Formulaires 1040 recomposés par l'IRS en 2001-2003 (polices Arial / Times New Roman, resultats/ponctuation/irs_1040_pdf_sources.csv) :
# typographie non d'époque, pages écartées des analyses.
IRS_RECOMPOSES = {"f1040--1922", "f1040--1937", "f1040--1940", "f1040--1948", "f1040--1949", "f1040--1950", "f1040sc--1966"}
FAM_RETENUES = ["fisc_roles", "fisc_declarations", "PV_actes", "annuaires_catalogues", "articles_scientifiques"]
SUEDOIS = {"se_mantalslangder", "se_taxeringslangder", "se_bouppteckningar", "kalix_bouppteckningar"}
FAMILLES = ["fisc_roles", "fisc_declarations", "PV_actes", "inventaires_apres_deces", "annuaires_catalogues",
            "articles_scientifiques"]
NOMS = {"fisc_roles": "Rôles d'impôt", "fisc_declarations": "Déclarations fiscales", "PV_actes": "Actes notariés",
        "inventaires_apres_deces": "Inventaires après décès", "annuaires_catalogues": "Annuaires et catalogues",
        "articles_scientifiques": "Articles scientifiques"}
PONCT = ["virgule", "point", "pv", "dp", "excl_int", "parenth", "guillemets", "tiret"]
ROBUSTE = ["virgule", "point", "pv", "parenth"]   # signes sur lesquels Chandra et PERO s'accordent (accord.py)
SOURCES = {"chandra": "c_", "pero": "p_", "kraken": "k_", "htrflow": "h_", "gt": "g_"}
BASE = None


def _pref(d, p):
    return d.rename(columns={c: f"{p}{c}" for c in d.columns if c != "uuid"})


def derive(d, p):
    """Indicateurs dérivés des effectifs de feat_ponct.py (colonnes préfixées p)."""
    n = d[f"{p}n_car"].where(d[f"{p}n_car"] > 0)
    s = d[f"{p}n_seg"].where(d[f"{p}n_seg"] > 0)
    mots = d[f"{p}n_mots"].where(d[f"{p}n_mots"] > 0)
    new = {f"{p}dens": 100 * d[[f"{p}{k}" for k in PONCT]].sum(axis=1) / n,
           f"{p}dens_rob": 100 * d[[f"{p}{k}" for k in ROBUSTE]].sum(axis=1) / n}
    for k in PONCT + ["point_abrev", "point_final", "sep_num"]:
        new[f"{p}{k}_100"] = 100 * d[f"{p}{k}"] / n
    new[f"{p}fin_point_part"] = d[f"{p}fin_point"] / s
    new[f"{p}fin_sans_part"] = d[f"{p}fin_sans"] / s
    new[f"{p}seg_ponct_part"] = d[f"{p}ponct_seg"] / s
    new[f"{p}seg2_part"] = d[f"{p}seg_2signes"] / s
    new[f"{p}conduite_1000"] = 1000 * d[f"{p}n_conduite"] / n
    new[f"{p}blancs_1000"] = 1000 * d[f"{p}n_blancs"] / n
    new[f"{p}ditto_100m"] = 100 * (d[f"{p}ditto_signe"] + d[f"{p}ditto_mot"]) / mots
    new[f"{p}tab_part"] = d[f"{p}car_tab"] / n
    new[f"{p}chiffres_part"] = d[f"{p}n_chiffres"] / n
    new[f"{p}maj_part"] = d[f"{p}n_maj"] / d[f"{p}n_lettres"].where(d[f"{p}n_lettres"] > 0)
    new[f"{p}mots_seg"] = mots / s
    new[f"{p}sq_Hn"] = d[f"{p}sq_H"] / np.log2(s.clip(lower=2))
    return pd.DataFrame(new)


def charger():
    e = pd.read_csv(RAC / "data/infer/etat_pages.csv")
    e["annee"] = pd.to_numeric(e.annee, errors="coerce")
    e["support"] = e.dataset.map(SUPPORT)
    # NYC : deux sources mêlées par le carottage (Manhattan = NYPL, Brooklyn = BPL sur Internet Archive)
    e["jeu"] = np.where(e.dataset == "nyc_directories",
                        np.where(e.doc_id.astype(str).str.startswith("nypl_"), "nyc (Manhattan)", "nyc (Brooklyn)"), e.dataset)
    for nom, p in [*SOURCES.items(), ("feat_chandra", "cl_"), ("feat_dfine", "d_"), ("feat_pero", "pl_")]:
        f = XP / (f"ponct_{nom}.csv" if nom in SOURCES else f"{nom}.csv")
        if f.exists():
            d = pd.read_csv(f)
            d = d.drop(columns=[c for c in ("famille", "dataset", "annee", "doc", "W", "H") if c in d.columns])
            e = e.merge(_pref(d, p), on="uuid", how="left")
    e = pd.concat([e] + [derive(e, p) for p in SOURCES.values() if f"{p}n_car" in e], axis=1)
    e["chandra_ok"] = (e.chandra == "ok") & (e.c_n_car >= 50)
    # source de référence : Chandra (sorties non tronquées), HTRflow pour les registres suédois
    sue = e.dataset.isin(SUEDOIS)
    cols = [c[2:] for c in e.columns if c.startswith("c_") and f"h_{c[2:]}" in e]
    ref = {f"m_{c}": np.where(sue, e[f"h_{c}"], e[f"c_{c}"].where(e.chandra_ok)) for c in cols}
    e = pd.concat([e, pd.DataFrame(ref, index=e.index)], axis=1)
    e["m_ok"] = np.where(sue, e.h_n_car >= 50, e.chandra_ok)
    # l_ : lignes physiques du second modèle retenu (PERO pour l'imprimé, Kraken pour le manuscrit)
    kr = e.dataset.map(SECOND).eq("kraken")
    e = pd.concat([e, pd.DataFrame({f"l_{c}": np.where(kr, e[f"k_{c}"], e[f"p_{c}"]) for c in cols if f"k_{c}" in e}, index=e.index)], axis=1)
    e["retenu"] = e.dataset.isin(SECOND) & ~e.doc_id.isin(IRS_RECOMPOSES)
    e["pl_taquets_n"] = e.pl_taquets / np.sqrt(e.pl_n_lignes.clip(lower=1))
    e["cl_vides"] = np.where(e.cl_n_td > 0, e.cl_n_td_vide / e.cl_n_td.clip(lower=1), np.nan)
    e["cl_tab_aire"] = e[["cl_aire_Table", "cl_aire_Form", "cl_aire_Table-Of-Contents"]].sum(axis=1)
    return e.copy()


def par_doc(e, cols, filtre="chandra_ok", cle="dataset"):
    """Médiane par document (docNN) : l'unité d'échantillonnage, pour ne pas surpondérer les longues carottes."""
    d = e[e[filtre]] if filtre else e
    k = ["famille", "dataset", "annee", "doc"] + ([cle] if cle != "dataset" else [])
    return d.groupby(k, as_index=False)[cols].median()
