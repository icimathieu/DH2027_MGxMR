"""Constantes communes aux figures (palette, familles, style matplotlib)."""
from pathlib import Path

import matplotlib.pyplot as plt

ICI = Path(__file__).parent
OUT = ICI.parent / "viz"
OUT.mkdir(exist_ok=True)
PAS = 25  # années par tranche

FOND, ENCRE, ENCRE2, GRILLE = "#fcfcfb", "#0b0b0b", "#52514e", "#e4e3df"
SERIES = ["#2a78d6", "#eb6834", "#1baf7a", "#eda100", "#e87ba4", "#008300", "#6250d6", "#e34948"]
FAMILLES = ["PV_actes", "annuaires_catalogues", "fisc_declarations", "fisc_roles", "inventaires_apres_deces"]
NOMS = {"PV_actes": "PV / actes", "annuaires_catalogues": "Annuaires", "fisc_declarations": "Déclarations fiscales",
        "fisc_roles": "Rôles fiscaux", "inventaires_apres_deces": "Inventaires après décès"}
COUL = dict(zip(FAMILLES, SERIES))

plt.rcParams.update({
    "figure.facecolor": FOND, "axes.facecolor": FOND, "savefig.facecolor": FOND, "font.size": 10,
    "text.color": ENCRE, "axes.labelcolor": ENCRE2, "xtick.color": ENCRE2, "ytick.color": ENCRE2,
    "axes.edgecolor": GRILLE, "axes.grid": True, "grid.color": GRILLE, "grid.linewidth": 0.6,
    "axes.spines.top": False, "axes.spines.right": False, "axes.titlesize": 11, "axes.titleweight": "bold",
    "legend.frameon": False,
})
