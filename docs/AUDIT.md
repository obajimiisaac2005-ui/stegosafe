# Phase 1 audit: legacy prototype

Findings (verified 4 Dec 2026):

- Carrier `lsb_carrier_20s.wav`: mono, 16-bit PCM, 44.1 kHz, 20 s, 882,000 samples.
  It is a synthetic half-scale tone (peak 16383, RMS 11584), not recorded audio.
- Raw capacity 110,250 bytes (882,000 / 8). Usable with 32-bit length header: 110,246 bytes.
- Legacy embedding: 1 bit per sample, sequential from sample 0, MSB-first,
  32-bit big-endian length prefix.
- Upgraded crypto in `stego_core.py`: AES-256-GCM, PBKDF2-HMAC-SHA256 (200k iterations),
  layout salt(16) || nonce(12) || ciphertext+tag.
- Original crypto demo (`changetobinary.py`): AES-128-CBC (16-byte key), not AES-256.
- Reported 105.45 dB SNR matches an ~834-byte payload (848 bytes after CBC padding),
  predicted 105.41 to 105.48 dB. At full capacity SNR is about 84 dB.
- Pipeline order in the prototype (embed, then encrypt whole WAV) outputs a .bin file,
  not a stego audio file. The StegoSafe design is encrypt payload, then embed, output WAV.
- Stereo is not handled explicitly (interleaved samples treated as one flat array).
- Temp files hold plaintext WAVs (GUI and decryptedaudio.py).

Open items: verify exact SNR and extraction on the original `lsb_stego_output.wav`;
cross-check the dissertation's AES-256 claim.
