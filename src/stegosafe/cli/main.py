"""Command-line interface: stegosafe hide | reveal | capacity | analyze."""
from __future__ import annotations

import argparse
import getpass
import sys

from stegosafe.desktop.controller import run_analyze
from stegosafe.errors import StegoSafeError
from stegosafe.media import read_wav
from stegosafe.services import hide_file, max_message_bytes, reveal_file


def _build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="stegosafe", description="Audio steganography with encryption.")
    sub = p.add_subparsers(dest="command", required=True)

    h = sub.add_parser("hide", help="Encrypt a message and hide it in a WAV file")
    h.add_argument("input", help="carrier WAV (16-bit PCM)")
    h.add_argument("output", help="stego WAV to write")
    src = h.add_mutually_exclusive_group(required=True)
    src.add_argument("-m", "--message", help="message text")
    src.add_argument("-f", "--message-file", help="file whose bytes to hide")

    r = sub.add_parser("reveal", help="Extract and decrypt a hidden message")
    r.add_argument("input", help="stego WAV")
    r.add_argument("-o", "--output", help="write raw bytes to this file instead of printing")

    c = sub.add_parser("capacity", help="Show how large a message a WAV can hold")
    c.add_argument("input")

    a = sub.add_parser("analyze", help="Steganalysis report (chi-square prefix test)")
    a.add_argument("input", help="WAV to analyse")
    a.add_argument("--original", help="original carrier, to also report SNR")
    return p


def main(argv=None, getpass_fn=getpass.getpass) -> int:
    args = _build_parser().parse_args(argv)
    try:
        if args.command == "capacity":
            print(f"Maximum message size: {max_message_bytes(read_wav(args.input))} bytes")
            return 0

        if args.command == "analyze":
            print(run_analyze(args.input, args.original))
            return 0

        if args.command == "hide":
            if args.message is not None:
                message = args.message.encode("utf-8")
            else:
                with open(args.message_file, "rb") as fh:
                    message = fh.read()
            pw = getpass_fn("Password: ")
            if pw != getpass_fn("Confirm password: "):
                print("Passwords do not match.", file=sys.stderr)
                return 1
            hide_file(args.input, args.output, message, pw)
            print(f"Hidden {len(message)} bytes in {args.output}")
            return 0

        data = reveal_file(args.input, getpass_fn("Password: "))
        if args.output:
            with open(args.output, "wb") as fh:
                fh.write(data)
            print(f"Wrote {len(data)} bytes to {args.output}")
        else:
            print(data.decode("utf-8", errors="replace"))
        return 0
    except (StegoSafeError, ValueError, OSError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
