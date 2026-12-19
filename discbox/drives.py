"""Detection of optical drives and small helpers around them."""
from __future__ import annotations

import os
import string
import sys
from dataclasses import dataclass

DRIVE_CDROM = 5
OPTICAL_FS = {"iso9660", "udf", "cdfs", "cd9660", "cdrom"}


@dataclass(frozen=True)
class Drive:
    root: str
    label: str
    ready: bool

    @property
    def title(self) -> str:
        state = self.label or "Disc"
        return f"{self.root}  {state}" if self.ready else f"{self.root}  (no disc)"


def human_size(n: int) -> str:
    size = float(n)
    for unit in ("B", "KB", "MB", "GB", "TB"):
        if size < 1024 or unit == "TB":
            return f"{size:.0f} {unit}" if unit == "B" else f"{size:.1f} {unit}"
        size /= 1024
    return f"{n} B"


def is_optical_fs(fs_type: str) -> bool:
    return fs_type.strip().lower() in OPTICAL_FS


def _windows_roots() -> list[str]:
    import ctypes

    kernel32 = ctypes.windll.kernel32
    mask = kernel32.GetLogicalDrives()
    roots = []
    for i, letter in enumerate(string.ascii_uppercase):
        if mask & (1 << i):
            root = f"{letter}:\\"
            if kernel32.GetDriveTypeW(root) == DRIVE_CDROM:
                roots.append(root)
    return roots


def _volume_label(root: str) -> str:
    from PySide6.QtCore import QStorageInfo

    info = QStorageInfo(root)
    return info.name() if info.isValid() and info.isReady() else ""


def list_optical_drives() -> list[Drive]:
    if sys.platform == "win32":
        return [
            Drive(r, _volume_label(r), os.path.exists(r)) for r in _windows_roots()
        ]
    from PySide6.QtCore import QStorageInfo

    found = []
    for v in QStorageInfo.mountedVolumes():
        if is_optical_fs(bytes(v.fileSystemType()).decode(errors="ignore")):
            found.append(Drive(v.rootPath(), v.name(), v.isReady()))
    return found


def eject(root: str) -> bool:
    """Open the tray. Windows only, returns False elsewhere."""
    if sys.platform != "win32":
        return False
    import ctypes

    mci = ctypes.windll.winmm.mciSendStringW
    letter = root[:2]
    mci(f"open {letter} type cdaudio alias discbox_cd", None, 0, None)
    rc = mci("set discbox_cd door open", None, 0, None)
    mci("close discbox_cd", None, 0, None)
    return rc == 0
