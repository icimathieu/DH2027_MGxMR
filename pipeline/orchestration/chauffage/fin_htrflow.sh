#!/bin/bash
# chauffage : quand les 4 parts HTRflow disent « rien à faire », tout arrêter (HTRflow, puis dh_sync après un dernier cycle complet).
W=~/dh2027; L=$W/log_htrflow.txt
n=$(wc -l < $L)
until [ $(tail -n +$((n+1)) $L | grep -a "rien à faire" | grep -o "htrflow [0-9]/4" | sort -u | wc -l) -ge 4 ]; do sleep 600; done
date; echo "HTRflow fini"; touch $W/STOP_HTRFLOW
while pgrep -u "$USER" -f "htrflow_worker.py" >/dev/null; do sleep 30; done
S=$W/log_kraken_sync.txt; m=$(wc -l < $S)
until tail -n +$((m+1)) $S | grep -q "cycle fini"; do sleep 120; done
touch $W/STOP_SYNC
while pgrep -u "$USER" -f "pero_sync.py" >/dev/null; do sleep 30; done
date; nvidia-smi --query-gpu=memory.used --format=csv,noheader; echo "TOUT ARRÊTÉ"
