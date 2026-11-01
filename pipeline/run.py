"""python run.py <slug> [--plan] [--passe N] [--limit N] [--workers N]"""
import argparse
import importlib
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import common  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("slug")
ap.add_argument("--plan", action="store_true", help="affiche le plan sans rien télécharger")
ap.add_argument("--limit", type=int, default=0)
ap.add_argument("--workers", type=int, default=4)
ap.add_argument("--passe", type=int, default=1)
a = ap.parse_args()
mod = importlib.import_module(f"datasets.{a.slug}")
if a.plan:
    import random
    import uuid
    from plan import passe
    docs = mod.plan(random.Random(passe(mod.DATASET, a.passe)))
    done, _ = common.deja_faits(mod)
    neuves = sum(str(uuid.uuid5(common.NS, f"{mod.DATASET}|{common.page_key(p)}")) not in done for d in docs for p in d["pages"])
    years = sorted({str(d["annee"]) for d in docs})
    print(f"{len(docs)} docs, {sum(len(d['pages']) for d in docs)} pages dont {neuves} nouvelles, "
          f"{len(years)} carottes : {years[:5]}…{years[-3:]}")
    for d in docs[:3]:
        print(d["annee"], d["doc_id"], len(d["pages"]), d["pages"][:1])
else:
    common.scrape(mod, workers=a.workers, limit=a.limit, passe=a.passe)
