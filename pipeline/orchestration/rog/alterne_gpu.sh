#!/bin/bash
# rog : un seul modèle à la fois sur le GPU 4 Go. Boucle PERO -> Kraken (IMPRIME_SEUL), chacun jusqu'à « rien à faire ».
# Les nouvelles images de HF (Mathias) arrivent dans /data/dh2027/hf/raw_data via dh_pero_sync.
D=/data/dh2027; cd ~/dh2027/pipeline
jusqua_vide() {  # $1 = session, $2 = fichier STOP, $3 = log, $4 = commande
  n=$(wc -l < $3); rm -f $D/$2
  tmux has-session -t $1 2>/dev/null || tmux new -d -s $1 "$4 2>&1 | tee -a $3"
  until tail -n +$((n+1)) $3 | grep -q "rien à faire"; do sleep 120; done
  touch $D/$2; while tmux has-session -t $1 2>/dev/null; do sleep 30; done
  date; echo "$1 vide, arrêté"
}
while true; do
  jusqua_vide dh_kraken STOP_KRAKEN $D/log_kraken.txt "IMPRIME_SEUL=1 ../.venv_kraken/bin/python kraken_worker.py"
  jusqua_vide dh_pero STOP_PERO $D/log_pero.txt "$HOME/.venvs/transcription_pero/bin/python pero_worker.py"
  sleep 1800
done
