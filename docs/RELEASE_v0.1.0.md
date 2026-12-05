# AgentPacket v0.1.0 — first release 📦

**Sneakernet for AI agents:** carry resumable work between Hermes, Antigravity, Claude Code, Cursor, OpenCode and any OpenRouter model — by USB, WhatsApp, QR or SMS. No server. No cloud.

## What's inside

- **Portable packet format** (`agentpacket/1`) — goal, constraints, and append-only, hash-chained checkpoints (who did what, when)
- **CLI** — `create / add / pack / unpack / resume / verify / info / split / join / merge / redact`
- **Chat-transport split/join** — numbered, checksummed chunks for WhatsApp, SMS, Telegram, email or QR; reassembles in any order
- **Offline merge** — two agents work disconnected on the same task; merge de-duplicates checkpoints and reports conflicts
- **Redaction** — best-effort secret scrubbing before sharing
- **Resume prompts** — token-lean Markdown for the next agent, including cheap OpenRouter models
- **MCP server** (zero-dependency, stdio) + agent skill-pack for Hermes & Antigravity
- **npm wrapper** — `npm install -g agentpacket` / `npx agentpacket-mcp` (Node launcher for the Python core; Python ≥ 3.10 required)

## Install

```bash
# npm (Node wrapper)
npm install -g agentpacket
npx -y agentpacket --help

# Python, straight from GitHub
pip install git+https://github.com/fyfixCOM/agentpacket
uv tool install agentpacket
```

## Try the demo

```bash
python3 examples/demo.py
```

Hermes works offline → packet is encrypted + split → chunks arrive shuffled → Antigravity reassembles, verifies, and resumes.

## Roadmap

QR transport → SMS transport → LoRa/Meshtastic → ed25519 signing → selective disclosure & visual merge UI. Contributions welcome — see `CONTRIBUTING.md`.
