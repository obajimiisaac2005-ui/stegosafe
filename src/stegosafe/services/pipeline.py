"""High-level hide / reveal: message -> sealed container -> LSBs, and back."""
from __future__ import annotations

from stegosafe.crypto import TAG_SIZE, KdfParams
from stegosafe.errors import ContainerError
from stegosafe.media import WavData, read_wav, write_wav
from stegosafe.payload import HEADER_SIZE, parse_header, seal, unseal
from stegosafe.steganography import capacity_bytes, embed_bytes, extract_bytes

OVERHEAD = HEADER_SIZE + TAG_SIZE   # 60 bytes


def max_message_bytes(wav: WavData) -> int:
    return max(0, capacity_bytes(wav) - OVERHEAD)


def hide(wav: WavData, message: bytes, password: str, kdf: KdfParams = KdfParams()) -> WavData:
    """Encrypt `message`, then embed the container in the audio."""
    return embed_bytes(wav, seal(message, password, kdf))


def reveal(wav: WavData, password: str) -> bytes:
    """Extract the container from the audio and decrypt it."""
    if capacity_bytes(wav) < HEADER_SIZE:
        raise ContainerError("Audio too short to contain a StegoSafe container.")
    header = parse_header(extract_bytes(wav, HEADER_SIZE))
    if header.total_length > capacity_bytes(wav):
        raise ContainerError(
            "Header claims more data than the audio can hold: not a StegoSafe file, or corrupted.")
    return unseal(extract_bytes(wav, header.total_length), password)


def hide_file(in_path: str, out_path: str, message: bytes, password: str,
              kdf: KdfParams = KdfParams()) -> None:
    write_wav(out_path, hide(read_wav(in_path), message, password, kdf))


def reveal_file(path: str, password: str) -> bytes:
    return reveal(read_wav(path), password)
