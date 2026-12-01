#!/bin/bash
# chauffage : quand Chandra a fini JSFS + PHIL_TRANS, arrêter NOTRE worker et NOTRE vLLM,
# puis HTRflow (4 processus, ~3,5 Go chacun) + Kraken (1 processus : pages imprimées JSFS/PHIL_TRANS à conf PERO < 0,8),
# et ajouter htrflow à dh_sync.
W=~/dh2027; L=$W/log_chandra.txt
n=$(wc -l < $L)
until tail -n +$((n+1)) $L | grep -q "rien à faire"; do sleep 300; done
date; echo "Chandra fini"
touch $W/STOP
while pgrep -u "$USER" -f "chandra_worker.py" >/dev/null; do sleep 30; done
screen -S vllm_dh2027 -X quit; sleep 90
date; nvidia-smi --query-gpu=memory.used,memory.total --format=csv,noheader
rm -f $W/STOP_KRAKEN $W/STOP_HTRFLOW
cd $W/pipeline
for i in 0 1 2 3; do screen -dmS dh_htrflow$i bash -c "DH_ROOT=$W BATCH=16 ../.venv_htrflow/bin/python htrflow_worker.py --part $i/4 >> $W/log_htrflow.txt 2>&1"; done
screen -dmS dh_kraken_gpu0 bash -c "DH_ROOT=$W BATCH=16 ../.venv_dfine/bin/python kraken_worker.py >> $W/log_kraken.txt 2>&1"
touch $W/STOP_SYNC
while pgrep -u "$USER" -f "pero_sync.py" >/dev/null; do sleep 30; done
rm -f $W/STOP_SYNC
screen -dmS dh_sync bash -c "cd $W/pipeline && DH_ROOT=$W DH_MODELES=kraken,dfine,htrflow DH_SANS_RAW=1 ~/decidon_NER/_tables_nominatives_input_shared/.venv_vllm/bin/python pero_sync.py >> $W/log_kraken_sync.txt 2>&1"
sleep 600; date; nvidia-smi --query-gpu=memory.used,utilization.gpu --format=csv,noheader; echo "HTRflow (4) + Kraken (1) lancés, dh_sync avec htrflow"
