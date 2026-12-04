# StegoSafe

Open-source audio steganography and research platform (Python).

Status: early development. The original LSB + AES prototype is preserved in `legacy/`
and covered by regression tests. See `docs/AUDIT.md` for the Phase 1 audit.

## Licence

MPL-2.0 (see `LICENSE`). Note: the legacy prototype README said MIT; the project
licence is MPL-2.0 per the project blueprint.

## Development

    python3 -m venv .venv && source .venv/bin/activate
    pip install -e ".[dev]"
    pytest
