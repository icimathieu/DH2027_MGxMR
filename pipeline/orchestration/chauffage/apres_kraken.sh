#!/bin/bash
# attend que les 4 parts Kraken GPU disent « rien à faire », arrête Kraken, puis essai HTRflow 50 pages sur le GPU
W=~/dh2027; L=$W/log_kraken.txt
n=$(wc -l < $L)
until [ $(tail -n +$((n+1)) $L | grep "rien à faire" | grep -o "kraken [0-9]/4" | sort -u | wc -l) -ge 4 ]; do sleep 300; done
date; echo "Kraken fini"; touch $W/STOP_KRAKEN
while pgrep -u "$USER" -f "kraken_worker.py" >/dev/null; do sleep 30; done
nvidia-smi --query-gpu=memory.used,memory.total --format=csv,noheader
cd $W/pipeline
DH_ROOT=$W BATCH=16 ../.venv_htrflow/bin/python htrflow_worker.py --test $(cat $W/test_htrflow.txt) > $W/log_htrflow_test.txt 2>&1
date; tail -2 $W/log_htrflow_test.txt; echo "Essai HTRflow fini"
