#!/usr/bin/env bash
# État du pipeline DH2027 depuis le Mac : machines, logs, compteurs HF (raw_data vs chandra_data).
C=${DH_CHAUFFAGE:-$(cat "$(dirname "$0")/.chauffage_host")}  # user@hôte de chauffage, hors git
echo "== rog =="; ssh -o BatchMode=yes -o ConnectTimeout=10 rog 'uptime -p; tmux ls 2>/dev/null | grep dh_ || echo "!!! AUCUNE session dh_ (reboot ?)"; for f in /data/dh2027/log_*.txt; do echo "-- $(basename $f)"; tail -2 $f; done; grep -h "ÉCHEC" /data/dh2027/log_*.txt 2>/dev/null | wc -l | sed "s/^/échecs pages : /"; df -h /data | tail -1; echo "PERO : $(find /data/dh2027/pero_out/pero_data -name "*.alto.xml" | wc -l) pages, $(find /data/dh2027/pero_out/pero_data -name "*.fail" | wc -l) échecs ; $(grep "lot fini" /data/dh2027/log_pero.txt | tail -1)"; tail -n 1 /data/dh2027/log_pero_sync.txt; nvidia-smi --query-gpu=memory.used,utilization.gpu --format=csv,noheader' 2>&1
echo "== imac =="; ssh -o BatchMode=yes -o ConnectTimeout=10 imac 'uptime -p; tmux ls 2>/dev/null | grep dh_ || echo "!!! AUCUNE session dh_ (reboot ?)"; for f in /data/dh2027/log_*.txt; do echo "-- $(basename $f)"; tail -2 $f; done 2>/dev/null; grep -h "ÉCHEC" /data/dh2027/log_*.txt 2>/dev/null | wc -l | sed "s/^/échecs pages : /"' 2>&1
echo "== chauffage =="; ssh -o BatchMode=yes -o ConnectTimeout=10 $C 'screen -ls | grep -E "dh_|vllm_dh"; nvidia-smi --query-gpu=memory.used,utilization.gpu --format=csv,noheader; cat ~/dh2027/status.json; echo; tail -3 ~/dh2027/log_chandra.txt; find ~/dh2027/out -name "*.giveup" 2>/dev/null | wc -l | sed "s/^/pages abandonnées : /"' 2>&1
echo "== HF brouillonbrutal/DH2027 =="
uv run -q --with huggingface_hub python -I -c "
from collections import Counter
from huggingface_hub import HfApi
fs = HfApi().list_repo_files('brouillonbrutal/DH2027', repo_type='dataset')
raw = Counter('/'.join(f.split('/')[1:3]) for f in fs if f.startswith('raw_data/') and f.endswith('.jpg'))
ch = Counter('/'.join(f.split('/')[1:3]) for f in fs if f.startswith('chandra_data/') and f.endswith('.json'))
for k in sorted(raw): print(f'{k:55s} raw {raw[k]:6d}  chandra {ch.get(k, 0):6d}')
print(f'TOTAL raw {sum(raw.values())}  chandra {sum(ch.values())}')
print('PERO archives (dataset/année) :', sum(f.startswith('pero_data/') for f in fs))
"
