"""Boucle chauffage : HF raw_data -> Chandra (vLLM local) -> HF chandra_data. Arrêt propre : touch ~/dh2027/STOP

Sortie par page : chandra_data/<famille>/<dataset>/<annee>/<doc>/<uuid>_chandra.json
(raw = HTML de layout avec data-bbox/data-label, html, markdown, chunks, token_count, error).
"""
import json
import os
import subprocess
import sys
import threading
import time
from datetime import datetime, timezone
from pathlib import Path

from concurrent.futures import ThreadPoolExecutor
from urllib.parse import quote

import requests
from huggingface_hub import HfApi, get_token
from PIL import Image

from chandra.model import InferenceManager
from chandra.model.schema import BatchInputItem

Image.MAX_IMAGE_PIXELS = None
REPO = "brouillonbrutal/DH2027"
W = Path.home() / "dh2027"
PORT = int(os.environ.get("PORT", 8001))
NPAR = int(os.environ.get("NPAR", 24))
BATCH = int(os.environ.get("BATCH", 480))       # pages entre deux envois HF (~2 h)
# datasets laissés à HTRflow : Chandra y part en boucle de répétition (<th>-</th> jusqu'à 12k tokens), décision du 04/11
SAUTER = set(os.environ.get("SAUTER", "se_mantalslangder,se_taxeringslangder").split(",")) - {""}
SEULS = set(os.environ.get("SEULS", "").split(",")) - {""}   # si non vide : seulement ces datasets
MAX_TOKENS = int(os.environ.get("MAX_TOKENS", 12384))   # 4000 pour les registres suédois (06/11) : boucle coupée plus tôt
RETRIES = int(os.environ.get("RETRIES", 1))     # relances si boucle de répétition (6 par défaut dans chandra : jusqu'à 7 × 12k tokens par page dense)
API = f"http://localhost:{PORT}/v1"
SERVE = ("PORT={p} GPU_MEM_UTIL=0.85 MAX_NUM_SEQS=24 MAX_BATCHED=8192 "
         "~/decidon_NER/_tables_nominatives_input_shared/scripts/serve_vllm_chandra.sh > /tmp/vllm_dh2027.log 2>&1")


def log(*a):
    print(datetime.now().strftime("%m-%d %H:%M"), *a, flush=True)


def sh(cmd):
    return subprocess.run(cmd, shell=True, capture_output=True, text=True).stdout


def server_ok():
    return "chandra" in sh(f"curl -s -m5 localhost:{PORT}/v1/models")


def ensure_server():
    """Relance NOTRE serveur seulement s'il n'existe plus ET que le GPU est libre (machine partagée)."""
    if server_ok():
        return True
    if "vllm_dh2027" in sh("screen -ls"):
        log("serveur vLLM en chargement")
        return False
    free = int(sh("nvidia-smi --query-gpu=memory.free --format=csv,noheader,nounits").split()[0])
    if free < 28000:
        log(f"GPU occupé par quelqu'un d'autre ({free} Mo libres) : on attend")
        return False
    log("relance du serveur vLLM")
    sh(f"screen -dmS vllm_dh2027 bash -c '{SERVE.format(p=PORT)}'")
    return False


def sync_raw(api, maxi=3000):
    """Liste raw_data/ (quelques appels API) puis télécharge les seules images absentes via /resolve/
    (quota « resolvers », distinct du quota API de 1000 requêtes / 5 min partagé avec les envois)."""
    files = [f.path for f in api.list_repo_tree(REPO, path_in_repo="raw_data", repo_type="dataset", recursive=True)
             if f.path.endswith(".jpg")]
    new = [p for p in files if not (W / "hf" / p).exists()][:maxi]
    s = requests.Session()
    s.headers["Authorization"] = f"Bearer {get_token()}"

    def dl(p):
        dest = W / "hf" / p
        for attempt in range(5):
            try:
                r = s.get(f"https://huggingface.co/datasets/{REPO}/resolve/main/{quote(p)}", timeout=120)
                if r.status_code == 429:
                    time.sleep(60 * (attempt + 1))
                    continue
                r.raise_for_status()
                dest.parent.mkdir(parents=True, exist_ok=True)
                dest.with_suffix(".part").write_bytes(r.content)
                dest.with_suffix(".part").rename(dest)
                time.sleep(0.5)
                return True
            except Exception:
                time.sleep(10)
        return False

    with ThreadPoolExecutor(4) as ex:
        ok = sum(ex.map(dl, new))
    log(f"HF : {len(files)} images en ligne, {ok}/{len(new)} nouvelles téléchargées")


def sync_raw_sur(api):
    try:
        sync_raw(api)
    except Exception as e:
        log(f"téléchargement HF raté : {e}")


def out_path(img):
    rel = img.relative_to(W / "hf" / "raw_data")
    return W / "out" / "chandra_data" / rel.parent / f"{img.stem}_chandra.json"


def status(**kw):
    (W / "status.json").write_text(json.dumps(dict(kw, at=datetime.now(timezone.utc).isoformat(timespec="seconds"))))


def main():
    mgr = InferenceManager(method="vllm")
    api = HfApi()
    done_total, sync = 0, None
    while not (W / "STOP").exists():
        if not ensure_server():
            time.sleep(120)
            continue
        if sync is None or not sync.is_alive():   # téléchargement en tâche de fond : le GPU n'attend plus
            sync = threading.Thread(target=sync_raw_sur, args=(api,), daemon=True)
            sync.start()
        imgs = sorted((W / "hf" / "raw_data").rglob("*.jpg")) if (W / "hf" / "raw_data").exists() else []
        todo = [p for p in imgs if not out_path(p).exists() and not out_path(p).with_suffix(".giveup").exists()
                and p.relative_to(W / "hf" / "raw_data").parts[1] not in SAUTER
                and (not SEULS or p.relative_to(W / "hf" / "raw_data").parts[1] in SEULS)]
        status(raw=len(imgs), todo=len(todo), done_session=done_total)
        if not todo:
            log(f"rien à faire ({len(imgs)} images déjà traitées) ; pause 10 min")
            time.sleep(600)
            continue
        batch, t0 = todo[:BATCH], time.time()
        log(f"{len(todo)} images à traiter ; lot de {len(batch)}")

        def traiter(p):
            """Une page par requête : NPAR requêtes toujours en vol (plus d'attente de la page la plus lente d'un paquet)."""
            try:
                r = mgr.generate([BatchInputItem(image=Image.open(p).convert("RGB"), prompt_type="ocr_layout")],
                                 max_output_tokens=MAX_TOKENS, max_workers=1, max_retries=RETRIES, vllm_api_base=API,
                                 include_headers_footers=True, include_images=False)[0]
            except Exception as e:
                log(f"échec {p.name} ({e}) ; serveur ?")
                return 0
            o = out_path(p)
            o.parent.mkdir(parents=True, exist_ok=True)
            if r.error:
                bad = o.with_suffix(".fail")
                n = int(bad.read_text()) + 1 if bad.exists() else 1
                bad.write_text(str(n))
                if n >= 2:
                    o.with_suffix(".giveup").touch()
                return 0
            o.write_text(json.dumps({"uuid": p.stem, "model": "datalab-to/chandra-ocr-2", "prompt_type": "ocr_layout",
                                     "raw": r.raw, "html": r.html, "markdown": r.markdown, "chunks": r.chunks,
                                     "page_box": r.page_box, "token_count": r.token_count, "max_retries": RETRIES,
                                     "max_output_tokens": MAX_TOKENS}, ensure_ascii=False))
            return 1

        with ThreadPoolExecutor(NPAR) as ex:
            n_ok = sum(ex.map(traiter, batch))
        done_total += n_ok
        rate = n_ok / max(1, time.time() - t0) * 3600
        log(f"lot fini : {n_ok} pages, {rate:.0f} pages/h")
        status(raw=len(imgs), todo=len(todo) - n_ok, done_session=done_total, pages_h=round(rate))
        if n_ok:
            try:
                api.upload_large_folder(REPO, W / "out", repo_type="dataset", allow_patterns=["chandra_data/**/*.json"],
                                        print_report=False)
                log("envoi HF fait")
            except Exception as e:
                log(f"envoi HF raté : {e}")


if __name__ == "__main__":
    sys.exit(main())
