import struct

import pytest

from stegosafe.crypto import KdfParams
from stegosafe.errors import AuthenticationError, ContainerError, StegoSafeError
from stegosafe.payload import HEADER_SIZE, parse_header, seal, unseal

FAST = KdfParams(memory_cost=64, iterations=1, lanes=1)


def test_header_size_is_44():
    assert HEADER_SIZE == 44


def test_roundtrip():
    blob = seal(b"hello", "pw", FAST)
    assert unseal(blob, "pw") == b"hello"


def test_empty_and_large_payload():
    assert unseal(seal(b"", "pw", FAST), "pw") == b""
    big = bytes(range(256)) * 400
    assert unseal(seal(big, "pw", FAST), "pw") == big


def test_default_kdf_params_roundtrip():
    assert unseal(seal(b"x", "pw"), "pw") == b"x"


def test_unicode_password():
    assert unseal(seal(b"x", "p\u00e4ssw\u00f6rd\U0001F512", FAST), "p\u00e4ssw\u00f6rd\U0001F512") == b"x"


def test_seals_are_randomised():
    assert seal(b"same", "pw", FAST) != seal(b"same", "pw", FAST)


def test_parse_header_gives_total_length():
    blob = seal(b"12345", "pw", FAST)
    h = parse_header(blob[:HEADER_SIZE])
    assert h.total_length == len(blob) == HEADER_SIZE + 5 + 16
    assert h.kdf == FAST


def test_wrong_password():
    with pytest.raises(AuthenticationError):
        unseal(seal(b"x", "right", FAST), "wrong")


def test_every_single_byte_flip_is_detected():
    blob = seal(b"secret message", "pw", FAST)
    for i in range(len(blob)):
        t = bytearray(blob)
        t[i] ^= 0x01
        with pytest.raises(StegoSafeError):
            unseal(bytes(t), "pw")


def test_truncated_and_short():
    blob = seal(b"secret", "pw", FAST)
    with pytest.raises(ContainerError):
        unseal(blob[:-1], "pw")
    with pytest.raises(ContainerError):
        unseal(blob[:10], "pw")


def test_trailing_bytes_ignored():
    blob = seal(b"secret", "pw", FAST)
    assert unseal(blob + b"junk", "pw") == b"secret"


def test_bad_magic_version_flags_and_params():
    blob = bytearray(seal(b"x", "pw", FAST))
    for offset, value in [(0, 0x00), (4, 2), (5, 1)]:
        t = bytearray(blob)
        t[offset] = value
        with pytest.raises(ContainerError):
            parse_header(bytes(t))
    t = bytearray(blob)
    t[6:10] = struct.pack(">I", 4_000_000)
    with pytest.raises(ContainerError):
        parse_header(bytes(t))


def test_ct_len_too_small():
    t = bytearray(seal(b"x", "pw", FAST))
    t[40:44] = struct.pack(">I", 3)
    with pytest.raises(ContainerError):
        parse_header(bytes(t))
