from PyInstaller.utils.hooks import collect_all, collect_submodules
from pathlib import Path

llama_datas, llama_binaries, llama_hidden = collect_all("llama_cpp")
ocr_datas, ocr_binaries, ocr_hidden = collect_all("rapidocr_onnxruntime")
ort_datas, ort_binaries, ort_hidden = collect_all("onnxruntime")
model = Path("models/Qwen3-4B-Q2_K_L.gguf")
if not model.exists():
    raise SystemExit("Missing bundled model: run the platform build workflow first")
datas = llama_datas + ocr_datas + ort_datas + [(str(model), "models")]
binaries = llama_binaries + ocr_binaries + ort_binaries
hiddenimports = collect_submodules("PySide6") + collect_submodules("llama_cpp") + [
    "mss", "psutil", "requests", "PIL", "PIL.Image", "onnxruntime"
] + llama_hidden + ocr_hidden + ort_hidden
a = Analysis(["main.py"], pathex=["."], binaries=binaries, datas=datas,
             hiddenimports=hiddenimports, hookspath=[], hooksconfig={},
             runtime_hooks=[], excludes=["tkinter"], noarchive=False)
pyz = PYZ(a.pure)
exe = EXE(pyz, a.scripts, a.binaries, a.datas, [], name="Sherlock",
          debug=False, bootloader_ignore_signals=False, strip=False, upx=False,
          console=False, disable_windowed_traceback=False, argv_emulation=False,
          target_arch=None, codesign_identity=None, entitlements_file=None)
