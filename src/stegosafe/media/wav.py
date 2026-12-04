"""16-bit PCM WAV reading and writing."""
from __future__ import annotations

import wave
from dataclasses import dataclass

import numpy as np

from stegosafe.errors import MediaError


@dataclass(frozen=True)
class WavData:
    """Samples are int16 with shape (frames, channels)."""
    samples: np.ndarray
    sample_rate: int

    @property
    def channels(self) -> int:
        return self.samples.shape[1]

    @property
    def frames(self) -> int:
        return self.samples.shape[0]

    @property
    def total_samples(self) -> int:
        return self.samples.size


def read_wav(path: str) -> WavData:
    try:
        with wave.open(path, "rb") as wf:
            if wf.getcomptype() != "NONE":
                raise MediaError("Compressed WAV files are not supported.")
            if wf.getsampwidth() != 2:
                raise MediaError("Only 16-bit PCM WAV files are supported.")
            channels = wf.getnchannels()
            rate = wf.getframerate()
            raw = wf.readframes(wf.getnframes())
    except (wave.Error, EOFError) as exc:
        raise MediaError(f"Cannot read WAV file: {exc}") from exc
    samples = np.frombuffer(raw, dtype="<i2").astype(np.int16).reshape(-1, channels)
    return WavData(samples=samples, sample_rate=rate)


def write_wav(path: str, wav: WavData) -> None:
    with wave.open(path, "wb") as wf:
        wf.setnchannels(wav.channels)
        wf.setsampwidth(2)
        wf.setframerate(wav.sample_rate)
        wf.writeframes(np.ascontiguousarray(wav.samples, dtype="<i2").tobytes())
