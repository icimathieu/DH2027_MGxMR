#!/bin/bash
# PERO fini -> arrêt de PERO, Kraken IMPRIME_SEUL sur le GPU, sync générique (pero + kraken)
L=/data/dh2027/log_pero.txt
until tail -n 5 $L | grep -q "rien à faire"; do sleep 120; done
date; echo "PERO fini"; touch /data/dh2027/STOP_PERO
while pgrep -f pero_worker.py >/dev/null; do sleep 30; done
cd ~/dh2027/pipeline
tmux new -d -s dh_kraken "IMPRIME_SEUL=1 ../.venv_kraken/bin/python kraken_worker.py 2>&1 | tee -a /data/dh2027/log_kraken.txt"
tmux kill-session -t dh_pero_sync
tmux new -d -s dh_pero_sync "DH_MODELES=pero,kraken ../.venv/bin/python pero_sync.py 2>&1 | tee -a /data/dh2027/log_pero_sync.txt"
date; echo "dh_kraken et dh_pero_sync lancés"
