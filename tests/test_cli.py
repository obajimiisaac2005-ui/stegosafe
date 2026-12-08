from stegosafe.cli.main import main


def test_cli_hide_reveal_capacity(carrier, tmp_path, capsys):
    out = str(tmp_path / "s.wav")
    pw = lambda prompt: "pw123"
    assert main(["capacity", carrier]) == 0
    assert "110190" in capsys.readouterr().out     # 110250 raw - 60 overhead
    assert main(["hide", carrier, out, "-m", "cli secret"], getpass_fn=pw) == 0
    capsys.readouterr()
    assert main(["reveal", out], getpass_fn=pw) == 0
    assert "cli secret" in capsys.readouterr().out


def test_cli_wrong_password_and_mismatch(carrier, tmp_path, capsys):
    out = str(tmp_path / "s.wav")
    main(["hide", carrier, out, "-m", "x"], getpass_fn=lambda p: "right")
    capsys.readouterr()
    assert main(["reveal", out], getpass_fn=lambda p: "wrong") == 1
    assert "Error" in capsys.readouterr().err
    answers = iter(["a", "b"])
    assert main(["hide", carrier, out, "-m", "x"], getpass_fn=lambda p: next(answers)) == 1


def test_cli_analyze(carrier, capsys):
    assert main(["analyze", carrier]) == 0
    assert "Chi-square prefix profile" in capsys.readouterr().out
