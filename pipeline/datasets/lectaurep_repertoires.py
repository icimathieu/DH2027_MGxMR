"""LECTAUREP répertoires : les 218 pages des 5 lots HTR-United (commit figé) ; carotte = 1re année du lot (README)."""
from plan import P
from datasets.lectaurep_bronod import jpgs

DATASET = "lectaurep_repertoires"
FAMILLE = P[DATASET]["famille"]
REPO, SHA = "HTR-United/lectaurep-repertoires", "a7f3165fa8c48751a5b0b8b2c46de6ad3cbbc1d0"
LOTS = {"lectaurep-riant-4": (1830, "Riant, 07/1830"), "lectaurep-dufour-1": (1850, "Dufour, 05/1850-04/1851"),
        "lectaurep-random-set-1": (1903, "mains diverses, 07/1903-03/1939"),
        "lectaurep-rigault-6": (1907, "Rigault, 05/1907-05/1908"),
        "lectaurep-random-set-2": (1908, "mains diverses, 07/1908-07/1935")}


def plan(rng):
    fs = jpgs(REPO, SHA)
    docs = []
    for lot, (annee, cote) in LOTS.items():
        pages = [{"url": f"https://raw.githubusercontent.com/{REPO}/{SHA}/{f}"} for f in fs if f.split("/")[1] == lot]
        docs.append({"annee": annee, "doc_id": lot, "cote": cote, "source_url": f"https://github.com/{REPO}/tree/{SHA}/data/{lot}",
                     "pages": pages})
    return docs
