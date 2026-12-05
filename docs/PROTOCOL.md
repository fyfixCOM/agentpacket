# AgentPacket Protocol v1

AgentPacket is an open, provider-neutral format for carrying *work state*
between AI agents and machines — offline first. This document is the spec;
implementations in any language that follow it are compatible.

## 1. Concepts

- **Packet** — one task: goal, constraints, status, and an append-only list
  of **checkpoints**.
- **Checkpoint** — a sealed record of progress by one author (agent):
  timestamp, summary, `done[]`, `next[]`, notes, files touched, and a hash
  linking it to the previous checkpoint.
- **Packed packet (`.packet`)** — the packet JSON, gzipped, optionally
  encrypted, wrapped in a small JSON envelope with magic `AGENTPACKET/1`.
- **Split form** — a `.packet` file cut into numbered, checksummed text
  parts (`AGENTPACKET-SPLIT/1`) that survive paste-into-chat-app transport
  (WhatsApp, SMS, Telegram, email) and even out-of-order delivery.

## 2. Packet JSON

```json
{
  "format": "agentpacket/1",
  "id": "9f2c…(uuid4 hex)",
  "title": "Ship billing v2",
  "goal": "…",
  "status": "active | paused | blocked | done",
  "created_at": "2026-01-01T00:00:00Z",
  "updated_at": "…",
  "constraints": ["…"],
  "files_touched": ["src/api.py"],
  "checkpoints": [ { "…": "see below" } ],
  "meta": {}
}
```

Checkpoint:

```json
{
  "ts": "2026-01-01T01:00:00Z",
  "author": "hermes",
  "summary": "API drafted",
  "done": ["routes added"],
  "next": ["write tests"],
  "notes": "",
  "files_touched": ["src/api.py"],
  "prev_hash": "GENESIS",
  "hash": "sha256 hex"
}
```

## 3. Hash chain

`hash = SHA256( prev_hash || ":" || canonical_json(checkpoint_without_hash_and_index) )`

Canonical JSON = UTF-8, sorted keys, `(",", ":")` separators.
The first checkpoint uses `prev_hash = "GENESIS"`. Verifying a packet =
recomputing every checkpoint hash and comparing. Any edit to history
breaks the chain at that point.

After an offline **merge** or a **redaction**, the chain is re-sealed in
timestamp order and the pre-merge head hashes are recorded in
`meta.merges[].parents` / `meta.redactions`, preserving the audit trail.

## 4. Packed envelope (`.packet`)

```json
{
  "magic": "AGENTPACKET/1",
  "version": 1,
  "encrypted": false,
  "sha256": "…(of the uncompressed canonical packet JSON)",
  "data": "base64(gzip(packet_json))"
}
```

With a passphrase, `encrypted: true` and `data` is
`base64(ciphertext)` where ciphertext is the gzipped JSON XORed with an
HMAC-SHA256 keystream; key = PBKDF2-HMAC-SHA256(passphrase, random 16-byte
salt, 200k rounds); `salt` and an HMAC `tag` over the ciphertext are stored
in the envelope. See `SECURITY.md` for the (honest) security model.

## 5. Split form

```
AGENTPACKET-SPLIT/1 part=1/3 sha256=<sha256 of the whole .packet file>
<chunk 1>
AGENTPACKET-ENDPART
AGENTPACKET-SPLIT/1 part=2/3 sha256=<same>
<chunk 2>
AGENTPACKET-ENDPART
…
```

Chunks may arrive in any order and may be interleaved with other chat
messages. Reassembly sorts by part number and checks the whole-file
SHA-256 before the packet is trusted.

## 6. Merge semantics (v1)

- Only packets with the **same `id`** merge.
- Checkpoints are unioned by hash (identical checkpoints de-duplicate),
  then ordered by `(ts, hash)`.
- Same `(ts, author)` with different hashes ⇒ **conflict**: both kept,
  reported to the user, never silently dropped.
- Resulting `status` follows the most recently updated side.
- `meta.merges[]` records parent head hashes, timestamp and conflict count.

## 7. Redaction

Best-effort pattern redaction (private keys, AWS keys, GitHub tokens,
`sk-…` keys, bearer tokens, `password=`-style assignments, emails) applied
to checkpoint text and constraints, followed by re-sealing. Counts land in
`meta.redactions`. Redaction is a safety net, not a guarantee.

## 8. Resume prompt

`resume` renders a token-lean Markdown prompt: goal, status, done (do not
redo), next steps, files touched, constraints, last checkpoints, and
standing instructions (continue from the first unfinished step; re-check
changed files; add your own checkpoint when you stop). This is the bridge
to agents without file access — e.g. paste it into any OpenRouter model.
