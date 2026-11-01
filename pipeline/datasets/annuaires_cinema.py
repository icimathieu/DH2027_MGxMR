import csv
import re

from plan import P
from datasets import _bnf

DATASET = "annuaires_cinema"
FAMILLE = P[DATASET]["famille"]
DOI = "10.34847/nkl.754ass90"
# 403 sur openapi.bnf.fr (accès réservé, testé le 31/10/2026) : Bellefaye 1956-1959
RESERVES = {"bpt6k906569h", "bd6t549541176", "bd6t54954118m", "bd6t549541191", "bd6t54954120p"}


def plan(rng):
    """Doc = 1 volume Gallica. Vues de listes d'après summary.csv (Nakala) ; volumes sans liste extraite
    (README) seulement en appoint, dans la moitié centrale du volume."""
    readme = _bnf.nakala(DATASET, DOI, "README.md").read_text(encoding="utf-8")
    vols = {ark: (int(an), int(n), rep) for an, n, ark, rep in
            re.findall(r"^\|[^|]+\| (\d{4})\S* \| (\d+) \| \[(\w+)\]\([^)]*\) \| (\S+) \|", readme, re.M)}
    with open(_bnf.nakala(DATASET, DOI, "summary.csv"), newline="", encoding="utf-8-sig") as f:
        rows = list(csv.DictReader(f))
    by = {}
    for r in rows:
        ark = r["manifest_ark"]
        c = by.setdefault(ark, {"annee": int(re.search(r"\d{4}", r["directory"]).group()), "doc_id": ark,
                                "cote": r["directory"], "segs": [], "liste": True})
        c["segs"].append((ark, int(r["first_canvas_folio_num"]), int(r["last_canvas_folio_num"])))
    for c in by.values():
        c["segs"] = _bnf.merge(c["segs"])
    for ark, (an, n, rep) in vols.items():
        if ark not in by and ark not in RESERVES:
            by[ark] = {"annee": an, "doc_id": ark, "cote": rep, "segs": [(ark, n // 4, 3 * n // 4)], "liste": False}
    for c in by.values():
        c["groupe"] = c["cote"].removesuffix("_alt")
    return _bnf.carotter(rng, sorted(by.values(), key=lambda c: c["doc_id"]), P[DATASET])
