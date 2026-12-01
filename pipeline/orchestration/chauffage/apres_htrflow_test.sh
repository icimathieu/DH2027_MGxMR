#!/bin/bash
# après l essai HTRflow (dh_apres_kraken) : relance Chandra pour le dépôt JSFS de Mathias (le worker relance lui-même vLLM si > 28 Go libres)
W=~/dh2027
until grep -q "Essai HTRflow fini" $W/log_apres_kraken.txt 2>/dev/null; do sleep 120; done
sleep 30; date; nvidia-smi --query-gpu=memory.used --format=csv,noheader
rm -f $W/STOP
cd $W/pipeline
screen -dmS dh_chandra bash -c "BATCH=2400 ~/decidon_NER/_tables_nominatives_input_shared/.venv_vllm/bin/python chandra_worker.py >> ~/dh2027/log_chandra.txt 2>&1"
date; echo "Chandra relancé (JSFS)"
