import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from discbox.drives import Drive, human_size, is_optical_fs


def test_human_size():
    assert human_size(512) == "512 B"
    assert human_size(700 * 1024 * 1024) == "700.0 MB"


def test_optical_fs():
    assert is_optical_fs("ISO9660")
    assert is_optical_fs("UDF")
    assert not is_optical_fs("ext4")


def test_drive_title():
    assert "no disc" in Drive("D:\\", "", False).title
    assert Drive("D:\\", "MY_CD", True).title.endswith("MY_CD")


def test_window_builds(qtbot=None):
    from PySide6.QtWidgets import QApplication

    from discbox.app import MainWindow

    app = QApplication.instance() or QApplication([])
    w = MainWindow()
    assert w.sources.count() >= 1
    assert w.sources.item(w.sources.count() - 1).text() == "HDMI capture"
    w.close()
    app.processEvents()
