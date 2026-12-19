from __future__ import annotations

import sys

from PySide6.QtCore import QTimer
from PySide6.QtGui import QAction, QKeySequence
from PySide6.QtWidgets import (
    QApplication,
    QListWidget,
    QListWidgetItem,
    QMainWindow,
    QSplitter,
    QStackedWidget,
)

from . import __version__, drives
from .views import AirPlayView, CaptureView, DiagnosticView, DiscView, HotspotView

CAPTURE_KEY = "__capture__"
DIAG_KEY = "__diag__"
HOTSPOT_KEY = "__hotspot__"
AIRPLAY_KEY = "__airplay__"
SPECIAL = (CAPTURE_KEY, DIAG_KEY, HOTSPOT_KEY, AIRPLAY_KEY)


class MainWindow(QMainWindow):
    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle(f"DiscBox {__version__}")
        self.resize(980, 620)

        self.sources = QListWidget()
        self.sources.setMaximumWidth(260)
        self.disc = DiscView()
        self.capture = CaptureView()
        self.diag = DiagnosticView()
        self.hotspot = HotspotView()
        self.airplay = AirPlayView()
        self.stack = QStackedWidget()
        self.stack.addWidget(self.disc)
        self.stack.addWidget(self.capture)
        self.stack.addWidget(self.diag)
        self.stack.addWidget(self.hotspot)
        self.stack.addWidget(self.airplay)

        split = QSplitter()
        split.addWidget(self.sources)
        split.addWidget(self.stack)
        split.setStretchFactor(1, 1)
        self.setCentralWidget(split)

        self._build_menu()
        self.sources.currentItemChanged.connect(self._select)
        self._known: list[drives.Drive] | None = None
        self.rescan()
        timer = QTimer(self)
        timer.timeout.connect(self.rescan)
        timer.start(2000)

    def _build_menu(self) -> None:
        m = self.menuBar().addMenu("&Disc")
        eject = QAction("Eject", self, shortcut="Ctrl+E", triggered=self._eject)
        full = QAction("Fullscreen", self, shortcut=QKeySequence("F11"), triggered=self._fullscreen)
        quit_ = QAction("Quit", self, shortcut="Ctrl+Q", triggered=self.close)
        for a in (eject, full, quit_):
            m.addAction(a)

    def rescan(self) -> None:
        found = drives.list_optical_drives()
        if found == self._known:
            return
        self._known = found
        current = self._current_key()
        self.sources.blockSignals(True)
        self.sources.clear()
        for d in found:
            it = QListWidgetItem(d.title)
            it.setData(256, d.root)
            self.sources.addItem(it)
        cap = QListWidgetItem("HDMI capture")
        cap.setData(256, CAPTURE_KEY)
        self.sources.addItem(cap)
        for label, k in (("iPhone AirPlay", AIRPLAY_KEY), ("Wi-Fi hotspot", HOTSPOT_KEY)):
            extra = QListWidgetItem(label)
            extra.setData(256, k)
            self.sources.addItem(extra)
        diag = QListWidgetItem("Diagnostic")
        diag.setData(256, DIAG_KEY)
        self.sources.addItem(diag)
        self.sources.blockSignals(False)
        keys = [self.sources.item(i).data(256) for i in range(self.sources.count())]
        self.sources.setCurrentRow(keys.index(current) if current in keys else 0)
        self._select(self.sources.currentItem())

    def _current_key(self) -> str | None:
        it = self.sources.currentItem()
        return it.data(256) if it else None

    def _select(self, item) -> None:
        if item is None:
            return
        key = item.data(256)
        if key == AIRPLAY_KEY:
            self.stack.setCurrentWidget(self.airplay)
            self.statusBar().showMessage("Mirror an iPhone or iPad screen and its sound")
            return
        if key == HOTSPOT_KEY:
            self.stack.setCurrentWidget(self.hotspot)
            self.statusBar().showMessage("Create a Wi-Fi network from this PC")
            return
        if key == DIAG_KEY:
            self.stack.setCurrentWidget(self.diag)
            self.statusBar().showMessage("Which way of reading a disc fits this PC")
            return
        if key == CAPTURE_KEY:
            self.stack.setCurrentWidget(self.capture)
            self.statusBar().showMessage("Plug the HDMI output of a disc player into a USB capture card")
            return
        d = next((x for x in (self._known or []) if x.root == key), None)
        self.stack.setCurrentWidget(self.disc)
        if d:
            self.disc.show_drive(d.root, d.ready)
            self.statusBar().showMessage(self.disc.summary(d.root))

    def _eject(self) -> None:
        key = self._current_key()
        if key and key not in SPECIAL and not drives.eject(key):
            self.statusBar().showMessage("Eject is only supported on Windows", 3000)

    def _fullscreen(self) -> None:
        self.showNormal() if self.isFullScreen() else self.showFullScreen()

    def closeEvent(self, e) -> None:
        self.capture.stop()
        self.airplay.stop()
        super().closeEvent(e)


def main() -> int:
    app = QApplication(sys.argv)
    app.setApplicationName("DiscBox")
    win = MainWindow()
    win.show()
    return app.exec()
