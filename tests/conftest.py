import sys
import wave
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "legacy"))


@pytest.fixture(scope="session")
def carrier(tmp_path_factory):
    """Synthetic mono 16-bit 44.1 kHz 20 s half-scale tone, like the original carrier."""
    path = tmp_path_factory.mktemp("audio") / "carrier.wav"
    t = np.arange(44100 * 20) / 44100
    data = (16383 * np.sin(2 * np.pi * 440 * t)).astype(np.int16)
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(44100)
        wf.writeframes(data.tobytes())
    return str(path)
