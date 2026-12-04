import os
import wave

import numpy as np
import pytest

from stegosafe.analysis import snr_db
from stegosafe.crypto import KdfParams
from stegosafe.errors import (AuthenticationError, CapacityError, ContainerError,
                              MediaError)
from stegosafe.media import WavData, read_wav
from stegosafe.services import (OVERHEAD, hide, hide_file, max_message_bytes, reveal,
                                reveal_file)

FAST = KdfParams(memory_cost=64, iterations=1, lanes=1)


def noise_wav(frames=20000, channels=1):
    rng = np.random.default_rng(1)
    return WavData(rng.integers(-8000, 8000, (frames, channels)).astype(np.int16), 44100)


def test_roundtrip_message():
    wav = noise_wav()
    stego = hide(wav, "héllo wörld".encode(), "pw", FAST)
    assert reveal(stego, "pw").decode() == "héllo wörld"


def test_roundtrip_stereo():
    wav = noise_wav(channels=2)
    assert reveal(hide(wav, b"stereo", "pw", FAST), "pw") == b"stereo"


def test_wrong_password_and_clean_audio():
    wav = noise_wav()
    stego = hide(wav, b"secret", "right", FAST)
    with pytest.raises(AuthenticationError):
        reveal(stego, "wrong")
    with pytest.raises(ContainerError):
        reveal(wav, "right")          # no hidden data


def test_tamper_with_audio_detected():
    wav = noise_wav()
    stego = hide(wav, b"secret message", "pw", FAST)
    flat = stego.samples.reshape(-1).copy()
    flat[8 * 60 + 3] ^= 1             # flip a payload bit
    tampered = WavData(flat.reshape(stego.samples.shape), stego.sample_rate)
    with pytest.raises(AuthenticationError):
        reveal(tampered, "pw")


def test_max_message_size_exact():
    wav = noise_wav(frames=2000)       # 250 bytes raw
    m = max_message_bytes(wav)
    assert m == 250 - OVERHEAD == 190
    assert reveal(hide(wav, b"x" * m, "pw", FAST), "pw") == b"x" * m
    with pytest.raises(CapacityError):
        hide(wav, b"x" * (m + 1), "pw", FAST)


def test_audio_too_short():
    tiny = WavData(np.zeros((10, 1), dtype=np.int16), 8000)
    assert max_message_bytes(tiny) == 0
    with pytest.raises(ContainerError):
        reveal(tiny, "pw")


def test_file_roundtrip_with_real_style_carrier(carrier, tmp_path):
    out = str(tmp_path / "stego.wav")
    hide_file(carrier, out, b"file level", "pw", FAST)
    assert reveal_file(out, "pw") == b"file level"
    a, b = read_wav(carrier), read_wav(out)
    assert a.sample_rate == b.sample_rate and a.samples.shape == b.samples.shape


def test_snr_matches_legacy_baseline(carrier):
    """834-byte message (the original demo size) on the 20 s carrier: ~105 dB."""
    wav = read_wav(carrier)
    stego = hide(wav, os.urandom(834), "pw", FAST)
    assert 103.0 < snr_db(wav, stego) < 107.0


def test_snr_at_full_capacity_about_84_db(carrier):
    wav = read_wav(carrier)
    stego = hide(wav, os.urandom(max_message_bytes(wav)), "pw", FAST)
    assert 82.0 < snr_db(wav, stego) < 86.0


def test_snr_identical_and_shape_mismatch():
    wav = noise_wav()
    assert snr_db(wav, wav) == float("inf")
    with pytest.raises(ValueError):
        snr_db(wav, noise_wav(frames=100))


def test_rejects_non_16bit_and_garbage_files(tmp_path):
    p = str(tmp_path / "8bit.wav")
    with wave.open(p, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(1)
        wf.setframerate(8000)
        wf.writeframes(bytes(100))
    with pytest.raises(MediaError):
        read_wav(p)
    junk = tmp_path / "junk.wav"
    junk.write_bytes(b"not a wav file")
    with pytest.raises(MediaError):
        read_wav(str(junk))
