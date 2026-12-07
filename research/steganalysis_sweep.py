"""Measure how detectable sequential LSB embedding is, across cover types and payload sizes.

Usage:  python research/steganalysis_sweep.py [carrier.wav]
Writes: research/output/sweep.csv and research/output/chi_square_profiles.png
"""
import csv
import os
import sys
from pathlib import Path

import numpy as np

from stegosafe.analysis import analyze, snr_db
from stegosafe.crypto import KdfParams
from stegosafe.media import WavData, read_wav
from stegosafe.services import hide, max_message_bytes

FAST = KdfParams(memory_cost=64, iterations=1, lanes=1)   # speed only; payload size is what matters
N = 44100 * 20
FRACTIONS = [0.01, 0.05, 0.10, 0.25, 0.50, 1.00]
OUT = Path(__file__).parent / "output"


def covers(carrier_path):
    rng = np.random.default_rng(7)
    t = np.arange(N) / 44100
    mono = lambda x: WavData(np.asarray(x).astype(np.int16).reshape(-1, 1), 44100)
    out = {}
    if carrier_path:
        out["your_carrier"] = read_wav(carrier_path)
    out["pure_tone_16k"] = mono(16383 * np.sin(2 * np.pi * 440 * t))
    out["quiet_tone"] = mono((40 * np.sin(2 * np.pi * 220 * t) + rng.normal(0, 0.8, N)).round())
    out["tone_plus_noise"] = mono(8000 * np.sin(2 * np.pi * 220 * t) + rng.normal(0, 300, N))
    out["laplace_noise"] = mono(np.clip(rng.laplace(0, 2000, N), -32768, 32767))
    return out


def main():
    carrier = sys.argv[1] if len(sys.argv) > 1 else None
    OUT.mkdir(parents=True, exist_ok=True)
    rows, profiles = [], {}
    for name, wav in covers(carrier).items():
        cap = max_message_bytes(wav)
        for frac in FRACTIONS:
            nbytes = max(1, int(cap * frac))
            stego = hide(wav, os.urandom(nbytes), "research", FAST)
            r = analyze(stego)
            ps = [p for p in r.p_values if p is not None]
            rows.append({"cover": name, "fraction": frac, "payload_bytes": nbytes,
                         "snr_db": round(snr_db(wav, stego), 2), "status": r.status,
                         "est_low": r.est_low, "est_high": r.est_high,
                         "min_p": round(min(ps), 4) if ps else "", "ones_fraction": round(r.ones_fraction, 4)})
            profiles[(name, frac)] = r.p_values
        clean = analyze(wav)
        rows.append({"cover": name, "fraction": 0.0, "payload_bytes": 0, "snr_db": "inf",
                     "status": clean.status, "est_low": "", "est_high": "", "min_p": "",
                     "ones_fraction": round(clean.ones_fraction, 4)})
    with open(OUT / "sweep.csv", "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    print(f"{'cover':16} {'frac':>5} {'bytes':>7} {'SNR dB':>8}  status")
    for r in rows:
        print(f"{r['cover']:16} {r['fraction']:5.2f} {r['payload_bytes']:7d} {str(r['snr_db']):>8}  {r['status']}")
    print(f"\nCSV written to {OUT / 'sweep.csv'}")
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        names = list(dict.fromkeys(k[0] for k in profiles))
        fig, axes = plt.subplots(1, len(names), figsize=(4 * len(names), 3.2), sharey=True)
        axes = np.atleast_1d(axes)
        for ax, name in zip(axes, names):
            for frac in (0.10, 0.50, 1.00):
                p = [np.nan if v is None else v for v in profiles[(name, frac)]]
                ax.plot(np.arange(1, len(p) + 1) / len(p), p, label=f"payload {int(frac * 100)}%")
            ax.set_title(name, fontsize=9)
            ax.set_xlabel("prefix of file")
        axes[0].set_ylabel("p_embedded")
        axes[0].legend(fontsize=7)
        fig.tight_layout()
        fig.savefig(OUT / "chi_square_profiles.png", dpi=130)
        print(f"Plot written to {OUT / 'chi_square_profiles.png'}")
    except ImportError:
        print("matplotlib not installed: skipped plot (pip install -e '.[research]')")


if __name__ == "__main__":
    main()
