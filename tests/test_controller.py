import pytest

from stegosafe.desktop import controller as ctl


def test_inspect_and_describe(carrier):
    info = ctl.inspect_carrier(carrier)
    assert info.max_message_bytes == 110190 and info.channels == 1
    assert "20.0 s" in info.describe()


def test_validation_messages(carrier):
    info = ctl.inspect_carrier(carrier)
    assert "carrier" in ctl.validate_hide_inputs(None, "m", "p", "p")
    assert "message" in ctl.validate_hide_inputs(info, "", "p", "p").lower()
    assert "too large" in ctl.validate_hide_inputs(info, "x" * 110191, "p", "p")
    assert "password" in ctl.validate_hide_inputs(info, "m", "", "").lower()
    assert "match" in ctl.validate_hide_inputs(info, "m", "a", "b")
    assert ctl.validate_hide_inputs(info, "m", "a", "a") is None


def test_run_hide_reveal_and_refuses_overwrite(carrier, tmp_path):
    out = str(tmp_path / "o.wav")
    res = ctl.run_hide(carrier, out, b"hello", "pw")
    assert res.message_bytes == 5 and res.snr_db > 100
    assert ctl.run_reveal(out, "pw") == b"hello"
    with pytest.raises(ValueError):
        ctl.run_hide(carrier, carrier, b"x", "pw")


def test_run_analyze_with_original(carrier, tmp_path):
    out = str(tmp_path / "o.wav")
    ctl.run_hide(carrier, out, b"hello", "pw")
    text = ctl.run_analyze(out, carrier)
    assert "SNR vs original" in text and "Chi-square prefix profile" in text
