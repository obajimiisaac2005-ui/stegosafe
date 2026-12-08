"""StegoSafe desktop app (PySide6): Hide, Reveal and Analyze tabs."""
from __future__ import annotations

import sys

from PySide6.QtCore import QObject, QRunnable, QThreadPool, Signal
from PySide6.QtWidgets import (QApplication, QFileDialog, QFormLayout, QHBoxLayout, QLabel,
                               QLineEdit, QMainWindow, QPlainTextEdit, QPushButton, QTabWidget,
                               QVBoxLayout, QWidget)

from stegosafe.desktop import controller as ctl


class _Signals(QObject):
    done = Signal(object)
    failed = Signal(str)


class _Worker(QRunnable):
    def __init__(self, fn, args):
        super().__init__()
        self.fn, self.args, self.signals = fn, args, _Signals()

    def run(self):
        try:
            self.signals.done.emit(self.fn(*self.args))
        except Exception as exc:   # surfaced to the user in the status label
            self.signals.failed.emit(str(exc))


def _password_field() -> QLineEdit:
    f = QLineEdit()
    f.setEchoMode(QLineEdit.EchoMode.Password)
    return f


class MainWindow(QMainWindow):
    def __init__(self, sync: bool = False):
        super().__init__()
        self.sync = sync            # run work inline (used by tests)
        self.setWindowTitle("StegoSafe")
        self.resize(760, 600)
        self._info = None
        self._revealed = b""
        self._workers = []
        self.tabs = QTabWidget()
        self.setCentralWidget(self.tabs)
        self.tabs.addTab(self._build_hide(), "Hide")
        self.tabs.addTab(self._build_reveal(), "Reveal")
        self.tabs.addTab(self._build_analyze(), "Analyze")

    # ---------- shared helpers ----------
    def _file_row(self, edit: QLineEdit, title: str, on_chosen=None, save=False):
        btn = QPushButton("Browse...")

        def pick():
            if save:
                path, _ = QFileDialog.getSaveFileName(self, title, "", "WAV files (*.wav)")
            else:
                path, _ = QFileDialog.getOpenFileName(self, title, "", "WAV files (*.wav)")
            if path:
                edit.setText(path)
                if on_chosen:
                    on_chosen()
        btn.clicked.connect(pick)
        row = QHBoxLayout()
        row.addWidget(edit)
        row.addWidget(btn)
        return row

    def _run(self, fn, args, on_done, on_fail):
        if self.sync:
            try:
                result = fn(*args)
            except Exception as exc:
                on_fail(str(exc))
            else:
                on_done(result)
            return
        worker = _Worker(fn, args)
        worker.signals.done.connect(on_done)
        worker.signals.failed.connect(on_fail)
        self._workers.append(worker)
        QThreadPool.globalInstance().start(worker)

    @staticmethod
    def _status(label: QLabel, text: str, error: bool = False):
        label.setStyleSheet("color: #b00020;" if error else "color: #1b5e20;")
        label.setText(text)

    # ---------- Hide tab ----------
    def _build_hide(self) -> QWidget:
        w = QWidget()
        form = QFormLayout(w)
        self.hide_carrier = QLineEdit()
        self.hide_carrier.editingFinished.connect(self.refresh_carrier)
        form.addRow("Carrier WAV:", self._file_row(self.hide_carrier, "Select carrier WAV",
                                                   self.refresh_carrier))
        self.hide_info = QLabel("No carrier selected.")
        self.hide_info.setWordWrap(True)
        form.addRow("", self.hide_info)
        self.hide_message = QPlainTextEdit()
        self.hide_message.textChanged.connect(self._update_usage)
        form.addRow("Message:", self.hide_message)
        self.hide_usage = QLabel("")
        form.addRow("", self.hide_usage)
        self.hide_pw, self.hide_pw2 = _password_field(), _password_field()
        form.addRow("Password:", self.hide_pw)
        form.addRow("Confirm password:", self.hide_pw2)
        self.hide_btn = QPushButton("Hide message...")
        self.hide_btn.clicked.connect(self.on_hide_clicked)
        form.addRow("", self.hide_btn)
        self.hide_status = QLabel("")
        self.hide_status.setWordWrap(True)
        form.addRow("", self.hide_status)
        return w

    def refresh_carrier(self):
        path = self.hide_carrier.text().strip()
        if not path:
            self._info = None
            self.hide_info.setText("No carrier selected.")
            return
        try:
            self._info = ctl.inspect_carrier(path)
            self.hide_info.setText(self._info.describe())
        except Exception as exc:
            self._info = None
            self.hide_info.setText(f"Cannot use this file: {exc}")
        self._update_usage()

    def _update_usage(self):
        if self._info:
            used = len(self.hide_message.toPlainText().encode("utf-8"))
            self.hide_usage.setText(f"{used} / {self._info.max_message_bytes} bytes")
        else:
            self.hide_usage.setText("")

    def on_hide_clicked(self):
        err = self._hide_error()
        if err:
            return self._status(self.hide_status, err, True)
        out, _ = QFileDialog.getSaveFileName(self, "Save stego WAV as", "", "WAV files (*.wav)")
        if out:
            self.do_hide(out)

    def _hide_error(self):
        return ctl.validate_hide_inputs(self._info, self.hide_message.toPlainText(),
                                        self.hide_pw.text(), self.hide_pw2.text())

    def do_hide(self, out_path: str):
        err = self._hide_error()
        if err:
            return self._status(self.hide_status, err, True)
        self.hide_btn.setEnabled(False)
        self._status(self.hide_status, "Encrypting and embedding...")
        message = self.hide_message.toPlainText().encode("utf-8")

        def done(res):
            self.hide_btn.setEnabled(True)
            self.hide_pw.clear()
            self.hide_pw2.clear()
            self._status(self.hide_status,
                         f"Hidden {res.message_bytes} bytes. SNR {res.snr_db:.2f} dB. Saved to {res.output_path}")

        def failed(msg):
            self.hide_btn.setEnabled(True)
            self._status(self.hide_status, f"Failed: {msg}", True)

        self._run(ctl.run_hide, (self._info.path, out_path, message, self.hide_pw.text()), done, failed)

    # ---------- Reveal tab ----------
    def _build_reveal(self) -> QWidget:
        w = QWidget()
        form = QFormLayout(w)
        self.reveal_file = QLineEdit()
        form.addRow("Stego WAV:", self._file_row(self.reveal_file, "Select stego WAV"))
        self.reveal_pw = _password_field()
        form.addRow("Password:", self.reveal_pw)
        self.reveal_btn = QPushButton("Reveal message")
        self.reveal_btn.clicked.connect(self.do_reveal)
        form.addRow("", self.reveal_btn)
        self.reveal_output = QPlainTextEdit()
        self.reveal_output.setReadOnly(True)
        form.addRow("Message:", self.reveal_output)
        self.reveal_save = QPushButton("Save raw bytes...")
        self.reveal_save.setEnabled(False)
        self.reveal_save.clicked.connect(self.on_save_clicked)
        form.addRow("", self.reveal_save)
        self.reveal_status = QLabel("")
        self.reveal_status.setWordWrap(True)
        form.addRow("", self.reveal_status)
        return w

    def do_reveal(self):
        path, pw = self.reveal_file.text().strip(), self.reveal_pw.text()
        if not path or not pw:
            return self._status(self.reveal_status, "Choose a WAV file and enter the password.", True)
        self.reveal_btn.setEnabled(False)
        self._status(self.reveal_status, "Decrypting...")

        def done(data):
            self.reveal_btn.setEnabled(True)
            self._revealed = data
            self.reveal_output.setPlainText(data.decode("utf-8", errors="replace"))
            self.reveal_save.setEnabled(True)
            self.reveal_pw.clear()
            self._status(self.reveal_status, f"Recovered {len(data)} bytes.")

        def failed(msg):
            self.reveal_btn.setEnabled(True)
            self.reveal_output.clear()
            self.reveal_save.setEnabled(False)
            self._status(self.reveal_status, f"Failed: {msg}", True)

        self._run(ctl.run_reveal, (path, pw), done, failed)

    def on_save_clicked(self):
        path, _ = QFileDialog.getSaveFileName(self, "Save recovered bytes", "", "All files (*)")
        if path:
            self.save_revealed(path)

    def save_revealed(self, path: str):
        with open(path, "wb") as fh:
            fh.write(self._revealed)
        self._status(self.reveal_status, f"Saved {len(self._revealed)} bytes to {path}")

    # ---------- Analyze tab ----------
    def _build_analyze(self) -> QWidget:
        w = QWidget()
        lay = QVBoxLayout(w)
        form = QFormLayout()
        self.analyze_file = QLineEdit()
        self.analyze_orig = QLineEdit()
        form.addRow("WAV to analyse:", self._file_row(self.analyze_file, "Select WAV to analyse"))
        form.addRow("Original (optional, for SNR):", self._file_row(self.analyze_orig, "Select original WAV"))
        lay.addLayout(form)
        self.analyze_btn = QPushButton("Analyse")
        self.analyze_btn.clicked.connect(self.do_analyze)
        lay.addWidget(self.analyze_btn)
        self.analyze_output = QPlainTextEdit()
        self.analyze_output.setReadOnly(True)
        lay.addWidget(self.analyze_output)
        self.analyze_status = QLabel("")
        self.analyze_status.setWordWrap(True)
        lay.addWidget(self.analyze_status)
        return w

    def do_analyze(self):
        path = self.analyze_file.text().strip()
        if not path:
            return self._status(self.analyze_status, "Choose a WAV file to analyse.", True)
        self.analyze_btn.setEnabled(False)
        self._status(self.analyze_status, "Analysing...")

        def done(text):
            self.analyze_btn.setEnabled(True)
            self.analyze_output.setPlainText(text)
            self._status(self.analyze_status, "Done.")

        def failed(msg):
            self.analyze_btn.setEnabled(True)
            self._status(self.analyze_status, f"Failed: {msg}", True)

        self._run(ctl.run_analyze, (path, self.analyze_orig.text().strip() or None), done, failed)


def main() -> int:
    app = QApplication.instance() or QApplication(sys.argv)
    win = MainWindow()
    win.show()
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
