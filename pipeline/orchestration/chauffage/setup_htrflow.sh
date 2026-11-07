export UV_HTTP_TIMEOUT=900 UV_HTTP_RETRIES=8 UV_CONCURRENT_DOWNLOADS=2 PATH=$HOME/.local/bin:$PATH
cd ~/dh2027
echo "torch==2.9.1" > /tmp/c_torch_dh.txt
uv venv --allow-existing --python 3.12 .venv_htrflow && VIRTUAL_ENV=$PWD/.venv_htrflow nice -n 15 uv pip install "torch==2.9.1" "torchvision==0.24.1" --index-url https://download.pytorch.org/whl/cu126 && VIRTUAL_ENV=$PWD/.venv_htrflow nice -n 15 uv pip install -c /tmp/c_torch_dh.txt htrflow "transformers<5"
.venv_htrflow/bin/python -c "import torch, importlib.metadata as m; print(torch.__version__, torch.cuda.is_available(), m.version(\"htrflow\"), m.version(\"transformers\"))"
echo SETUP FINI
