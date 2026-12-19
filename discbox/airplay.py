"""AirPlay receiver: drives UxPlay (GPL, separate program) to show an iPhone screen and play its sound."""
from __future__ import annotations

import os
import shutil
import sys
from pathlib import Path

NAME = "uxplay.exe" if sys.platform == "win32" else "uxplay"
HELP_URL = "https://github.com/FDH2/UxPlay"


def candidates() -> list[Path]:
    here = Path(sys.executable).parent if getattr(sys, "frozen", False) else Path(__file__).resolve().parent.parent
    out = [here / NAME, here / "uxplay" / NAME]
    if sys.platform == "win32":
        for var in ("ProgramFiles", "ProgramFiles(x86)", "LOCALAPPDATA"):
            base = os.environ.get(var)
            if base:
                out += [Path(base) / "UxPlay" / NAME, Path(base) / "Programs" / "UxPlay" / NAME]
    return out


def find_uxplay(extra: str | None = None) -> str | None:
    if extra and Path(extra).is_file():
        return extra
    for p in candidates():
        if p.is_file():
            return str(p)
    return shutil.which(NAME)


def build_args(device_name: str = "DiscBox") -> list[str]:
    safe = "".join(c for c in device_name if c.isalnum() or c in " -_")[:32] or "DiscBox"
    return ["-n", safe, "-nh"]


def requirements_help() -> str:
    return (
        "AirPlay needs UxPlay next to DiscBox.exe (or installed), plus Apple Bonjour and GStreamer "
        "on Windows. See " + HELP_URL + ". The iPhone and the PC must be on the same Wi-Fi: "
        "use the hotspot panel if you have no router."
    )
