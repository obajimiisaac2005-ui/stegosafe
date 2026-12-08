# Security

StegoSafe is a research and portfolio project and has **not** been independently audited.
Do not rely on it to protect high-stakes secrets.

- Message confidentiality and integrity come from Argon2id + AES-256-GCM. Their strength
  depends on a strong password.
- LSB steganography hides that a message exists only weakly. See `docs/STEGANALYSIS.md`.

To report a vulnerability, open a GitHub issue (for non-sensitive problems) or contact the
maintainer privately through the email on their GitHub profile.
