"""Sequential LSB engine.

One bit per sample, starting at sample 0, MSB-first, over the interleaved
sample order (L R L R ... for stereo). This matches the legacy prototype's bit
layout; there is no length header at this layer because the payload container
carries its own length.
"""
from __future__ import annotations

import numpy as np

from stegosafe.errors import CapacityError
from stegosafe.media import WavData


def capacity_bytes(wav: WavData) -> int:
    """Raw capacity: total samples // 8."""
    return wav.total_samples // 8


def embed_bytes(wav: WavData, data: bytes) -> WavData:
    """Return a new WavData with `data` written into the LSBs. Input is not modified."""
    if len(data) > capacity_bytes(wav):
        raise CapacityError(
            f"Need {len(data)} bytes but the audio holds only {capacity_bytes(wav)}.")
    bits = np.unpackbits(np.frombuffer(data, dtype=np.uint8)).astype(np.int16)
    flat = wav.samples.reshape(-1).copy()
    n = bits.size
    flat[:n] = (flat[:n] & np.int16(-2)) | bits
    return WavData(samples=flat.reshape(wav.samples.shape), sample_rate=wav.sample_rate)


def extract_bytes(wav: WavData, n_bytes: int) -> bytes:
    """Read `n_bytes` back out of the LSBs."""
    if n_bytes < 0 or n_bytes > capacity_bytes(wav):
        raise CapacityError("Requested more bytes than the audio can hold.")
    flat = wav.samples.reshape(-1)
    bits = (flat[: n_bytes * 8] & 1).astype(np.uint8)
    return np.packbits(bits).tobytes()
