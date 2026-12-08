# StegoSafe

[![tests](https://github.com/obajimiisaac2005-ui/stegosafe/actions/workflows/tests.yml/badge.svg)](https://github.com/obajimiisaac2005-ui/stegosafe/actions/workflows/tests.yml)
![licence](https://img.shields.io/badge/licence-MPL--2.0-blue)

Open-source audio steganography with authenticated encryption, plus a small research
toolkit for measuring how detectable the hiding is. Python, with a command-line tool and a
PySide6 desktop app.

A message is encrypted first (Argon2id + AES-256-GCM), then the encrypted container is hidden
in the least significant bits of a 16-bit PCM WAV file. The output is still a normal,
playable WAV.

![Hide tab](docs/images/gui-hide.png)

## Features

- **Hide / reveal** text or any file's bytes in a WAV carrier, protected by a password.
- **Tamper detection:** a wrong password or any modified byte fails authentication.
- **Capacity calculator:** the app shows how many bytes a carrier can hold.
- **Steganalysis tools:** a chi-square prefix test, LSB statistics and SNR, with a research
  sweep that compares cover types and payload sizes.
- Desktop app (Hide, Reveal, Analyze tabs) and CLI.

## Install

```bash
git clone https://github.com/obajimiisaac2005-ui/stegosafe.git
cd stegosafe
python3 -m venv .venv && source .venv/bin/activate
pip install -e ".[desktop,research]"
```

Python 3.11 or newer. On Debian/Ubuntu the desktop app also needs `libxcb-cursor0`.

## Use

```bash
stegosafe capacity carrier.wav
stegosafe hide carrier.wav stego.wav -m "meet at nine"
stegosafe reveal stego.wav
stegosafe analyze stego.wav --original carrier.wav
stegosafe-gui
```

Passwords are typed at a hidden prompt, and are never taken from the command line.

![Reveal tab](docs/images/gui-reveal.png)

## How it works

1. The message is sealed into a container: a 44-byte header (magic, version, Argon2id
   parameters, salt, nonce, length) followed by AES-256-GCM ciphertext. The whole header is
   authenticated, so changing any byte, including the key-derivation settings, makes
   decryption fail.
2. The container bytes are written into the LSB of each sample, MSB first, starting at sample 0
   (interleaved order for stereo).
3. To reveal, StegoSafe reads the 44-byte header from the audio, learns the container length,
   extracts exactly that many bytes, and decrypts.

Capacity is one bit per sample: `samples // 8` bytes, minus 60 bytes of container overhead.

## Research notes

`research/steganalysis_sweep.py` embeds payloads of 1% to 100% of capacity in several covers
and runs a Westfeld-Pfitzmann chi-square test on growing prefixes of the file.

| Cover (synthetic, 20 s mono) | Result |
|---|---|
| Pure or quiet tone | Payloads of about 5% of capacity and up are detected and located to within 5% of the file |
| Tone plus noise, Laplacian noise | Never detected: cover and stego look the same to this test |

![Chi-square profiles](docs/images/chi_square_profiles.png)

These covers are synthetic. Results on real recordings are still to be measured, and SNR is
not a measure of undetectability. Details and caveats: [docs/STEGANALYSIS.md](docs/STEGANALYSIS.md).

## Security notes

StegoSafe has not been independently audited (see [SECURITY.md](SECURITY.md)). Encryption
protects message content; LSB embedding hides its existence only weakly. Lossy conversion of the
stego file (for example to MP3) destroys the payload. Only 16-bit PCM WAV is supported.

## Project layout

```
src/stegosafe/
  crypto/          Argon2id key derivation, AES-256-GCM
  payload/         container format and header parsing
  media/           WAV reading and writing
  steganography/   sequential LSB engine
  services/        hide / reveal pipeline
  analysis/        SNR and steganalysis
  desktop/         PySide6 app and Qt-free controller
  cli/             command-line interface
legacy/            the original prototype, kept for reference and regression tests
research/          steganalysis sweep
tests/
```

## Development

```bash
pip install -e ".[dev,desktop,research]"
pytest
python docs/make_screenshots.py   # regenerate README screenshots
```

## Roadmap

- Evaluation on real speech and music recordings
- LSB matching and a stronger detector (sample-pair / RS analysis)
- Packaged desktop release

## Licence

MPL-2.0. See `LICENSE`. The files in `legacy/` come from the original prototype, whose README
said MIT; the project as a whole is released under MPL-2.0.
