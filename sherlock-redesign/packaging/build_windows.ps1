$ErrorActionPreference = 'Stop'
py -3.11 -m pip install --upgrade pip wheel setuptools cmake ninja
$env:CMAKE_ARGS = '-DGGML_NATIVE=OFF -DGGML_OPENMP=ON'
$env:FORCE_CMAKE = '1'
py -3.11 -m pip install -r requirements.txt
New-Item -ItemType Directory -Force models | Out-Null
curl.exe -fL --retry 5 -o models/Qwen3-4B-Q2_K_L.gguf https://huggingface.co/unsloth/Qwen3-4B-GGUF/resolve/main/Qwen3-4B-Q2_K_L.gguf
py -3.11 -m PyInstaller --noconfirm --clean packaging/sherlock.spec
