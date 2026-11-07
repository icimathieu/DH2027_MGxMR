#!/bin/bash
# chauffage, nuit du 6 au 7/11 : après HTRflow (dh_fin « TOUT ARRÊTÉ »), Chandra sur TOUTES les pages suédoises
# avec max_output_tokens=4000 (les anciennes sorties à 12 384 tokens sont gardées dans out/chandra_data_12k), puis tout arrêter.
W=~/dh2027
until grep -q "TOUT ARRÊTÉ" $W/log_fin.txt 2>/dev/null; do sleep 300; done
date; echo "HTRflow fini, Chandra suédois"
nvidia-smi --query-gpu=memory.used,memory.total --format=csv,noheader
for d in fisc_roles/se_mantalslangder fisc_roles/se_taxeringslangder inventaires_apres_deces/se_bouppteckningar inventaires_apres_deces/kalix_bouppteckningar; do
  if [ -d $W/out/chandra_data/$d ]; then mkdir -p $W/out/chandra_data_12k/${d%/*}; mv $W/out/chandra_data/$d $W/out/chandra_data_12k/$d; fi
done
find $W/out/chandra_data_12k -name "*.json" | wc -l
L=$W/log_chandra.txt; n=$(wc -l < $L)
rm -f $W/STOP
cd $W/pipeline
screen -dmS dh_chandra bash -c "SEULS=se_mantalslangder,se_taxeringslangder,se_bouppteckningar,kalix_bouppteckningar SAUTER= MAX_TOKENS=4000 BATCH=600 ~/decidon_NER/_tables_nominatives_input_shared/.venv_vllm/bin/python chandra_worker.py >> $L 2>&1"
until tail -n +$((n+1)) $L | grep -q "rien à faire"; do sleep 300; done
date; echo "Chandra suédois fini"
touch $W/STOP
while pgrep -u "$USER" -f "chandra_worker.py" >/dev/null; do sleep 30; done
screen -S vllm_dh2027 -X quit; sleep 60
date; nvidia-smi --query-gpu=memory.used --format=csv,noheader; echo "TOUT ARRÊTÉ (Chandra suédois)"
