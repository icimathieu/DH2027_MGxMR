"""LECTAUREP Bronod : les 100 doubles pages du dépôt HTR-United (commit figé). Vérité terrain ALTO/PAGE laissée sur GitHub."""
import common
from plan import P

DATASET = "lectaurep_bronod"
FAMILLE = P[DATASET]["famille"]
REPO, SHA = "HTR-United/lectaurep-bronod", "1b4ac12dfb41634538b1e7149dd62fd04d5d6dd8"
common.DELAY["raw.githubusercontent.com"] = 0.5


def jpgs(repo, sha):
    t = common.get(f"https://api.github.com/repos/{repo}/git/trees/{sha}?recursive=1").json()
    return sorted(x["path"] for x in t["tree"] if x["path"].lower().endswith(".jpg") and x["path"].startswith("data/"))


def plan(rng):
    pages = [{"url": f"https://raw.githubusercontent.com/{REPO}/{SHA}/{f}"} for f in jpgs(REPO, SHA)]
    return [{"annee": P[DATASET]["debut"], "doc_id": "bronod1", "cote": "Répertoire de Me Louis Bronod (AN, Minutier central), 1742-1745",
             "source_url": f"https://github.com/{REPO}", "pages": pages}]
