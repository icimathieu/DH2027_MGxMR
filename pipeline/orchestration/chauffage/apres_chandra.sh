#!/bin/bash
# chauffage : quand Chandra a tout traité, arrêter NOTRE worker et NOTRE vLLM, puis Kraken sur le GPU (4 processus).
W=~/dh2027; L=$W/log_chandra.txt
n=$(wc -l < $L)
until tail -n +$((n+1)) $L | grep -q "rien à faire"; do sleep 300; done
date; echo "Chandra fini"
touch $W/STOP $W/STOP_KRAKEN
while pgrep -u "$USER" -f "chandra_worker.py" >/dev/null; do sleep 30; done
while pgrep -u "$USER" -f "kraken_worker.py" >/dev/null; do sleep 30; done
screen -S vllm_dh2027 -X quit; sleep 90
date; nvidia-smi --query-gpu=memory.used,memory.total --format=csv,noheader
rm -f $W/STOP_KRAKEN
cd $W/pipeline
for i in 0 1 2 3; do screen -dmS dh_kraken_gpu$i bash -c "DH_ROOT=$W BATCH=16 ../.venv_dfine/bin/python kraken_worker.py --part $i/4 >> $W/log_kraken.txt 2>&1"; done
sleep 600; date; nvidia-smi --query-gpu=memory.used,utilization.gpu --format=csv,noheader; echo "Kraken GPU lancé (4 processus)"
