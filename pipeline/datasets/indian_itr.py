"""Indian ITR (synthétique, AgamiAI) : tous les PDF Digital + Scanned (révision figée) ; carotte = année de dépôt (JSON)."""
import json
import re

import common
from plan import P

DATASET = "indian_itr"
FAMILLE = P[DATASET]["famille"]
REPO, SHA = "AgamiAI/Indian-Income-Tax-Returns", "5a24f1ef753fa6ae29b28afd7919ebddc5fd4c23"
BASE = f"https://huggingface.co/datasets/{REPO}/resolve/{SHA}/"
common.DELAY["huggingface.co"] = 0.2


def plan(rng):
    meta = common.ROOT / "_src" / DATASET / "meta.json"
    if not meta.exists():
        files = common.get(f"https://huggingface.co/api/datasets/{REPO}/revision/{SHA}").json()["siblings"]
        m = {}
        for f in sorted(x["rfilename"] for x in files if x["rfilename"].endswith(".pdf")):
            j = common.get(BASE + f[:-4] + ".json").json()
            m[f] = {"annee": int(re.search(r"\d{4}$", j["filing_date"]).group()), "n": common.pdf_npages(BASE + f),
                    "cote": f'{j["form"]} {j["entity"]}, AY {j["assessment_year"]}'}
        meta.parent.mkdir(parents=True, exist_ok=True)
        meta.write_text(json.dumps(m, indent=0))
    docs = []
    for f, x in json.loads(meta.read_text()).items():
        dpi = 72 if "_Scanned/" in f else 200  # scans = JPEG 2481×3508 posés sur une page de 2481 pt : 72 dpi = résolution native
        docs.append({"annee": x["annee"], "doc_id": f.split("Return_")[1][:-4], "cote": x["cote"],
                     "source_url": f"https://huggingface.co/datasets/{REPO}/blob/{SHA}/{f}",
                     "pages": [{"pdf": BASE + f, "index": i, "dpi": dpi} for i in range(x["n"])]})
    return sorted(docs, key=lambda d: (d["annee"], d["doc_id"]))
