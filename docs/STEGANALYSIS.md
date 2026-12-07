# Steganalysis notes: sequential LSB

Method: Westfeld-Pfitzmann chi-square pairs-of-values test on growing prefixes of the sample
stream (`stegosafe.analysis.steganalysis`). Reproduce with `python research/steganalysis_sweep.py`.

Initial findings (synthetic covers, 20 s mono 44.1 kHz; re-check on real recordings):

- Pure or quiet tonal covers: sequential embedding is clearly visible. The p-value profile is
  near 1 inside the payload and falls to ~0 where the cover starts, so the payload length can
  be located to within one prefix step (5% of the file).
- Noisy full-range covers (Laplacian noise, tone plus noise): cover and stego are
  indistinguishable to this test. Pair counts are already balanced, so there is no signal.
- Per-block LSB ones fraction and adjacent-LSB agreement stay at ~0.50 for every cover tested,
  so they carry no detection power on their own.
- Very quiet audio with few distinct values: the test is not applicable.
- The original 20 s pure-tone carrier is trivially detectable. Benchmarks should use real
  recordings, not only synthetic tones.

Next steps: sample-pair / RS analysis, evaluation on real speech and music, and comparison
with key-derived (non-sequential) embedding positions.
