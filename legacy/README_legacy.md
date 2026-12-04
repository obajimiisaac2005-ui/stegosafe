# Audio Steganography Tool (AES-256-GCM + LSB)

A Python tool for hiding secret text messages inside WAV audio files, then encrypting the
result so the hidden data is protected even if the audio file itself is discovered.

Built as a portfolio project to demonstrate applied cryptography and information-hiding
techniques: authenticated encryption, password-based key derivation, and least-significant-bit
(LSB) steganography.

## How it works

The tool works in two independent layers:

1. **Steganography (hiding):** the secret message is embedded into the least significant bit
   of each 16-bit audio sample in a WAV file. A 32-bit length header is embedded first, so the
   extractor knows exactly how many bytes to read back out — no delimiter string, no risk of
   the delimiter accidentally appearing inside the message itself.
2. **Cryptography (protecting):** the resulting stego WAV is encrypted with **AES-256-GCM**, an
   authenticated encryption cipher. The key is derived from a user-chosen password using
   **PBKDF2-HMAC-SHA256** (200,000 iterations). The salt and nonce needed to reverse this are
   stored inside the output file itself, so the only secret you need to remember is your
   password.

Because GCM is an *authenticated* cipher, decrypting with the wrong password (or a file that's
been tampered with) fails loudly and immediately — it does not silently hand you corrupted
audio.

```
Plaintext message
      │
      ▼
[ embed into WAV LSBs ]  →  stego.wav
      │
      ▼
[ AES-256-GCM encrypt ]  →  output.bin  (salt + nonce + ciphertext + tag)
      key derived from password via PBKDF2-HMAC-SHA256
```

## Project structure

| File                  | Purpose                                                              |
|------------------------|-----------------------------------------------------------------------|
| `stego_core.py`        | Shared core: key derivation, AES-256-GCM encrypt/decrypt, LSB embed/extract, WAV I/O. Everything else imports this. |
| `graphic.py`           | Tkinter GUI — embed/encrypt and decrypt/extract in one window.       |
| `embed.py`             | CLI: embed a message into a WAV file's LSBs.                         |
| `encryptedaudio.py`    | CLI: encrypt a WAV file with a password.                             |
| `decryptedaudio.py`    | CLI: decrypt a file and extract the hidden message.                  |
| `snr.py`                | Utility: measures Signal-to-Noise Ratio between an original and a stego WAV, to quantify how much the embedding audibly alters the audio. |
| `waveform.py` / `read.py` | Utilities: plot waveform and LSB bit patterns for inspection/demonstration. |

All the scripts in this repo depend on `stego_core.py` — keep it in the same directory as
whichever script you're running.

## Requirements

- Python 3.9+
- [`cryptography`](https://pypi.org/project/cryptography/)
- `numpy` and `matplotlib` (only needed for `snr.py`, `waveform.py`, `read.py`)
- `tkinter` (only needed for `graphic.py` — usually bundled with Python, but on Debian/Ubuntu
  you may need `sudo apt install python3-tk`)

```bash
pip install cryptography numpy matplotlib
# If you hit an "externally managed environment" error on Debian/Ubuntu:
pip install cryptography numpy matplotlib --break-system-packages
```

A carrier audio file is required: any **16-bit PCM WAV** file. The longer the file, the more
you can embed (roughly 1 character of message per 8 audio samples, plus a small fixed header).

## Usage

### GUI

```bash
python3 graphic.py
```

**Embed & Encrypt tab:** browse to a carrier WAV, type your message, set a password (and
confirm it), click **Embed & Encrypt**, then choose where to save the resulting `.bin` file.

**Decrypt & Extract tab:** browse to the `.bin` file, enter the same password, click
**Decrypt & Extract** — the recovered message appears in the text box.

### CLI

Run in order:

```bash
python3 embed.py            # embeds your message into a copy of the carrier WAV
python3 encryptedaudio.py   # encrypts that WAV with a password you choose
python3 decryptedaudio.py   # decrypts it and extracts the message back out, given the password
```

Each script prompts for input interactively and offers sensible defaults (press Enter to
accept them).

## Security notes

- **AES-256-GCM** provides both confidentiality and integrity — tampering or a wrong password
  is detected and rejected (`InvalidTag`), rather than producing corrupted output silently.
- **PBKDF2-HMAC-SHA256** with 200,000 iterations slows down brute-force password guessing.
  Choose a strong, non-guessable password — the scheme is only as strong as it is.
- LSB steganography hides the *existence* of a message from casual inspection, but it is not
  cryptographically secure on its own — that's why it's paired with encryption here. The
  encrypted layer is what actually protects the message content.
- This project is for educational/portfolio purposes. It has not undergone formal security
  review or penetration testing.

## Limitations

- Only 16-bit PCM WAV files are supported as carriers.
- Message capacity is limited by the carrier's sample count (message bytes × 8 + 32 bits of
  header must fit within the total number of samples).
- No steganalysis resistance testing has been performed (e.g. statistical detection of LSB
  modification) — `snr.py` gives a rough signal-degradation metric but isn't a substitute for
  that kind of analysis.

## License

MIT — see `LICENSE`.