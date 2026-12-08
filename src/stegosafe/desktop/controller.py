"""Qt-free logic behind the desktop app (and the CLI analyze command)."""
from __future__ import annotations

import os
from dataclasses import dataclass

from stegosafe.analysis import analyze, format_report, snr_db
from stegosafe.media import read_wav, write_wav
from stegosafe.services import OVERHEAD, hide, max_message_bytes, reveal


@dataclass(frozen=True)
class CarrierInfo:
    path: str
    channels: int
    sample_rate: int
    seconds: float
    max_message_bytes: int

    def describe(self) -> str:
        ch = "mono" if self.channels == 1 else f"{self.channels} channels"
        return (f"{self.seconds:.1f} s, {ch}, {self.sample_rate} Hz. "
                f"Room for {self.max_message_bytes} bytes of message "
                f"({OVERHEAD} bytes reserved for encryption overhead).")


@dataclass(frozen=True)
class HideResult:
    message_bytes: int
    snr_db: float
    output_path: str


def inspect_carrier(path: str) -> CarrierInfo:
    wav = read_wav(path)
    return CarrierInfo(path, wav.channels, wav.sample_rate,
                       wav.frames / wav.sample_rate, max_message_bytes(wav))


def validate_hide_inputs(info, message: str, pw: str, pw2: str) -> str | None:
    """Return an error message, or None when the inputs are fine."""
    if info is None:
        return "Choose a valid 16-bit PCM WAV carrier first."
    if not message:
        return "Enter a message to hide."
    if len(message.encode("utf-8")) > info.max_message_bytes:
        return f"Message is too large: this carrier holds at most {info.max_message_bytes} bytes."
    if not pw:
        return "Enter a password."
    if pw != pw2:
        return "Passwords do not match."
    return None


def run_hide(carrier: str, output: str, message: bytes, password: str) -> HideResult:
    if os.path.abspath(carrier) == os.path.abspath(output):
        raise ValueError("Output file must be different from the carrier.")
    wav = read_wav(carrier)
    stego = hide(wav, message, password)
    write_wav(output, stego)
    return HideResult(len(message), snr_db(wav, stego), output)


def run_reveal(path: str, password: str) -> bytes:
    return reveal(read_wav(path), password)


def run_analyze(path: str, original: str | None = None) -> str:
    wav = read_wav(path)
    snr = None
    if original:
        orig = read_wav(original)
        if orig.samples.shape != wav.samples.shape:
            raise ValueError("Original and analysed files must have the same length and channels.")
        snr = snr_db(orig, wav)
    return format_report(analyze(wav), snr)
