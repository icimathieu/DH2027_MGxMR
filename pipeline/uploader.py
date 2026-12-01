"""Envoie raw_data/ sur HF toutes les 30 min (upload-large-folder : commits groupés, reprise auto). Arrêt : touch $DH_ROOT/STOP_UPLOAD"""
import os
import time
from datetime import datetime
from pathlib import Path

from huggingface_hub import HfApi

root = Path(os.environ.get("DH_ROOT", "/data/dh2027"))
while True:
    stop = (root / "STOP_UPLOAD").exists()
    try:
        # huggingface_hub >= 2 : upload_folder découpe en plusieurs commits, saute l'inchangé et reprend tout seul
        HfApi().upload_folder(repo_id="brouillonbrutal/DH2027", folder_path=root, repo_type="dataset",
                              allow_patterns=["raw_data/**"], ignore_patterns=["**/*.part"],
                              commit_message="raw_data (envoi automatique)")
        print(datetime.now().strftime("%m-%d %H:%M"), "envoi HF fait", flush=True)
    except Exception as e:
        print(datetime.now().strftime("%m-%d %H:%M"), f"envoi HF raté : {e}", flush=True)
    if stop:
        break
    time.sleep(1800)
