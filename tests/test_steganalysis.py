import os

import numpy as np

from stegosafe.analysis import analyze, chi_square_profile, classify, format_report
from stegosafe.crypto import KdfParams
from stegosafe.media import WavData, read_wav
from stegosafe.services import hide, max_message_bytes

FAST = KdfParams(memory_cost=64, iterations=1, lanes=1)


def quiet_tone(n=882000):
    rng = np.random.default_rng(1)
    t = np.arange(n) / 44100
    x = (40 * np.sin(2 * np.pi * 220 * t) + rng.normal(0, 0.8, n)).round().astype(np.int16)
    return WavData(x.reshape(-1, 1), 44100)


def laplace_noise(n=882000):
    rng = np.random.default_rng(0)
    x = np.clip(rng.laplace(0, 2000, size=n), -32768, 32767).astype(np.int16)
    return WavData(x.reshape(-1, 1), 44100)


def test_clean_pure_tone_shows_no_signature(carrier):
    r = analyze(read_wav(carrier))
    assert r.status == "no_signature"


def test_partial_sequential_embedding_is_located(carrier):
    wav = read_wav(carrier)
    cap = max_message_bytes(wav) + 60
    for nbytes in (10_000, 50_000):
        stego = hide(wav, os.urandom(nbytes), "pw", FAST)
        r = analyze(stego)
        true_frac = (nbytes + 60) / cap
        assert r.status == "partial"
        assert r.est_low - 0.051 <= true_frac <= r.est_high + 0.051


def test_full_capacity_is_ambiguous(carrier):
    wav = read_wav(carrier)
    r = analyze(hide(wav, os.urandom(max_message_bytes(wav)), "pw", FAST))
    assert r.status == "ambiguous"
    assert abs(r.ones_fraction - 0.5) < 0.01


def test_quiet_tonal_cover_is_detectable():
    wav = quiet_tone()
    assert analyze(wav).status == "no_signature"
    r = analyze(hide(wav, os.urandom(50_000), "pw", FAST))
    assert r.status == "partial" and 0.35 <= r.est_high <= 0.55


def test_noisy_cover_defeats_the_test():
    """Documented limitation: cover and stego look identical to chi-square."""
    wav = laplace_noise()
    stego = hide(wav, os.urandom(50_000), "pw", FAST)
    for w in (wav, stego):
        assert min(chi_square_profile(w)) > 0.5
        assert analyze(w).status == "ambiguous"


def test_not_applicable_for_very_quiet_audio():
    rng = np.random.default_rng(2)
    wav = WavData(np.round(rng.normal(0, 3, 200000)).astype(np.int16).reshape(-1, 1), 44100)
    assert analyze(wav).status == "not_applicable"


def test_classify_unit():
    assert classify([None, 1.0])[0] == "not_applicable"
    assert classify([0.0, 0.0])[0] == "no_signature"
    assert classify([1.0, 0.9])[0] == "ambiguous"
    assert classify([1.0, 1.0, 0.0, 0.0]) == ("partial", 0.5, 0.75)


def test_report_text_mentions_status_and_snr():
    wav = quiet_tone(100000)
    text = format_report(analyze(wav), snr=105.4)
    assert "Chi-square prefix profile" in text and "105.40 dB" in text
