# 📦 AgentPacket — sneakernet for AI agents

**Carry resumable work between Hermes, Antigravity, Claude Code, Cursor, OpenCode and any OpenRouter model — by USB stick, WhatsApp, Telegram, QR code, SMS or email. No server. No cloud. No account.**

Your agent's context dies with the session: the laptop closes, the quota runs out, the Wi-Fi drops on a train, the field site has no signal. AgentPacket packs a task's goal, progress, decisions and next steps into one portable, optionally encrypted file with a tamper-evident hash chain — so the *next* agent, on the *next* machine, picks up exactly where the last one stopped. Even days later. Even through a chat app.

```bash
pip install agentpacket        # zero dependencies, Python 3.10+

agentpacket create --title "Ship billing v2" --goal "Ship v2 of the billing API" --author hermes --out work.packet.json
agentpacket add    --packet work.packet.json --author hermes --summary "API drafted" --done "routes added" --next "write tests" --file src/api.py

AGENTPACKET_PASSPHRASE='…' agentpacket pack --in work.packet.json --out work.packet
agentpacket split --in work.packet --out chunks.txt        # paste into WhatsApp / SMS / Telegram

# …on the other machine / in the other agent:
agentpacket join   --in chunks.txt --out work.packet       # any order, integrity-checked
agentpacket resume --in work.packet --agent antigravity    # prints a compact resume prompt
```

…or just paste the resume prompt into any model on OpenRouter. That's the whole integration.

## Why this exists

| Existing approach | Why it isn't enough |
|---|---|
| Agent memory tools (Mem0, deja-vu, …) | Store *preferences across tasks*, inside one vendor's system — not the state of one task you can carry away |
| Handoff MCP servers | Need a shared, always-online server/SQLite both agents can reach |
| Session converters (casr, …) | Convert sessions on *one* machine between CLIs |
| File-transfer tools (airgap-transfer, `tar`+USB) | Move raw files/models — no checkpoints, no merge, no resume prompt |
| **AgentPacket** | **One file carries the work itself: goal + hash-chained checkpoints + next steps, encrypted, splittable into chat chunks, mergeable after offline branches, resumable anywhere** |

Built for: developers switching agents mid-task, field & disaster-response teams, maritime/rural/low-connectivity work, air-gapped labs, and anyone whose agent loses context to quotas, travel, or dead batteries.

## Features

- **Portable packet format** (`agentpacket/1`, spec in [`docs/PROTOCOL.md`](docs/PROTOCOL.md)) — plain JSON working file, gzipped `.packet` for travel
- **Hash-chained checkpoints** — tamper-evident history of who did what, when
- **Passphrase encryption** — PBKDF2 + HMAC keystream, stdlib-only (see [`SECURITY.md`](SECURITY.md) for the honest threat model)
- **Split / join for chat transports** — numbered, checksummed chunks for WhatsApp, SMS, Telegram, email or QR; reassembles in any order
- **Offline merge** — two agents work on the same task disconnected; merge de-duplicates checkpoints and *reports conflicts instead of hiding them*
- **Redaction** — best-effort secret scrubbing before you share a packet
- **Resume prompts** — token-lean Markdown that makes any agent (or cheap OpenRouter model) continue without redoing finished work
- **MCP server + CLI + agent skill** — works with Hermes Agent, Google Antigravity, Claude Code, Cursor, OpenCode and every other MCP client

## Install

```bash
pip install agentpacket            # or: uv tool install agentpacket / pipx install agentpacket
# from source:
pip install git+https://github.com/<owner>/agentpacket
```

Zero runtime dependencies. Python ≥ 3.10.

## MCP setup

**Hermes** — see [`examples/mcp-hermes.yaml`](examples/mcp-hermes.yaml)
**Antigravity** — see [`examples/mcp-antigravity.json`](examples/mcp-antigravity.json)
**Claude Code** — see [`examples/mcp-claude-code.json`](examples/mcp-claude-code.json)

Tools exposed: `packet_create`, `packet_add_checkpoint`, `packet_resume_prompt`, `packet_verify`, `packet_info`, `packet_merge`, `packet_redact`.

Also install the bundled skill so your agent knows *when* to pack/resume: copy [`skills/agentpacket/SKILL.md`](skills/agentpacket/SKILL.md) into your agent's skills directory (Hermes: `~/.hermes/skills/`, Antigravity: `~/.gemini/antigravity/skills/`, Claude Code: `.claude/skills/`).

## Demo

```bash
python3 examples/demo.py
```

Hermes works offline → packet is encrypted + split → chunks arrive shuffled → Antigravity reassembles, verifies, and resumes. Works verbatim for an OpenRouter model: paste the resume prompt.

## How it fits together

```
Hermes (home, online)          WhatsApp/USB/QR/SMS           Antigravity (office, offline)
        │                              │                                │
  create + checkpoints ──► pack ──► split ──► paste chunks ──► join ──► verify ──► resume ──► continue…
        ▲                                                                          │
        └──────────────────  merge (if both kept working)  ◄──────────────────────┘
```

## Roadmap

- [x] v1 format, CLI, MCP server, skill, split/join, merge, redact, resume prompts
- [ ] QR-code transport (static + animated QR)
- [ ] SMS transport adapters (GSM modem, Twilio, Africa's Talking)
- [ ] LoRa / Meshtastic transport for off-grid teams
- [ ] ed25519 packet signing (author identity)
- [ ] Expiry + selective disclosure (share next-steps, hide details)
- [ ] Visual diff/merge web UI

Contributions welcome — especially new transports. See [`CONTRIBUTING.md`](CONTRIBUTING.md).

## Honest limitations

- Encryption is a small, unaudited stdlib construction — fine for chat-app/USB privacy, not a vault. See `SECURITY.md`.
- Redaction is pattern-based best effort. Review before sharing; rotate leaked secrets.
- Merge conflict detection is at checkpoint granularity (same author + timestamp), not a semantic 3-way merge of prose.

## License

MIT — see [`LICENSE`](LICENSE). The format spec (`docs/PROTOCOL.md`) is free for anyone to implement.
