"""Paramètres de carottage des datasets de Mathieu (source unique : scrapers ET colonnes du xlsx).

debut/fin/pas -> carottes ; fenetre = ±ans autour de l'année de la carotte ; k docs × m pages par carotte ;
X = images visées (plafonné par ce qui existe). k/m à None = on prend tout.
"""
P = {}


def d(slug, famille, cle, annees, debut, fin, pas, fenetre, k, m, X, machine, rem):
    P[slug] = dict(slug=slug, famille=famille, cle=cle, annees=annees, debut=debut, fin=fin, pas=pas,
                   fenetre=fenetre, k=k, m=m, X=X, machine=machine, rem=rem)


R, D, PV, A = "fisc_roles", "fisc_declarations", "PV_actes", "annuaires_catalogues"
# --- rôles ---
d("se_mantalslangder", R, "Mantalslängder", "1645 → 1815", 1645, 1815, 10, 5, 8, 10, 1440, "rog",
  "Doc = 1 volume (län × année) tiré au hasard via l'API data.riksarkivet.se.")
d("brookline_tax_lists", R, "Tax lists de Brookline", "1746 → 1856", 1746, 1856, None, None, None, None, 148, "rog",
  "Tout le corpus (148 images) ; carotte = item.")
d("ontario_assessment_rolls", R, "Assessment rolls de l'Ontario", "1845 → 1945", 1845, 1945, 10, 5, 9, 11, 990, "rog",
  "Peel + Belleville mélangés ; doc = 1 rôle (canton × année).")
d("wayland_valuation_lists", R, "Valuation lists de la ville de Wayland", "1827 → 1977", 1827, 1977, 5, 2, 5, 12, 1240, "rog",
  "1 liste par an : carotte = fenêtre ±2 ans. Wayland exclu de la ligne « villes du Massachusetts ».")
d("se_taxeringslangder", R, "Taxeringslängder", "1760 → 1910", 1760, 1910, 10, 5, 3, 10, 480, "rog",
  "Disponibilité à vérifier : trous probables 1770-1860. Volumes pluriannuels.")
d("massachusetts_valuation_lists", R, "Valuation lists et assessors", "1800 → 1940", 1800, 1940, 10, 5, 7, 15, 1050, "rog",
  "Doc = 1 volume d'une ville (hors Wayland). Peu de volumes avant 1850.")
# --- déclarations ---
d("irs_1040", D, "IRS – Prior-Year Forms", "1917 → 2026", 1917, 2026, 1, 0, None, None, 1500, "rog",
  "f1040 + annexes (A, B, C, D…) de chaque millésime, rastérisés à 200 dpi ; pas les instructions. 1913/1916 = recréations, exclus.")
d("steuerakten_bw", D, "Steuerakten jüdischer", "1915 → 1975", 1915, 1975, 5, 2, None, None, 1500, "rog",
  "≈ 150 dossiers entiers (≈ 10 vues), stratifiés par date ; surtout 1920-1940. Images 1000 px (microfilm). ⚠️ Précaution éthique (déportés).")
d("newark_eagles_tax", D, "Newark Eagles", "1938 → 1943", 1938, 1943, 1, 0, None, None, 70, "rog", "Tout.")
d("formulaires_1913_1919", D, "Formulaires-types d'époque", "1913 → 1919", 1913, 1919, None, None, None, None, 32, "rog", "Tout.")
d("huber_tax", D, "Papiers de Walter L.", "1940 → 1984", 1940, 1984, None, None, None, None, 210, "rog",
  "Tout, lot taxe foncière/hypothèques compris.")
d("impots_2042", D, "impots.gouv.fr", "2005 → 2026", 2005, 2026, 1, 0, None, None, 800, "rog",
  "2024-2026 en direct + millésimes antérieurs via la Wayback Machine (si le CDX répond). Seule série française.")
d("leipzig_steuererklarung", D, "Stadtgeschichtliches Museum Leipzig", "1848 → 1849", 1848, 1849, None, None, None, None, 4, "rog",
  "2 feuilles recto-verso.")
d("nist_sd2_1040", D, "NIST Special Database 2", "1988", 1988, 1988, None, None, 160, None, 1000, "rog",
  "160 soumissions entières (≈ 6 p.) tirées au hasard dans le ZIP de 940 Mo.")
d("irs_990", D, "IRS Form 990", "2002 → 2024", 2002, 2024, 2, 1, 17, 10, 2040, "imac",
  "API ProPublica limitée en débit (d'où imac). 10 premières pages de chaque déclaration.")
d("indian_itr", D, "Indian Income Tax Returns", "XXIe s.", None, None, None, None, None, None, 400, "rog",
  "Synthétique : tout (100 Digital + 100 Scanned, 2 p. chacun = 400 p. max).")
# --- PV / actes ---
d("lectaurep_bronod", PV, "LECTAUREP – Répertoire de Maître Louis Bronod", "1742 → 1745", 1742, 1745, None, None, None, None, 100, "rog",
  "Tout : 100 doubles pages, git clone. Vérité terrain incluse.")
d("lectaurep_repertoires", PV, "LECTAUREP – Notaires de Paris", "1830 → 1939", 1830, 1939, None, None, None, None, 218, "rog",
  "Tout (5 lots). Vérité terrain incluse.")
d("minutier_repertoires", PV, "Minutier central (AN), Répertoires de l'étude IV", "1610 → 1930", 1610, 1930, 10, 5, 4, 10, 1320, "imac",
  "ABANDONNÉ le 01/11 (robots.txt AN) : remplacé par les 3 jeux ci-dessous.")
d("formulaires_notariat", PV, "Formulaires et manuels imprimés du notariat", "1618 → 1896", 1618, 1896, None, None, 1, 120, 960, "rog",
  "8 volumes IA (Bredin 1618 → Manuel 1896) ; chaque volume = 1 doc, 3 séries de 40 p. consécutives (une par tiers).")
d("ohg_girona", PV, "Oficio de Hipotecas de Girona", "1769", 1769, 1769, None, None, None, None, 480, "rog",
  "Tout : archive Zenodo de 15,5 Go (TIFF ≈ 32 Mo) lue une fois ; doc = dossier bNNN.")
d("testaments_poilus", PV, "Testaments de Poilus", "1914 → 1918", 1914, 1918, None, None, None, None, 902, "rog",
  "Tout : 542 testaments, 902 vues IIIF (huma-num) ; doc = 1 testament.")
# --- inventaires après décès (feuille séparée, 01/11) ---
IAD = "inventaires_apres_deces"
d("se_bouppteckningar", IAD, "Riksarkivet (Suède) : bouppteckningar", "1680 → 1890", 1680, 1890, 10, 5, 10, 10, 1100, "rog",
  "Séries F II des tribunaux, IIIF domaine public. Doc = 1 volume couvrant la carotte ; 10 vues à la position de l'année.")
d("kalix_bouppteckningar", IAD, "Bouppteckningar privées de la vallée du Kalix", "1830 → 1933", 1830, 1933, None, None, None, None, 103, "rog",
  "Tout (8 documents IA). Charnière : colonnes pré-imprimées en 1921, tapuscrit en 1933.")
d("us_probate_forms", IAD, "Formulaires imprimés de probate américains", "1830 → 1920", 1830, 1920, 10, 5, 2, 15, 300, "rog",
  "2 recueils IA par décennie ; 15 p. à partir de la section Inventory/Appraisement (index OCR d'IA), sinon au hasard.")
# --- annuaires ---
d("soduco_paris", A, "Annuaires du commerce de Paris (SoDUCo)", "1790 → 1910", 1790, 1910, 5, 2, 6, 10, 1500, "imac",
  "Gallica via openapi.bnf.fr (≈ 4 img/min → ≈ 6 h). Vues de listes seulement (inventaire Nakala).")
d("leicester_directories", A, "Historical Directories of England", "1760 → 1910", 1760, 1910, 10, 5, 6, 10, 960, "rog",
  "IIIF ContentDM, ≈ 3000 px.")
d("nyc_directories", A, "New York City Directories", "1825 → 1920", 1825, 1920, 5, 2, 2, 25, 1000, "imac",
  "NYC (S3, 1849-1923) + Brooklyn (IA, 1822-) ; PDF de 0,25 à 3,8 Go → imac (/data).")
d("almanach_royal", A, "Almanach royal", "1730 → 1790", 1730, 1790, 5, 2, 3, 32, 975, "rog",
  "36 volumes IA ; carotte = fenêtre de 5 ans.")
d("annuaires_cinema", A, "Annuaires professionnels du cinéma", "1917 → 1957", 1917, 1957, 5, 2, 3, 37, 1000, "imac",
  "Gallica via openapi.bnf.fr (≈ 4 img/min → ≈ 4 h).")
d("congressional_directory", A, "Congressional Directory", "1869 → 2019", 1869, 2019, 10, 5, 2, 30, 960, "rog",
  "Clé api.data.gov gratuite ; PDF entiers.")

# --- passe 2 (01/11 : Chandra va plus vite que prévu, cible ≈ 40 000 images côté Mathieu) ---
# Second tirage indépendant (autre graine) sur des carottes décalées d'un demi-pas, avec plus de pages par doc.
# Un doc déjà tiré peut revenir (autres pages, même dossier docNN) ; les pages déjà faites sont sautées (même uuid).
# python run.py <slug> --passe 2
P2 = {}


def d2(slug, **kw):
    P2[slug] = kw


d2("se_mantalslangder", debut=1650, fin=1810, m=20)
d2("ontario_assessment_rolls", debut=1850, fin=1940, m=20)
d2("massachusetts_valuation_lists", debut=1805, fin=1935, m=20)
d2("wayland_valuation_lists", debut=1829, fin=1974)
d2("se_taxeringslangder", debut=1765, fin=1905, X=600)
d2("irs_1040", X=3000, graine="irs_1040-2027")      # même tirage, plafond relevé : surensemble de la passe 1
d2("nist_sd2_1040", k=250)
d2("soduco_paris", debut=1792, fin=1907, m=15)
d2("annuaires_cinema", debut=1919, fin=1954)
d2("leicester_directories", debut=1765, fin=1905, X=1400)
d2("nyc_directories", debut=1827, fin=1917, m=40)
d2("almanach_royal", debut=1732, fin=1787, m=40)
d2("congressional_directory", debut=1874, fin=2014, k=3, m=40)


def passe(slug, n):
    """Applique la passe n à P[slug] et renvoie la graine du tirage."""
    if n == 1:
        return f"{slug}-2027"
    P[slug].update({k: v for k, v in P2[slug].items() if k != "graine"})
    return P2[slug].get("graine", f"{slug}-2027-p{n}")

# colonne « manuscrit/imprimé » du xlsx (01/11) : tout ce qui n'est pas « imprimé » passe aussi par Kraken et HTRflow
NON_IMPRIME = {"se_mantalslangder", "brookline_tax_lists", "ontario_assessment_rolls", "wayland_valuation_lists",
               "se_taxeringslangder", "massachusetts_valuation_lists", "steuerakten_bw", "newark_eagles_tax", "huber_tax",
               "leipzig_steuererklarung", "nist_sd2_1040", "lectaurep_bronod", "lectaurep_repertoires",
               "minutier_repertoires", "ohg_girona", "testaments_poilus", "se_bouppteckningar", "kalix_bouppteckningar"}


def ncarottes(p):
    if p["pas"] is None or p["debut"] is None:
        return "—"
    return len(range(p["debut"], p["fin"] + 1, p["pas"]))


def docs_pages(p):
    if p["k"] is None and p["m"] is None:
        return "tout"
    return f'{p["k"] or "?"} docs × {p["m"] or "toutes les"} p.'


if __name__ == "__main__":
    tot = {}
    for p in P.values():
        tot[p["famille"]] = tot.get(p["famille"], 0) + p["X"]
    print(tot, sum(tot.values()))
