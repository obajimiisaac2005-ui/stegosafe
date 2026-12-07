"""Steganalysis of sequential LSB embedding.

Main detector: Westfeld-Pfitzmann chi-square "pairs of values" test, applied to
growing prefixes of the sample stream. Sequential embedding equalises the counts
of each value pair (2k, 2k+1) inside the embedded region, so the chi-square
statistic is small (p_embedded near 1) while the prefix lies inside the payload
and rises (p_embedded drops) once the prefix includes untouched cover samples.

Limitation (measured, see docs/STEGANALYSIS.md): the test only has power when
the cover's own pair counts are unbalanced (tonal, quiet, or synthetic audio).
For noisy full-range audio the pairs are already balanced and the test cannot
tell cover from stego. p-values use the Wilson-Hilferty normal approximation of
the chi-square distribution, valid for df >= ~20.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field

import numpy as np

from stegosafe.media import WavData

MIN_EXPECTED = 5.0
MIN_DF = 20
HIGH = 0.5     # p_embedded at or above this: prefix looks fully embedded
LOW = 0.01     # p_embedded below this: prefix looks like untouched cover

STATUS_TEXT = {
    "not_applicable": "Not applicable: too few distinct sample values for the chi-square test.",
    "no_signature": "No embedding signature: the start of the audio does not look LSB-embedded.",
    "ambiguous": ("Ambiguous: every prefix looks pair-balanced. Either the whole file is "
                  "embedded, or the cover's histogram is already balanced (noisy audio), "
                  "so this test cannot decide."),
    "partial": "Embedding signature found: a sequential payload appears to end in the range below.",
}


def _pair_chi_square(flat: np.ndarray):
    """Return (chi2, df, p_embedded) or None when the test is not applicable."""
    h = np.bincount(flat.astype(np.int64) + 32768, minlength=65536).astype(np.float64)
    a, b = h[0::2], h[1::2]
    e = (a + b) / 2
    keep = e >= MIN_EXPECTED
    df = int(keep.sum()) - 1
    if df < MIN_DF:
        return None
    chi = float(np.sum((a[keep] - e[keep]) ** 2 / e[keep]))
    z = ((chi / df) ** (1 / 3) - (1 - 2 / (9 * df))) / math.sqrt(2 / (9 * df))
    return chi, df, 0.5 * math.erfc(z / math.sqrt(2))


def chi_square_profile(wav: WavData, steps: int = 20) -> list:
    """p_embedded for prefixes of 1/steps, 2/steps, ... of the sample stream (None = n/a)."""
    flat = wav.samples.reshape(-1)
    out = []
    for i in range(1, steps + 1):
        r = _pair_chi_square(flat[: len(flat) * i // steps])
        out.append(None if r is None else r[2])
    return out


def lsb_block_profile(wav: WavData, blocks: int = 20) -> list:
    """Fraction of 1-bits in the LSB plane for each of `blocks` equal blocks."""
    lsb = (wav.samples.reshape(-1) & 1).astype(np.float64)
    n = len(lsb)
    return [float(lsb[n * i // blocks: n * (i + 1) // blocks].mean()) for i in range(blocks)]


def classify(profile: list):
    """Return (status, est_low, est_high); estimates are fractions of the file."""
    steps = len(profile)
    if any(p is None for p in profile):
        return "not_applicable", None, None
    if profile[0] < HIGH:
        return "no_signature", None, None
    if profile[-1] >= LOW:
        return "ambiguous", None, None
    last_high = max(i for i, p in enumerate(profile) if p >= HIGH)
    return "partial", (last_high + 1) / steps, min(1.0, (last_high + 2) / steps)


@dataclass(frozen=True)
class SteganalysisReport:
    total_samples: int
    ones_fraction: float
    block_ones: list = field(default_factory=list)
    p_values: list = field(default_factory=list)
    status: str = "not_applicable"
    est_low: float | None = None
    est_high: float | None = None


def analyze(wav: WavData, steps: int = 20) -> SteganalysisReport:
    profile = chi_square_profile(wav, steps)
    status, lo, hi = classify(profile)
    return SteganalysisReport(
        total_samples=wav.total_samples,
        ones_fraction=float((wav.samples & 1).mean()),
        block_ones=lsb_block_profile(wav, steps),
        p_values=profile, status=status, est_low=lo, est_high=hi)


def format_report(r: SteganalysisReport, snr: float | None = None) -> str:
    lines = [f"Samples analysed: {r.total_samples}",
             f"LSB ones fraction: {r.ones_fraction:.4f} (0.5000 = perfectly balanced)",
             "", "Chi-square prefix profile (p_embedded per growing prefix):"]
    steps = len(r.p_values)
    for i, p in enumerate(r.p_values, 1):
        lines.append(f"  {100 * i // steps:3d}%  " + ("n/a" if p is None else f"{p:.4f}"))
    lines += ["", STATUS_TEXT[r.status]]
    if r.status == "partial":
        lines.append(f"Payload appears to end between {100 * r.est_low:.0f}% and {100 * r.est_high:.0f}% of the file.")
    if snr is not None:
        lines += ["", f"SNR vs original: {'infinite (identical)' if snr == float('inf') else f'{snr:.2f} dB'}"]
    return "\n".join(lines)
