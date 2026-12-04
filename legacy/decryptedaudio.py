"""
decryptedaudio.py

CLI wrapper: decrypt an AES-256-GCM file with a password, save the
recovered WAV, then extract the length-prefixed hidden message from
its LSBs.
"""

import getpass
import sys

from cryptography.exceptions import InvalidTag

import stego_core as core

DEFAULT_INPUT = "encrypted_audio.bin"
DEFAULT_OUTPUT = "decrypted_output.wav"


def main():
    encrypted_path = input(f"Encrypted file [{DEFAULT_INPUT}]: ").strip() or DEFAULT_INPUT
    output_wav = input(f"Save decrypted WAV as [{DEFAULT_OUTPUT}]: ").strip() or DEFAULT_OUTPUT
    password = getpass.getpass("Password: ")

    with open(encrypted_path, 'rb') as f:
        blob = f.read()

    try:
        plaintext = core.decrypt_bytes(blob, password)
    except InvalidTag:
        print("Decryption failed: wrong password, or the file has been "
              "corrupted/tampered with.")
        sys.exit(1)

    with open(output_wav, 'wb') as f:
        f.write(plaintext)
    print(f"Decrypted audio saved as: {output_wav}")

    _, samples = core.read_wav_samples(output_wav)
    try:
        message = core.extract_message(samples).decode("utf-8", errors="replace")
    except ValueError as e:
        print(f"Could not extract a message: {e}")
        sys.exit(1)

    print("Extracted hidden message:")
    print(message)


if __name__ == "__main__":
    main()