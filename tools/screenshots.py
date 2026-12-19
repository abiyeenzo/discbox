"""Regenerate docs/img/*.png. The disc view uses a sample folder as fake disc content."""
import os
import sys
import tempfile
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from PySide6.QtWidgets import QApplication, QListWidgetItem

from discbox.app import MainWindow

out = Path(__file__).resolve().parent.parent / "docs" / "img"
out.mkdir(parents=True, exist_ok=True)

app = QApplication([])
root = Path(tempfile.mkdtemp())
for name, size in [("README.TXT", 2_048), ("SETUP.EXE", 4_800_000), ("PHOTOS", 0), ("MUSIC", 0), ("VIDEO_TS", 0)]:
    p = root / name
    if name.isupper() and "." not in name:
        p.mkdir()
    else:
        p.write_bytes(b"\0" * size)

w = MainWindow()
w.resize(980, 620)
w.show()

item = QListWidgetItem("D:\\  MY_DISC")
w.sources.insertItem(0, item)
w.sources.setCurrentItem(item)
w.stack.setCurrentWidget(w.disc)
w.disc.show_drive(str(root), True)
w.statusBar().showMessage("MY_DISC  |  4.6 MB used of 700.0 MB")
app.processEvents()
w.grab().save(str(out / "disc.png"))

w.sources.setCurrentRow(w.sources.count() - 1)
w.stack.setCurrentWidget(w.capture)
w.statusBar().showMessage("Plug the HDMI output of a disc player into a USB capture card")
app.processEvents()
w.grab().save(str(out / "capture.png"))
