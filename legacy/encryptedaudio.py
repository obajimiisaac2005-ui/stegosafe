"""
encryptedaudio.py

CLI wrapper: encrypt a (stego) WAV file with AES-256-GCM, key derived
from a password via PBKDF2-HMAC-SHA256. Output is self-contained --
salt + nonce + ciphertext(+tag) -- so only the password is needed to
decrypt later.
"""

import getpass
import sys
import stego_core as core

DEFAULT_INPUT = "lsb_stego_output.wav"
DEFAULT_OUTPUT = "encrypted_audio.bin"


def main():
    input_file = input(f"File to encrypt [{DEFAULT_INPUT}]: ").strip() or DEFAULT_INPUT
    output_file = input(f"Output file [{DEFAULT_OUTPUT}]: ").strip() or DEFAULT_OUTPUT

    password = getpass.getpass("Password: ")
    confirm = getpass.getpass("Confirm password: ")
    if not password:
        print("Password cannot be empty, aborting.")
        sys.exit(1)
    if password != confirm:
        print("Passwords do not match, aborting.")
        sys.exit(1)

    with open(input_file, 'rb') as f:
        data = f.read()

    blob = core.encrypt_bytes(data, password)

    with open(output_file, 'wb') as f:
        f.write(blob)

    print("Encryption complete.")
    print(f"Saved to: {output_file}")
    print("Remember your password -- there is no key/IV to copy down, "
          "the salt and nonce are stored inside the file itself.")


if __name__ == "__main__":
    main()
    