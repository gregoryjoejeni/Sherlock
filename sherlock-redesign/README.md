# Sherlock — single-file desktop build

Sherlock is packaged as one native executable per operating system. The release workflow builds **Sherlock-Windows-x64.exe** on a Windows runner and **Sherlock-Linux-x86_64** on an Ubuntu runner. Each executable contains the Python runtime, GUI/runtime dependencies, and the local Qwen3 4B GGUF model. End users do not install Python, create a venv, install Ollama, or download a model separately.

## Download for users

Open the repository's **Releases** page and choose:
- Windows 10/11 x64: `Sherlock-Windows-x64.exe`
- Linux x86_64: `Sherlock-Linux-x86_64` (make executable with your file manager if needed; some distributions may require system Qt/X11 libraries).

Linux first run: `chmod +x Sherlock-Linux-x86_64 && ./Sherlock-Linux-x86_64`. This is a single executable, not an installer.

## Publish a release

1. Push this repository to GitHub.
2. Create and push a version tag, e.g. `git tag v0.4.0 && git push origin v0.4.0`.
3. GitHub Actions builds each binary on its native OS and attaches both files to the GitHub Release. You can also run the workflow manually; that creates downloadable Actions artifacts.

## Model and system requirements

The bundled model is **Qwen3 4B Q2_K_L** from Unsloth's GGUF repository, approximately 1.67 GB (lower-size 2-bit quantization, with a quality trade-off). Its model card declares Apache-2.0 licensing: https://huggingface.co/unsloth/Qwen3-4B-GGUF. The final executable is expected to be around 1.8–2.0 GB. This smaller quantization is intentional: GitHub Releases requires each individual release asset to be under 2 GiB, so the build checks should keep both platform binaries distributable as single files. For comfortable CPU inference, use a modern 64-bit CPU and 8 GB RAM minimum; 16 GB RAM is recommended. Inference is CPU-based in this build, so response speed depends on the computer.

## Important platform notes

- Windows and Linux binaries must be built on their respective operating systems; the included GitHub Actions workflow does this automatically.
- The workflow is configured but has **not yet run in this environment**. Therefore these are build/release sources, not prebuilt `.exe`/Linux binaries. The first GitHub Actions run is required to produce and test the actual downloads.
- The model and RapidOCR engine are bundled inside the executable. The first launch extracts the one-file payload to a temporary directory; startup and disk use are therefore heavier than a small utility.
- Linux capture compatibility depends on the desktop session; X11 is the most compatible. Wayland may require portal/compositor support.
- Closing the main window hides Sherlock to the tray. Quit from the tray menu to stop background operation. Startup is controlled by the app's setting.

## Privacy and safety

Screen capture is opt-in and visibly indicated. Periodic capture is a separate opt-in. OCR runs locally. Screen text is processed by the bundled local model, not sent to a cloud AI service. Automatic mode provides alerts and safe recommendations; it does not terminate processes, delete files, disable security controls, or change privileged settings.

## License

Sherlock source code is MIT-licensed. Third-party dependencies retain their own licenses. The bundled Qwen3 model is separately licensed under Apache-2.0; see its model card and include the required notices when redistributing.
