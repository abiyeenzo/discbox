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
    assert [w.sources.item(i).text() for i in range(w.sources.count())][-4:] == ["HDMI capture", "iPhone AirPlay", "Wi-Fi hotspot", "Diagnostic"]
    w.close()
    app.processEvents()


def test_diagnostic_no_hardware():
    from discbox.diagnostic import Inventory, evaluate

    levels = {f.title: f.level for f in evaluate(Inventory())}
    assert levels["No video input at all"] == "warn"
    assert levels["No optical drive on this PC"] == "info"


def test_diagnostic_capture_card():
    from discbox.diagnostic import Inventory, evaluate

    inv = Inventory(optical=[("D:\\", True)], video_inputs=["USB3.0 HDMI Capture", "Integrated Webcam"])
    titles = {f.title: f.level for f in evaluate(inv)}
    assert titles["Capture device found"] == "ok"
    assert titles["Cameras found"] == "info"
    assert titles["Optical drive with a disc"] == "ok"


def test_hotspot_script_validation():
    import pytest

    from discbox import hotspot

    assert "StartTetheringAsync" in hotspot.build_script("start", "DiscBox", "abcdefgh12")
    assert "StopTetheringAsync" in hotspot.build_script("stop")
    for bad in ("a'; calc; '", "x y", ""):
        with pytest.raises(ValueError):
            hotspot.build_script("start", bad, "abcdefgh12")
    with pytest.raises(ValueError):
        hotspot.build_script("start", "ok", "short")
    assert len(hotspot.new_password()) == 10


def test_airplay_args():
    from discbox import airplay

    assert airplay.build_args("My PC; rm") == ["-n", "My PC rm", "-nh"]
