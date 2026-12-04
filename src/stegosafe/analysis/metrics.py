"""Audio quality metrics."""
from __future__ import annotations

import numpy as np

from stegosafe.media import WavData


def snr_db(original: WavData, modified: WavData) -> float:
    """SNR in dB between two equal-shaped signals. Returns inf if identical."""
    if original.samples.shape != modified.samples.shape:
        raise ValueError("Signals must have the same shape.")
    a = original.samples.astype(np.float64)
    b = modified.samples.astype(np.float64)
    noise = np.mean((a - b) ** 2)
    if noise == 0:
        return float("inf")
    return float(10 * np.log10(np.mean(a ** 2) / noise))
