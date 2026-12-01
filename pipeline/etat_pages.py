"""Une ligne par page : identité (manifest.csv de HF) + ce que chaque modèle a produit. chauffage :
DH_ROOT=~/dh2027 python etat_pages.py [--envoi]   ->   <ROOT>/etat_pages.csv (--envoi : aussi à la racine du dataset HF)

chandra   : ok | limite_4000 (sortie arrêtée à max_output_tokens = 4000) | limite_12k (>= 10 000 tokens : tronquée ou en boucle) | absent
pero_conf : confiance moyenne des lignes PERO (conf_pero.tsv, exporté de rog par post_pero.py --export-conf)
dfine_boites : boîtes de score >= 0,5
selection : manuscrit (dataset NON_IMPRIME) | pero<0.8 | vide = pas pour Kraken / HTRflow
kraken, htrflow : ok | echec | absent | non_selectionne (htrflow : datasets suédois seulement)
"""
import csv
import json
import sys
from pathlib import Path

from huggingface_hub import HfApi, hf_hub_download

from htrflow_worker import SUEDOIS
from post_pero import NON_IMPRIME, ROOT, SEUIL_PERO, images, rel

REPO = "brouillonbrutal/DH2027"
CHAMPS = ["uuid", "famille", "dataset", "annee", "doc", "page", "doc_id", "chandra", "chandra_tokens", "pero_conf",
          "dfine_boites", "selection", "kraken", "htrflow"]


def statut(nom, stem, fin):
    if Path(f"{stem}{fin}").exists():
        return "ok"
    return "echec" if Path(f"{stem}_{nom}.fail").exists() else "absent"


def ligne(m, conf, chemins):
    # chemin réel de l'image : fait foi si le manifest diverge
    r = chemins.get(m["uuid"], f"{m['famille']}/{m['dataset']}/{m['annee']}/{m['doc']}/{m['uuid']}")
    e = {k: m[k] for k in CHAMPS[:7]}
    e["annee"], e["doc"] = r.split("/")[2:4]
    f = ROOT / "out" / "chandra_data" / f"{r}_chandra.json"
    if f.exists():
        d = json.loads(f.read_text())
        t = d.get("token_count") or 0
        e["chandra_tokens"] = t
        e["chandra"] = ("limite_4000" if d.get("max_output_tokens") == 4000 and t >= 3990
                        else "limite_12k" if t >= 10000 else "ok")
    else:
        e["chandra"] = "absent"
    e["pero_conf"] = conf.get(r, "")
    f = ROOT / "dfine_out" / "dfine_data" / f"{r}_dfine.json"
    e["dfine_boites"] = sum(b["score"] >= 0.5 for b in json.loads(f.read_text())["boxes"]) if f.exists() else ""
    sel = "manuscrit" if m["dataset"] in NON_IMPRIME else "pero<0.8" if r in conf and float(conf[r]) < SEUIL_PERO else ""
    e["selection"] = sel
    e["kraken"] = statut("kraken", ROOT / "kraken_out" / "kraken_data" / r, "_kraken.alto.xml") if sel else "non_selectionne"
    e["htrflow"] = (statut("htrflow", ROOT / "htrflow_out" / "htrflow_data" / r, "_htrflow.alto.xml")
                    if sel and m["dataset"] in SUEDOIS else "non_selectionne")
    return e


api = HfApi()
manifests = [p for p in api.list_repo_files(REPO, repo_type="dataset") if p.endswith("/manifest.csv")]
chemins = {p.stem: str(rel(p)) for p in images()}
conf = dict(l.split("\t") for l in (ROOT / "conf_pero.tsv").read_text().split("\n") if l)
out = ROOT / "etat_pages.csv"
with open(out, "w", newline="") as fo:
    w = csv.DictWriter(fo, CHAMPS)
    w.writeheader()
    for p in sorted(manifests):
        for m in csv.DictReader(open(hf_hub_download(REPO, p, repo_type="dataset"))):
            w.writerow(ligne(m, conf, chemins))
if "--envoi" in sys.argv:
    api.upload_file(path_or_fileobj=out, path_in_repo="etat_pages.csv", repo_id=REPO, repo_type="dataset",
                    commit_message="etat_pages.csv : état de chaque page par modèle")
