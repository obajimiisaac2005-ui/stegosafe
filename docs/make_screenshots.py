"""Regenerate the README screenshots:  python docs/make_screenshots.py"""
import os
import wave
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import numpy as np
from PySide6.QtWidgets import QApplication

from stegosafe.desktop.app import MainWindow

OUT = Path(__file__).parent / "images"
OUT.mkdir(exist_ok=True)
app = QApplication.instance() or QApplication([])

os.makedirs("/tmp/stegosafe-demo", exist_ok=True)
if True:
    tmp = "/tmp/stegosafe-demo"
    carrier, stego = os.path.join(tmp, "carrier.wav"), os.path.join(tmp, "stego.wav")
    rng = np.random.default_rng(3)
    t = np.arange(44100 * 20) / 44100
    x = (6000 * np.sin(2 * np.pi * 220 * t) + rng.normal(0, 400, t.size)).astype(np.int16)
    with wave.open(carrier, "wb") as wf:
        wf.setnchannels(1); wf.setsampwidth(2); wf.setframerate(44100)
        wf.writeframes(x.tobytes())

    win = MainWindow(sync=True)
    win.resize(760, 560)
    win.show()

    win.hide_carrier.setText(carrier)
    win.refresh_carrier()
    win.hide_message.setPlainText("Meet at the old bridge at 9. Bring the documents.")
    win.hide_pw.setText("demo-password")
    win.hide_pw2.setText("demo-password")
    win.do_hide(stego)
    app.processEvents()
    win.tabs.setCurrentIndex(0)
    win.grab().save(str(OUT / "gui-hide.png"))

    win.reveal_file.setText(stego)
    win.reveal_pw.setText("demo-password")
    win.do_reveal()
    win.tabs.setCurrentIndex(1)
    app.processEvents()
    win.grab().save(str(OUT / "gui-reveal.png"))

    win.analyze_file.setText(stego)
    win.analyze_orig.setText(carrier)
    win.do_analyze()
    win.tabs.setCurrentIndex(2)
    app.processEvents()
    win.grab().save(str(OUT / "gui-analyze.png"))
print("Screenshots written to", OUT)
