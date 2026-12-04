"""Password-based key derivation (Argon2id)."""
from __future__ import annotations

import unicodedata
from dataclasses import dataclass

from cryptography.hazmat.primitives.kdf.argon2 import Argon2id

KEY_SIZE = 32   # AES-256
SALT_SIZE = 16

MAX_MEMORY_KIB = 1_048_576   # 1 GiB
MAX_ITERATIONS = 10
MAX_LANES = 16


@dataclass(frozen=True)
class KdfParams:
    memory_cost: int = 65_536   # KiB (64 MiB)
    iterations: int = 3
    lanes: int = 4

    def validate(self) -> None:
        if not (1 <= self.lanes <= MAX_LANES):
            raise ValueError(f"lanes must be 1..{MAX_LANES}")
        if not (1 <= self.iterations <= MAX_ITERATIONS):
            raise ValueError(f"iterations must be 1..{MAX_ITERATIONS}")
        if not (8 * self.lanes <= self.memory_cost <= MAX_MEMORY_KIB):
            raise ValueError(f"memory_cost must be {8 * self.lanes}..{MAX_MEMORY_KIB} KiB")


def derive_key(password: str, salt: bytes, params: KdfParams = KdfParams()) -> bytes:
    """Derive a 32-byte key. The password is NFKC-normalised, then UTF-8 encoded."""
    if not password:
        raise ValueError("password must not be empty")
    if len(salt) != SALT_SIZE:
        raise ValueError(f"salt must be {SALT_SIZE} bytes")
    params.validate()
    secret = unicodedata.normalize("NFKC", password).encode("utf-8")
    kdf = Argon2id(
        salt=salt,
        length=KEY_SIZE,
        iterations=params.iterations,
        lanes=params.lanes,
        memory_cost=params.memory_cost,
    )
    return kdf.derive(secret)
