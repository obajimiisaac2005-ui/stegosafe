"""
stego_core.py

Shared crypto + LSB embedding logic for the audio steganography tool.

Upgrades over the original version:
  - AES-256-GCM (authenticated encryption) instead of AES-256-CBC.
    GCM gives you integrity/tamper-detection for free -- CBC does not.
  - PBKDF2-HMAC-SHA256 key derivation from a user password instead of a
    randomly generated key/IV that has to be copied around by hand.
  - A 32-bit big-endian length header in front of the embedded message
    instead of a "###" string delimiter. This is safer (a delimiter can
    theoretically collide with message content) and lets you embed
    arbitrary bytes, not just delimiter-safe text.

File format produced by encrypt_bytes() / consumed by decrypt_bytes():

    [ 16 bytes salt ][ 12 bytes nonce ][ ciphertext + 16-byte GCM tag ]

Everything needed to decrypt (salt, nonce) travels with the file itself,
so the user only ever has to remember one password.
"""

import os
import struct
import wave

from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.backends import default_backend

# ---- Tunables -----------------------------------------------------------

PBKDF2_ITERATIONS = 200_000
SALT_SIZE = 16          # bytes
NONCE_SIZE = 12          # bytes, recommended size for AES-GCM
KEY_SIZE = 32          # bytes -> AES-256
LENGTH_HEADER_BITS = 32          # 32-bit big-endian length prefix


# ---- Key derivation -------------------------------------------------------

def derive_key(password: str, salt: bytes, iterations: int = PBKDF2_ITERATIONS) -> bytes:
    """Derive a 32-byte AES-256 key from a password + salt via PBKDF2-HMAC-SHA256."""
    kdf = PBKDF2HMAC(
        algorithm=hashes.SHA256(),
        length=KEY_SIZE,
        salt=salt,
        iterations=iterations,
        backend=default_backend(),
    )
    return kdf.derive(password.encode("utf-8"))


# ---- AES-256-GCM encrypt / decrypt ----------------------------------------

def encrypt_bytes(plaintext: bytes, password: str) -> bytes:
    """
    Encrypt plaintext with AES-256-GCM using a key derived from `password`.
    Returns salt || nonce || ciphertext(+tag), ready to write to disk.
    """
    salt = os.urandom(SALT_SIZE)
    nonce = os.urandom(NONCE_SIZE)
    key = derive_key(password, salt)

    aesgcm = AESGCM(key)
    ciphertext = aesgcm.encrypt(nonce, plaintext, associated_data=None)

    return salt + nonce + ciphertext


def decrypt_bytes(blob: bytes, password: str) -> bytes:
    """
    Reverse of encrypt_bytes(). Raises cryptography.exceptions.InvalidTag
    if the password is wrong or the file has been tampered with.
    """
    if len(blob) < SALT_SIZE + NONCE_SIZE:
        raise ValueError("File too short to contain salt + nonce.")

    salt = blob[:SALT_SIZE]
    nonce = blob[SALT_SIZE:SALT_SIZE + NONCE_SIZE]
    ciphertext = blob[SALT_SIZE + NONCE_SIZE:]

    key = derive_key(password, salt)
    aesgcm = AESGCM(key)
    return aesgcm.decrypt(nonce, ciphertext, associated_data=None)


# ---- LSB embed / extract with length-prefix header -------------------------

def _bytes_to_bits(data: bytes) -> str:
    return ''.join(format(b, '08b') for b in data)


def _bits_to_bytes(bits: str) -> bytes:
    # Truncate to a whole number of bytes just in case.
    usable = len(bits) - (len(bits) % 8)
    return bytes(int(bits[i:i + 8], 2) for i in range(0, usable, 8))


def embed_message(samples: list, message: bytes) -> list:
    """
    Embed `message` (raw bytes) into the LSBs of `samples` (list of 16-bit
    PCM ints). Layout: [32-bit big-endian byte-length][message bytes].
    Returns a new list of modified samples; does not mutate the input.
    """
    length_header = struct.pack('>I', len(message))  # 4 bytes, big-endian
    payload_bits = _bytes_to_bits(length_header + message)

    if len(payload_bits) > len(samples):
        raise ValueError(
            f"Message too large to embed: needs {len(payload_bits)} samples, "
            f"audio only has {len(samples)}."
        )

    modified = list(samples)
    for i, bit in enumerate(payload_bits):
        modified[i] = (modified[i] & ~1) | int(bit)
    return modified


def extract_message(samples) -> bytes:
    """
    Reverse of embed_message(). Reads the 32-bit length header from the
    first 32 LSBs, then reads exactly that many bytes' worth of bits.
    """
    if len(samples) < LENGTH_HEADER_BITS:
        raise ValueError("Audio too short to contain a length header.")

    header_bits = ''.join(str(samples[i] & 1) for i in range(LENGTH_HEADER_BITS))
    msg_len = struct.unpack('>I', _bits_to_bytes(header_bits))[0]

    total_bits_needed = LENGTH_HEADER_BITS + msg_len * 8
    if total_bits_needed > len(samples):
        raise ValueError(
            "Corrupt or mismatched data: length header claims more bytes "
            "than the audio can hold. Wrong file or wrong password upstream?"
        )

    msg_bits = ''.join(
        str(samples[i] & 1) for i in range(LENGTH_HEADER_BITS, total_bits_needed)
    )
    return _bits_to_bytes(msg_bits)


# ---- WAV helpers ------------------------------------------------------------

def read_wav_samples(path: str):
    """Returns (params, samples_list) for a 16-bit PCM WAV file."""
    with wave.open(path, 'rb') as wf:
        params = wf.getparams()
        if params.sampwidth != 2:
            raise ValueError("Audio must be 16-bit PCM.")
        frames = wf.readframes(params.nframes)
    samples = list(struct.unpack('<' + 'h' * (params.nframes * params.nchannels), frames))
    return params, samples


def write_wav_samples(path: str, params, samples: list):
    with wave.open(path, 'wb') as wf:
        wf.setparams(params)
        wf.writeframes(struct.pack('<' + 'h' * len(samples), *samples))