"""Look at the machine and say which way of reading a disc is available."""
from __future__ import annotations

import re
import subprocess
import sys
from dataclasses import dataclass, field

CAPTURE_WORDS = re.compile(
    r"capture|grabber|hdmi|easycap|cam ?link|usb ?video|av ?to ?usb|video ?input", re.I
)
BUS_WORDS = re.compile(r"thunderbolt|usb ?4", re.I)


@dataclass
class Inventory:
    optical: list[tuple[str, bool]] = field(default_factory=list)  # (root, ready)
    video_inputs: list[str] = field(default_factory=list)
    gpus: list[str] = field(default_factory=list)
    fast_buses: list[str] = field(default_factory=list)


@dataclass
class Finding:
    level: str  # ok, info, warn
    title: str
    detail: str


def _powershell(cmd: str) -> list[str]:
    if sys.platform != "win32":
        return []
    try:
        out = subprocess.run(
            ["powershell", "-NoProfile", "-Command", cmd],
            capture_output=True,
            text=True,
            timeout=15,
            creationflags=0x08000000,
        ).stdout
    except (OSError, subprocess.SubprocessError):
        return []
    return [line.strip() for line in out.splitlines() if line.strip()]


def gather() -> Inventory:
    from PySide6.QtMultimedia import QMediaDevices

    from . import drives

    inv = Inventory()
    inv.optical = [(d.root, d.ready) for d in drives.list_optical_drives()]
    inv.video_inputs = [d.description() for d in QMediaDevices.videoInputs()]
    inv.gpus = _powershell("Get-CimInstance Win32_VideoController | Select -Expand Name")
    inv.fast_buses = _powershell(
        "Get-PnpDevice -PresentOnly | Where-Object {$_.FriendlyName -match 'Thunderbolt|USB4'}"
        " | Select -Expand FriendlyName"
    )
    return inv


def evaluate(inv: Inventory) -> list[Finding]:
    out: list[Finding] = []

    if inv.optical:
        ready = [r for r, ok in inv.optical if ok]
        if ready:
            out.append(Finding("ok", "Optical drive with a disc",
                f"{', '.join(ready)}: pick it in the list, the content opens in a box."))
        else:
            out.append(Finding("info", "Optical drive without a disc",
                f"{', '.join(r for r, _ in inv.optical)}: insert a disc."))
    else:
        out.append(Finding("info", "No optical drive on this PC",
            "An external USB DVD drive (about 20 euros) reads the disc directly, no HDMI needed."))

    caps = [n for n in inv.video_inputs if CAPTURE_WORDS.search(n)]
    others = [n for n in inv.video_inputs if n not in caps]
    if caps:
        out.append(Finding("ok", "Capture device found",
            f"{', '.join(caps)}: plug the player HDMI (or AV) output into it, then use HDMI capture."))
    if others:
        out.append(Finding("info", "Cameras found",
            f"{', '.join(others)}: a phone used as a webcam and pointed at the TV works as a stopgap."))
    if not inv.video_inputs:
        out.append(Finding("warn", "No video input at all",
            "The PC cannot receive the player picture. A USB HDMI capture card (10 to 20 euros) is the missing piece."))

    if inv.gpus:
        out.append(Finding("info", "Display adapters",
            f"{', '.join(inv.gpus)}. Their HDMI and DisplayPort connectors only send pictures, "
            "there is no hidden input mode and no driver setting can add one."))
    if inv.fast_buses:
        out.append(Finding("info", "Thunderbolt or USB4 present",
            "These ports also output video on a PC. A dock or adapter with a real HDMI input "
            "(a capture device) is needed to receive anything."))

    out.append(Finding("info", "HDMI Ethernet channel and player USB port",
        "PC graphics cards do not implement the HDMI Ethernet channel, and a player USB port only "
        "reads a stick, never the inserted disc."))
    return out


def as_text(findings: list[Finding]) -> str:
    tag = {"ok": "[OK]", "info": "[i]", "warn": "[!]"}
    return "\n\n".join(f"{tag[f.level]} {f.title}\n    {f.detail}" for f in findings)
