.github/workflows/build-release.ymlname: 
Build Sherlock desktop releases
on:
  workflow_dispatch:
  push:
    tags: ["v*"]
permissions:
  contents: write
jobs:
  build:
    strategy:
      fail-fast: false
      matrix:
        include:
          - os: windows-latest
            artifact: Sherlock-Windows-x64.exe
            ext: .exe
          - os: ubuntu-22.04
            artifact: Sherlock-Linux-x86_64
            ext: ""
    runs-on: ${{ matrix.os }}
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with:
          python-version: "3.11"
          cache: pip
      - name: Install Linux build dependencies
        if: runner.os == 'Linux'
        run: |
          sudo apt-get update
          sudo apt-get install -y build-essential cmake ninja-build libgl1 libegl1 libxkbcommon-x11-0 libxcb-cursor0 libxcb-icccm4 libxcb-keysyms1 libxcb-randr0 libxcb-render-util0 libxcb-xinerama0 libxcb-xfixes0
      - name: Install Python build dependencies
        shell: bash
        run: |
          python -m pip install --upgrade pip wheel setuptools cmake ninja
          CMAKE_ARGS="-DGGML_NATIVE=OFF -DGGML_OPENMP=ON" FORCE_CMAKE=1 python -m pip install -r requirements.txt
      - name: Download bundled Qwen3 4B model
        shell: bash
        run: |
          mkdir -p models
          curl -fL --retry 5 --retry-delay 3 -o models/Qwen3-4B-Q2_K_L.gguf https://huggingface.co/unsloth/Qwen3-4B-GGUF/resolve/main/Qwen3-4B-Q2_K_L.gguf
      - name: Build single-file application
        run: pyinstaller --noconfirm --clean packaging/sherlock.spec
      - name: Smoke test executable
        shell: bash
        run: |
          test -s "dist/Sherlock${{ matrix.ext }}"
      - name: Rename release binary
        shell: bash
        run: |
          cp "dist/Sherlock${{ matrix.ext }}" "${{ matrix.artifact }}"
      - uses: actions/upload-artifact@v4
        with:
          name: ${{ matrix.artifact }}
          path: ${{ matrix.artifact }}
          if-no-files-found: error
          retention-days: 30
      - name: Attach binary to GitHub Release
        if: startsWith(github.ref, 'refs/tags/v')
        uses: softprops/action-gh-release@v2
        with:
          files: ${{ matrix.artifact }}
