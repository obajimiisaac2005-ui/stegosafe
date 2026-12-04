import os

import numpy as np
import pytest
from cryptography.exceptions import InvalidTag

import snr
import stego_core as core

CAPACITY = (882_000 - 32) // 8  # 110,246 bytes


def test_lsb_roundtrip(carrier):
    params, samples = core.read_wav_samples(carrier)
    msg = b"hello steganography " * 40
    assert core.extract_message(core.embed_message(samples, msg)) == msg


def test_embed_does_not_mutate_input(carrier):
    _, samples = core.read_wav_samples(carrier)
    original = list(samples)
    core.embed_message(samples, b"abc")
    assert samples == original


def test_max_capacity_and_overflow(carrier):
    _, samples = core.read_wav_samples(carrier)
    core.embed_message(samples, b"x" * CAPACITY)
    with pytest.raises(ValueError):
        core.embed_message(samples, b"x" * (CAPACITY + 1))


def test_wav_file_roundtrip(carrier, tmp_path):
    params, samples = core.read_wav_samples(carrier)
    out = tmp_path / "stego.wav"
    core.write_wav_samples(str(out), params, core.embed_message(samples, b"secret"))
    _, samples2 = core.read_wav_samples(str(out))
    assert core.extract_message(samples2) == b"secret"


def test_gcm_roundtrip_wrong_password_and_tamper():
    blob = core.encrypt_bytes(b"payload", "pw")
    assert core.decrypt_bytes(blob, "pw") == b"payload"
    with pytest.raises(InvalidTag):
        core.decrypt_bytes(blob, "wrong")
    tampered = bytearray(blob)
    tampered[-1] ^= 1
    with pytest.raises(InvalidTag):
        core.decrypt_bytes(bytes(tampered), "pw")


def test_snr_for_834_byte_payload_matches_reported_baseline(carrier):
    """Original run reported 105.45 dB; ~834-byte random payload should land close."""
    _, samples = core.read_wav_samples(carrier)
    payload = os.urandom(848)
    stego = core.embed_message(samples, payload)
    value = snr.calculate_snr(np.array(samples, float), np.array(stego, float))
    assert 104.0 < value < 107.0


def test_snr_at_full_capacity_is_about_84_db(carrier):
    _, samples = core.read_wav_samples(carrier)
    stego = core.embed_message(samples, os.urandom(CAPACITY))
    value = snr.calculate_snr(np.array(samples, float), np.array(stego, float))
    assert 82.0 < value < 86.0
