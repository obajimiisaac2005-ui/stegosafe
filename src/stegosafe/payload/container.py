"""StegoSafe payload container (format version 1).

Layout (big-endian), 44-byte header then ciphertext:

    4s  magic        b"SGSF"
    B   version      1
    B   flags        reserved, must be 0
    I   memory_cost  Argon2id memory in KiB
    B   iterations   Argon2id passes
    B   lanes        Argon2id parallelism
    16s salt
    12s nonce
    I   ct_len       length of ciphertext including the 16-byte GCM tag
    ... ciphertext + tag

The whole header is passed to AES-GCM as associated data, so any change to it
(including the KDF parameters) makes decryption fail.
"""
from __future__ import annotations

import os
import struct
from dataclasses import dataclass

from stegosafe.crypto import (NONCE_SIZE, SALT_SIZE, TAG_SIZE, KdfParams,
                              decrypt, derive_key, encrypt)
from stegosafe.errors import ContainerError

MAGIC = b"SGSF"
VERSION = 1
SUPPORTED_FLAGS = 0
_FMT = ">4sBBIBB16s12sI"
HEADER_SIZE = struct.calcsize(_FMT)   # 44
MAX_CT_LEN = 0xFFFFFFFF


@dataclass(frozen=True)
class Header:
    version: int
    flags: int
    kdf: KdfParams
    salt: bytes
    nonce: bytes
    ct_len: int

    def pack(self) -> bytes:
        return struct.pack(_FMT, MAGIC, self.version, self.flags,
                           self.kdf.memory_cost, self.kdf.iterations, self.kdf.lanes,
                           self.salt, self.nonce, self.ct_len)

    @property
    def total_length(self) -> int:
        """Header plus ciphertext: how many bytes the container occupies."""
        return HEADER_SIZE + self.ct_len


def parse_header(data: bytes) -> Header:
    """Parse and validate a header from the first HEADER_SIZE bytes of `data`."""
    if len(data) < HEADER_SIZE:
        raise ContainerError("Data too short to contain a StegoSafe header.")
    magic, version, flags, mem, iters, lanes, salt, nonce, ct_len = struct.unpack(
        _FMT, data[:HEADER_SIZE])
    if magic != MAGIC:
        raise ContainerError("Not a StegoSafe container (bad magic).")
    if version != VERSION:
        raise ContainerError(f"Unsupported container version {version}.")
    if flags & ~SUPPORTED_FLAGS:
        raise ContainerError("Unsupported container flags.")
    kdf = KdfParams(memory_cost=mem, iterations=iters, lanes=lanes)
    try:
        kdf.validate()
    except ValueError as exc:
        raise ContainerError(f"Invalid KDF parameters: {exc}") from exc
    if ct_len < TAG_SIZE:
        raise ContainerError("Ciphertext length too small.")
    return Header(version, flags, kdf, salt, nonce, ct_len)


def seal(plaintext: bytes, password: str, kdf: KdfParams = KdfParams()) -> bytes:
    """Encrypt `plaintext` into a container."""
    ct_len = len(plaintext) + TAG_SIZE
    if ct_len > MAX_CT_LEN:
        raise ContainerError("Payload too large for container format v1.")
    header = Header(VERSION, 0, kdf, os.urandom(SALT_SIZE), os.urandom(NONCE_SIZE), ct_len)
    header_bytes = header.pack()
    key = derive_key(password, header.salt, kdf)
    return header_bytes + encrypt(key, header.nonce, plaintext, aad=header_bytes)


def unseal(blob: bytes, password: str) -> bytes:
    """Decrypt a container. Trailing bytes after the container are ignored.

    Raises ContainerError (malformed) or AuthenticationError (wrong password / tampered).
    """
    header = parse_header(blob)
    if len(blob) < header.total_length:
        raise ContainerError("Container is truncated.")
    header_bytes = blob[:HEADER_SIZE]
    ciphertext = blob[HEADER_SIZE:header.total_length]
    key = derive_key(password, header.salt, header.kdf)
    return decrypt(key, header.nonce, ciphertext, aad=header_bytes)
