"""Compagnon de pero_worker.py sur rog (venv ~/dh2027/.venv), toutes les 30 min. Arrêt : touch /data/dh2027/STOP_PERO
1. télécharge de HF les images de raw_data/ scrapées ailleurs (imac) et absentes de rog -> /data/dh2027/hf/raw_data
   (/resolve/ : quota « resolvers », pas le quota API de 1000 appels / 5 min) ;
2. empaquette les sorties PERO brutes, sans y toucher, une archive par document :
   pero_data/<famille>/<dataset>/<annee>/<docNN>.tar.gz = {<uuid>_pero.xml, <uuid>_pero.alto.xml, <uuid>_pero.logits}
   (≈ 4 000 archives au lieu de 120 000 fichiers sur HF ; tar déterministe, donc inchangé = pas renvoyé) ;
3. envoie pero_data/ sur HF.
"""
import gzip
import io
import tarfile
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from pathlib import Path
from urllib.parse import quote

import requests
from huggingface_hub import HfApi, get_token

REPO = "brouillonbrutal/DH2027"
ROOT = Path("/data/dh2027")
SRC = ROOT / "pero_out" / "pero_data"
TARS = ROOT / "pero_out" / "tars"


def log(*m):
    print(datetime.now().strftime("%m-%d %H:%M"), *m, flush=True)


def sync_raw(api):
    files = [f.path for f in api.list_repo_tree(REPO, path_in_repo="raw_data", repo_type="dataset", recursive=True)
             if f.path.endswith(".jpg")]
    new = [p for p in files if not (ROOT / p).exists() and not (ROOT / "hf" / p).exists()]
    s = requests.Session()
    s.headers["Authorization"] = f"Bearer {get_token()}"

    def dl(p):
        dest = ROOT / "hf" / p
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
    log(f"HF : {len(files)} images en ligne, {ok}/{len(new)} absentes de rog téléchargées")


def pack():
    n = 0
    for d in sorted(p for p in SRC.glob("*/*/*/*") if p.is_dir()):
        files = sorted(f for f in d.rglob("*") if f.is_file())
        tar = TARS / "pero_data" / d.relative_to(SRC).parent / f"{d.name}.tar.gz"
        if not files or (tar.exists() and tar.stat().st_mtime >= max(f.stat().st_mtime for f in files)):
            continue
        buf = io.BytesIO()
        with gzip.GzipFile(fileobj=buf, mode="wb", mtime=0) as gz, tarfile.open(fileobj=gz, mode="w") as t:
            for f in files:
                ti = tarfile.TarInfo(f.name)
                ti.size, ti.mtime = f.stat().st_size, 0
                t.addfile(ti, io.BytesIO(f.read_bytes()))
        tar.parent.mkdir(parents=True, exist_ok=True)
        tar.with_suffix(".part").write_bytes(buf.getvalue())
        tar.with_suffix(".part").rename(tar)
        n += 1
    log(f"{n} archives PERO (re)faites")


while True:
    stop = (ROOT / "STOP_PERO").exists()
    api = HfApi()
    for step in (lambda: sync_raw(api), pack,
                 lambda: api.upload_folder(repo_id=REPO, folder_path=TARS, repo_type="dataset",
                                           allow_patterns=["pero_data/**/*.tar.gz"],
                                           commit_message="pero_data (envoi automatique)")):
        try:
            step()
        except Exception as e:
            log(f"étape ratée : {e}")
    log("cycle fini")
    if stop:
        break
    time.sleep(1800)
