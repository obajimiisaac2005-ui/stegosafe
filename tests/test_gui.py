import os

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
pytest.importorskip("PySide6")

from PySide6.QtWidgets import QApplication  # noqa: E402

from stegosafe.desktop.app import MainWindow  # noqa: E402


@pytest.fixture(scope="module")
def app():
    return QApplication.instance() or QApplication([])


def test_window_has_three_tabs(app):
    assert MainWindow(sync=True).tabs.count() == 3


def test_hide_validation_and_roundtrip(app, carrier, tmp_path):
    win = MainWindow(sync=True)
    win.do_hide(str(tmp_path / "x.wav"))
    assert "carrier" in win.hide_status.text().lower()

    win.hide_carrier.setText(carrier)
    win.refresh_carrier()
    assert "110190" in win.hide_info.text()
    win.hide_message.setPlainText("gui secret")
    assert win.hide_usage.text() == "10 / 110190 bytes"
    win.hide_pw.setText("pw1")
    win.hide_pw2.setText("pw2")
    win.do_hide(str(tmp_path / "x.wav"))
    assert "match" in win.hide_status.text()

    out = str(tmp_path / "stego.wav")
    win.hide_pw2.setText("pw1")
    win.do_hide(out)
    assert "Hidden 10 bytes" in win.hide_status.text()
    assert win.hide_pw.text() == "" and win.hide_btn.isEnabled()

    win.reveal_file.setText(out)
    win.reveal_pw.setText("wrong")
    win.do_reveal()
    assert win.reveal_status.text().startswith("Failed")
    assert not win.reveal_save.isEnabled()
    win.reveal_pw.setText("pw1")
    win.do_reveal()
    assert win.reveal_output.toPlainText() == "gui secret"
    assert win.reveal_save.isEnabled()
    win.save_revealed(str(tmp_path / "raw.bin"))
    assert (tmp_path / "raw.bin").read_bytes() == b"gui secret"


def test_analyze_tab(app, carrier):
    win = MainWindow(sync=True)
    win.do_analyze()
    assert win.analyze_status.text().startswith("Choose")
    win.analyze_file.setText(carrier)
    win.do_analyze()
    assert "Chi-square prefix profile" in win.analyze_output.toPlainText()
