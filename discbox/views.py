"""The two panels: disc contents and HDMI capture."""
from __future__ import annotations

import os
import sys

from PySide6.QtCore import QDir, QProcess, QUrl, Qt
from PySide6.QtGui import QDesktopServices
from PySide6.QtMultimedia import (
    QAudioSink,
    QAudioSource,
    QCamera,
    QMediaCaptureSession,
    QMediaDevices,
)
from PySide6.QtMultimediaWidgets import QVideoWidget
from PySide6.QtWidgets import (
    QComboBox,
    QFileSystemModel,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPlainTextEdit,
    QPushButton,
    QTreeView,
    QVBoxLayout,
    QWidget,
)

from .drives import human_size


class DiscView(QWidget):
    """Shows what is on the disc in a box."""

    def __init__(self) -> None:
        super().__init__()
        self.model = QFileSystemModel(self)
        self.model.setFilter(QDir.AllEntries | QDir.NoDotAndDotDot)
        self.tree = QTreeView()
        self.tree.setModel(self.model)
        self.tree.setSortingEnabled(True)
        self.tree.setColumnWidth(0, 320)
        self.tree.doubleClicked.connect(self._open)
        self.info = QLabel("Insert a disc")
        self.info.setAlignment(Qt.AlignCenter)
        lay = QVBoxLayout(self)
        lay.addWidget(self.info)
        lay.addWidget(self.tree)
        self.tree.hide()

    def show_drive(self, root: str, ready: bool) -> None:
        if not ready:
            self.tree.hide()
            self.info.show()
            self.info.setText(f"No disc in {root}")
            return
        idx = self.model.setRootPath(root)
        self.tree.setRootIndex(idx)
        self.info.hide()
        self.tree.show()

    def _open(self, index) -> None:
        path = self.model.filePath(index)
        if self.model.isDir(index):
            return
        if sys.platform == "win32":
            os.startfile(path)  # noqa: S606 - user asked to open this file
        else:
            QDesktopServices.openUrl(QUrl.fromLocalFile(path))

    def summary(self, root: str) -> str:
        from PySide6.QtCore import QStorageInfo

        s = QStorageInfo(root)
        if not (s.isValid() and s.isReady()):
            return ""
        used = s.bytesTotal() - s.bytesAvailable()
        return f"{s.name() or 'Disc'}  |  {human_size(used)} used of {human_size(s.bytesTotal())}"


class CaptureView(QWidget):
    """Shows the picture of an HDMI capture card, with its sound."""

    def __init__(self) -> None:
        super().__init__()
        self.video = QVideoWidget()
        self.session = QMediaCaptureSession(self)
        self.session.setVideoOutput(self.video)
        self.camera: QCamera | None = None
        self.src: QAudioSource | None = None
        self.sink: QAudioSink | None = None
        self._pipe = None

        self.devices = QComboBox()
        self.refresh_btn = QPushButton("Refresh")
        self.start_btn = QPushButton("Start")
        self.start_btn.setCheckable(True)
        top = QHBoxLayout()
        top.addWidget(QLabel("Capture device"))
        top.addWidget(self.devices, 1)
        top.addWidget(self.refresh_btn)
        top.addWidget(self.start_btn)
        lay = QVBoxLayout(self)
        lay.addLayout(top)
        lay.addWidget(self.video, 1)

        self.refresh_btn.clicked.connect(self.refresh)
        self.start_btn.toggled.connect(self._toggle)
        self.refresh()

    def refresh(self) -> None:
        self.devices.clear()
        for d in QMediaDevices.videoInputs():
            self.devices.addItem(d.description(), d)
        self.start_btn.setEnabled(self.devices.count() > 0)
        if self.devices.count() == 0:
            self.devices.addItem("No capture device found")

    def _toggle(self, on: bool) -> None:
        self.stop()
        if not on:
            self.start_btn.setText("Start")
            return
        dev = self.devices.currentData()
        if dev is None:
            self.start_btn.setChecked(False)
            return
        self.camera = QCamera(dev, self)
        self.session.setCamera(self.camera)
        self.camera.start()
        self._start_audio(dev.description())
        self.start_btn.setText("Stop")

    def _start_audio(self, video_name: str) -> None:
        """Capture cards expose their sound as a separate input, route it to the speakers."""
        inputs = QMediaDevices.audioInputs()
        match = next(
            (a for a in inputs if video_name.split()[0].lower() in a.description().lower()),
            None,
        )
        out = QMediaDevices.defaultAudioOutput()
        if match is None or out.isNull():
            return
        fmt = match.preferredFormat()
        self.src = QAudioSource(match, fmt, self)
        self.sink = QAudioSink(out, fmt, self)
        self._pipe = self.sink.start()
        src_io = self.src.start()
        src_io.readyRead.connect(lambda: self._pipe.write(src_io.readAll()))

    def stop(self) -> None:
        if self.camera:
            self.camera.stop()
            self.session.setCamera(None)
            self.camera = None
        for a in (self.src, self.sink):
            if a:
                a.stop()
        self.src = self.sink = self._pipe = None


class DiagnosticView(QWidget):
    """Tells which way of reading a disc this PC can use."""

    def __init__(self) -> None:
        super().__init__()
        self.text = QPlainTextEdit()
        self.text.setReadOnly(True)
        self.btn = QPushButton("Run check")
        self.btn.clicked.connect(self.run)
        lay = QVBoxLayout(self)
        lay.addWidget(self.btn)
        lay.addWidget(self.text)

    def run(self) -> None:
        from . import diagnostic

        self.text.setPlainText("Checking...")
        self.text.repaint()
        self.text.setPlainText(diagnostic.as_text(diagnostic.evaluate(diagnostic.gather())))


class HotspotView(QWidget):
    """Create a Wi-Fi network from the PC so a phone can join it."""

    def __init__(self) -> None:
        super().__init__()
        from . import hotspot

        self.hs = hotspot
        self.ssid = QLineEdit("DiscBox")
        self.password = QLineEdit(hotspot.new_password())
        self.start_btn = QPushButton("Start hotspot")
        self.stop_btn = QPushButton("Stop hotspot")
        self.status = QLabel("")
        self.status.setWordWrap(True)
        row = QHBoxLayout()
        row.addWidget(QLabel("Network name"))
        row.addWidget(self.ssid)
        row.addWidget(QLabel("Password"))
        row.addWidget(self.password)
        lay = QVBoxLayout(self)
        lay.addLayout(row)
        btns = QHBoxLayout()
        btns.addWidget(self.start_btn)
        btns.addWidget(self.stop_btn)
        lay.addLayout(btns)
        lay.addWidget(self.status)
        lay.addStretch(1)
        self.start_btn.clicked.connect(lambda: self._go("start"))
        self.stop_btn.clicked.connect(lambda: self._go("stop"))

    def _go(self, action: str) -> None:
        self.status.setText("Working...")
        self.status.repaint()
        try:
            ok, msg = self.hs.run(action, self.ssid.text(), self.password.text())
        except ValueError as e:
            ok, msg = False, str(e)
        self.status.setText(msg + (f"\nJoin '{self.ssid.text()}' on the phone." if ok and action == "start" else ""))


class AirPlayView(QWidget):
    """Receive an iPhone or iPad screen and sound through UxPlay."""

    def __init__(self) -> None:
        super().__init__()
        from . import airplay

        self.ap = airplay
        self.proc: QProcess | None = None
        self.name = QLineEdit("DiscBox")
        self.btn = QPushButton("Start AirPlay")
        self.btn.setCheckable(True)
        self.log = QPlainTextEdit()
        self.log.setReadOnly(True)
        self.log.setPlainText(airplay.requirements_help())
        row = QHBoxLayout()
        row.addWidget(QLabel("Name shown on the iPhone"))
        row.addWidget(self.name, 1)
        row.addWidget(self.btn)
        lay = QVBoxLayout(self)
        lay.addLayout(row)
        lay.addWidget(self.log)
        self.btn.toggled.connect(self._toggle)

    def _toggle(self, on: bool) -> None:
        if not on:
            self.stop()
            self.btn.setText("Start AirPlay")
            return
        exe = self.ap.find_uxplay()
        if not exe:
            self.log.appendPlainText("\nUxPlay was not found.")
            self.btn.setChecked(False)
            return
        self.proc = QProcess(self)
        self.proc.setProcessChannelMode(QProcess.MergedChannels)
        self.proc.readyReadStandardOutput.connect(
            lambda: self.log.appendPlainText(bytes(self.proc.readAllStandardOutput()).decode(errors="ignore").rstrip())
        )
        self.proc.start(exe, self.ap.build_args(self.name.text()))
        self.btn.setText("Stop AirPlay")
        self.log.appendPlainText(f"\nStarted {exe}. On the iPhone: Control Center > Screen Mirroring > {self.name.text()}")

    def stop(self) -> None:
        if self.proc:
            self.proc.terminate()
            self.proc.waitForFinished(2000)
            self.proc = None
