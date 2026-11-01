import csv
import re

from plan import P
from datasets import _bnf

DATASET = "soduco_paris"
FAMILLE = P[DATASET]["famille"]
DOI = "10.34847/nkl.98eem49t"


def plan(rng):
    """Doc = 1 annuaire (code_ouvrage) ; vues prises dans ses listes Gallica (inventaire Nakala, vue ark = vue pdf + diff)."""
    with open(_bnf.nakala(DATASET, DOI, "directories_sources.csv"), newline="") as f:
        rows = list(csv.DictReader(f))
    by = {}
    for r in rows:
        m = re.search(r"gallica\.bnf\.fr/ark:/12148/(\w+)", r["lien_ouvrage_en_ligne"])
        if not m:
            continue
        diff = int(r["diff_vuepdf_vueark"]) if r["diff_vuepdf_vueark"] != "NULL" else 0
        c = by.setdefault(r["code_ouvrage"], {"annee": int(r["liste_annee"]), "doc_id": r["code_ouvrage"],
                                             "cote": r["titre_ouvrage"], "segs": [], "liste": True})
        c["segs"].append((m.group(1), int(r["npage_pdf_d"]) + diff, int(r["npage_pdf_f"]) + diff))
    for c in by.values():
        c["segs"] = _bnf.merge(c["segs"])
    return _bnf.carotter(rng, sorted(by.values(), key=lambda c: c["doc_id"]), P[DATASET])
