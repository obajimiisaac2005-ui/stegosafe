import os
import struct

import numpy as np
import pytest

import stego_core as legacy
from stegosafe.errors import CapacityError
from stegosafe.media import WavData, read_wav, write_wav
from stegosafe.steganography import capacity_bytes, embed_bytes, extract_bytes


def make_wav(frames=1000, channels=1, seed=0):
    rng = np.random.default_rng(seed)
    samples = rng.integers(-20000, 20000, size=(frames, channels)).astype(np.int16)
    return WavData(samples=samples, sample_rate=44100)


def test_roundtrip_mono_and_stereo():
    for ch in (1, 2):
        wav = make_wav(channels=ch)
        data = os.urandom(100)
        assert extract_bytes(embed_bytes(wav, data), 100) == data


def test_embed_does_not_mutate_and_only_changes_lsbs():
    wav = make_wav()
    before = wav.samples.copy()
    out = embed_bytes(wav, os.urandom(50))
    assert np.array_equal(wav.samples, before)
    assert np.all(np.abs(out.samples.astype(int) - before.astype(int)) <= 1)
    assert np.array_equal(out.samples >> 1, before >> 1)
    assert out.sample_rate == wav.sample_rate and out.samples.shape == before.shape


def test_extreme_sample_values_survive():
    s = np.array([[-32768], [32767], [-1], [0]] * 8, dtype=np.int16)
    wav = WavData(samples=s, sample_rate=8000)
    data = b"\xa5\x5a\xff\x00"
    assert extract_bytes(embed_bytes(wav, data), 4) == data
    assert embed_bytes(wav, data).samples.dtype == np.int16


def test_capacity_limits():
    wav = make_wav(frames=800, channels=2)   # 1600 samples -> 200 bytes
    assert capacity_bytes(wav) == 200
    embed_bytes(wav, b"x" * 200)
    with pytest.raises(CapacityError):
        embed_bytes(wav, b"x" * 201)
    with pytest.raises(CapacityError):
        extract_bytes(wav, 201)


def test_bit_layout_matches_legacy_engine():
    """New engine bytes == legacy engine with its 32-bit big-endian length prefix."""
    wav = make_wav(frames=2000)
    msg = os.urandom(120)
    new = embed_bytes(wav, struct.pack(">I", len(msg)) + msg)
    old = legacy.embed_message(wav.samples.reshape(-1).tolist(), msg)
    assert new.samples.reshape(-1).tolist() == old


def test_wav_file_io_roundtrip(tmp_path):
    wav = make_wav(channels=2)
    p = str(tmp_path / "a.wav")
    write_wav(p, wav)
    back = read_wav(p)
    assert np.array_equal(back.samples, wav.samples)
    assert back.sample_rate == 44100 and back.channels == 2
