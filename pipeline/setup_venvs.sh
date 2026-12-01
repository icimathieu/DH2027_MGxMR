set -x
export UV_HTTP_TIMEOUT=900 UV_HTTP_RETRIES=8 UV_CONCURRENT_DOWNLOADS=2
export PATH=$HOME/.local/bin:$PATH
T="torch==2.9.1 torchvision==0.24.1"
IDX="--index-url https://download.pytorch.org/whl/cu126"
cd ~/dh2027
uv venv --allow-existing --python 3.12 .venv_kraken && VIRTUAL_ENV=$PWD/.venv_kraken uv pip install $T $IDX && echo "torch==2.9.1" > /tmp/c_torch.txt && VIRTUAL_ENV=$PWD/.venv_kraken uv pip install -c /tmp/c_torch.txt kraken==7.1.1 dfine_kraken
uv venv --allow-existing --python 3.12 .venv_htrflow && VIRTUAL_ENV=$PWD/.venv_htrflow uv pip install $T $IDX && VIRTUAL_ENV=$PWD/.venv_htrflow uv pip install -c /tmp/c_torch.txt htrflow "transformers<5"   # transformers 5 casse TrOCR (meta tensor)
for v in kraken htrflow; do .venv_$v/bin/python -c "import torch;print(\"$v\", torch.__version__, torch.cuda.get_arch_list())"; done
.venv_kraken/bin/python -c "import kraken, importlib.metadata as m; print(\"kraken\", m.version(\"kraken\"))"
.venv_htrflow/bin/python -c "import importlib.metadata as m; print(\"htrflow\", m.version(\"htrflow\"))"
echo SETUP FINI
