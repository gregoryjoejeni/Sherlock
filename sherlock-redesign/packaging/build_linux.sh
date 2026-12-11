#!/usr/bin/env bash
set -euo pipefail
python3 -m pip install --upgrade pip wheel setuptools cmake ninja
CMAKE_ARGS="-DGGML_NATIVE=OFF -DGGML_OPENMP=ON" FORCE_CMAKE=1 python3 -m pip install -r requirements.txt
mkdir -p models
curl -fL --retry 5 -o models/Qwen3-4B-Q2_K_L.gguf https://huggingface.co/unsloth/Qwen3-4B-GGUF/resolve/main/Qwen3-4B-Q2_K_L.gguf
pyinstaller --noconfirm --clean packaging/sherlock.spec
