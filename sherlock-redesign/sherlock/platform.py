import os, sys, shlex
from pathlib import Path

def platform_name():
    if sys.platform.startswith("win"): return "windows"
    if sys.platform.startswith("linux"): return "linux"
    return sys.platform

def launch_command():
    """Return the correct launch command for source and frozen builds."""
    if getattr(sys, "frozen", False):
        return f'"{Path(sys.executable).resolve()}"'
    script=Path(sys.argv[0]).resolve()
    return f'"{Path(sys.executable).resolve()}" "{script}"'

def set_startup(enabled):
    command=launch_command()
    if platform_name()=="linux":
        folder=Path.home()/".config/autostart"; target=folder/"sherlock.desktop"
        if enabled:
            folder.mkdir(parents=True,exist_ok=True)
            # Desktop entry command must not contain shell-only quoting around the whole line.
            if getattr(sys,"frozen",False): exec_line=shlex.quote(str(Path(sys.executable).resolve()))
            else: exec_line=shlex.quote(str(Path(sys.executable).resolve()))+" "+shlex.quote(str(Path(sys.argv[0]).resolve()))
            target.write_text("[Desktop Entry]\nType=Application\nName=Sherlock\n"+f"Exec={exec_line}\nX-GNOME-Autostart-enabled=true\n",encoding="utf-8")
            target.chmod(0o755)
        else: target.unlink(missing_ok=True)
        return str(target)
    if platform_name()=="windows":
        folder=Path(os.environ.get("APPDATA",Path.home()))/"Microsoft/Windows/Start Menu/Programs/Startup"; folder.mkdir(parents=True,exist_ok=True); target=folder/"Sherlock.cmd"
        if enabled: target.write_text("@echo off\nstart \"\" "+command+"\n",encoding="utf-8")
        else: target.unlink(missing_ok=True)
        return str(target)
    raise RuntimeError("Startup integration is unsupported on this OS.")
