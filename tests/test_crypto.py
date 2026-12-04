import pytest

from stegosafe.crypto import KdfParams, decrypt, derive_key, encrypt
from stegosafe.errors import AuthenticationError

FAST = KdfParams(memory_cost=64, iterations=1, lanes=1)
SALT = bytes(range(16))


def test_derive_key_deterministic_and_32_bytes():
    k1 = derive_key("pw", SALT, FAST)
    assert len(k1) == 32
    assert k1 == derive_key("pw", SALT, FAST)


def test_derive_key_depends_on_password_salt_params():
    base = derive_key("pw", SALT, FAST)
    assert base != derive_key("pw2", SALT, FAST)
    assert base != derive_key("pw", bytes(16), FAST)
    assert base != derive_key("pw", SALT, KdfParams(memory_cost=128, iterations=1, lanes=1))


def test_unicode_normalisation():
    assert derive_key("\u00e9", SALT, FAST) == derive_key("e\u0301", SALT, FAST)


def test_default_params_work():
    assert len(derive_key("pw", SALT)) == 32


@pytest.mark.parametrize("bad", [
    KdfParams(memory_cost=0), KdfParams(iterations=0), KdfParams(lanes=0),
    KdfParams(memory_cost=2_000_000), KdfParams(iterations=11), KdfParams(lanes=17),
    KdfParams(memory_cost=8, lanes=4),
])
def test_param_validation(bad):
    with pytest.raises(ValueError):
        bad.validate()


def test_empty_password_and_bad_salt_rejected():
    with pytest.raises(ValueError):
        derive_key("", SALT, FAST)
    with pytest.raises(ValueError):
        derive_key("pw", b"short", FAST)


def test_aead_roundtrip_and_aad_binding():
    key, nonce = bytes(32), bytes(12)
    ct = encrypt(key, nonce, b"data", b"aad")
    assert decrypt(key, nonce, ct, b"aad") == b"data"
    with pytest.raises(AuthenticationError):
        decrypt(key, nonce, ct, b"other-aad")
    with pytest.raises(AuthenticationError):
        decrypt(bytes([1]) + bytes(31), nonce, ct, b"aad")
