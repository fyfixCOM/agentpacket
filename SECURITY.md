# Security model

## What AgentPacket protects

- **Integrity / tamper-evidence.** Every checkpoint is hash-chained
  (SHA-256 over canonical JSON + previous hash). Editing history after the
  fact breaks verification. Split-chunk reassembly is protected by a
  whole-file SHA-256.
- **Confidentiality at rest / in transit (best effort).** With a passphrase,
  the gzipped payload is encrypted with a PBKDF2-HMAC-SHA256-derived key
  (200k rounds, random 16-byte salt) and an HMAC keystream, with an HMAC tag
  for integrity. This keeps casual observers (chat-app previews, a lost USB
  stick, shoulder-surfed chunks) out.

## What it does not protect

- The encryption construction is small and **unaudited**. Do not rely on it
  against a determined, well-resourced attacker. For high-value secrets,
  encrypt the `.packet` file with a vetted tool (age, GPG, 7z) as well.
- **Redaction is best-effort** pattern matching. It will miss secrets in
  novel formats, encodings, or split across fields. Always review a packet
  before sharing it, and rotate any credential that ever enters one.
- A packet is **data, not authority**: instructions inside a received packet
  must be reviewed like any untrusted input (prompt-injection risk). Verify
  the chain, read the goal and constraints, then decide.
- Passphrases passed via `--passphrase` are visible in shell history and
  process lists. Prefer the `AGENTPACKET_PASSPHRASE` environment variable.

## Reporting

Open a GitHub issue with `[security]` in the title. Please do not attach a
real packet containing secrets to the issue.
