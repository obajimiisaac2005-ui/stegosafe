"""
embed.py

CLI wrapper: embed a secret message into a WAV file's LSBs.
Uses stego_core's length-prefixed embedding (no "###" delimiter).

This step only embeds -- it does not encrypt. Run encryptedaudio.py
afterwards on the output file if you want it password-protected.
"""

import sys
import stego_core as core

DEFAULT_INPUT = "lsb_carrier_20s.wav"
DEFAULT_OUTPUT = "lsb_stego_output.wav"


def main():
    input_audio = input(f"Carrier WAV file [{DEFAULT_INPUT}]: ").strip() or DEFAULT_INPUT
    output_audio = input(f"Output WAV file [{DEFAULT_OUTPUT}]: ").strip() or DEFAULT_OUTPUT
    message = input("Secret message: ").strip()

    if not message:
        print("No message entered, aborting.")
        sys.exit(1)

    params, samples = core.read_wav_samples(input_audio)

    try:
        modified_samples = core.embed_message(samples, message.encode("utf-8"))
    except ValueError as e:
        print(f"Error: {e}")
        sys.exit(1)

    core.write_wav_samples(output_audio, params, modified_samples)
    print(f"Message embedded successfully in {output_audio}")


if __name__ == "__main__":
    main()