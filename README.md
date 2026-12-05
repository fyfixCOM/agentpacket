<div align="center">

<img src="assets/banner.png" alt="AgentPacket — sneakernet for AI agents" width="100%">

<br/>

[![CI](https://img.shields.io/github/actions/workflow/status/fyfixCOM/agentpacket/ci.yml?style=for-the-badge&logo=githubactions&logoColor=white)](https://github.com/fyfixCOM/agentpacket/actions)
[![License: MIT](https://img.shields.io/badge/License-MIT-facc15?style=for-the-badge)](LICENSE)
[![Python 3.10+](https://img.shields.io/badge/Python-3.10%2B-3776AB?style=for-the-badge&logo=python&logoColor=white)](https://www.python.org/)
[![MCP Compatible](https://img.shields.io/badge/MCP-Compatible-8B5CF6?style=for-the-badge)](https://modelcontextprotocol.io/)
[![Zero Dependencies](https://img.shields.io/badge/Dependencies-Zero-22c55e?style=for-the-badge)](pyproject.toml)
[![Version 0.1.0](https://img.shields.io/badge/Version-0.2.0-06b6d4?style=for-the-badge)](https://github.com/fyfixCOM/agentpacket/releases)
[![npm](https://img.shields.io/npm/v/agentpacket?style=for-the-badge&logo=npm&logoColor=white&color=CB3837)](https://www.npmjs.com/package/agentpacket)
[![Stars](https://img.shields.io/github/stars/fyfixCOM/agentpacket?style=for-the-badge&logo=github&logoColor=white&color=f59e0b)](https://github.com/fyfixCOM/agentpacket/stargazers)

### 📦 Carry resumable work between AI agents — by USB, WhatsApp, QR or SMS.
### No server. No cloud. No account.

**Hermes · Antigravity · Claude Code · Cursor · OpenCode · any OpenRouter model**

[Quickstart](#-quickstart) · [How it works](#-how-it-works) · [Features](#-features) · [MCP setup](#-mcp-setup) · [Roadmap](#-roadmap) · [Contributing](#-contributing)

</div>

---

## 📑 Table of contents

- [🎯 Why AgentPacket?](#-why-agentpacket)
- [⚡ Quickstart](#-quickstart)
- [🧩 How it works](#-how-it-works)
- [✨ Features](#-features)
- [🆚 How is this different?](#-how-is-this-different)
- [📦 Installation](#-installation)
- [🔌 MCP setup](#-mcp-setup)
- [🖥️ CLI reference](#️-cli-reference)
- [🌍 Use cases](#-use-cases)
- [🗺️ Roadmap](#️-roadmap)
- [🤝 Contributing](#-contributing)
- [🔒 Security](#-security)
- [📄 License](#-license)

---

## 🎯 Why AgentPacket?

Your agent's context dies with the session: the laptop closes, the quota runs out, the Wi-Fi drops on a train, the field site has no signal.

**AgentPacket** packs a task's goal, progress, decisions and next steps into one portable, optionally encrypted file with a tamper-evident hash chain — so the *next* agent, on the *next* machine, picks up exactly where the last one stopped. Even days later. Even through a chat app.

> 💡 **The one-liner:** memory tools remember *you* across tasks. AgentPacket carries *the work itself* between agents.

---

## ⚡ Quickstart

```bash
pip install agentpacket        # zero dependencies · Python 3.10+

# 1️⃣  Hermes starts a task at home
agentpacket create --title "Ship billing v2" --goal "Ship v2 of the billing API" \
  --author hermes --out work.packet.json

agentpacket add --packet work.packet.json --author hermes \
  --summary "API drafted" --done "routes added" --next "write tests" --file src/api.py

# 2️⃣  Pack it (encrypted) and split it for WhatsApp / SMS / Telegram
AGENTPACKET_PASSPHRASE='…' agentpacket pack  --in work.packet.json --out work.packet
agentpacket split --in work.packet --out chunks.txt

# …or as QR images to photograph / print / scan (pip install "agentpacket[qr]"):
agentpacket qr --in work.packet --out-dir ./qr
agentpacket qr-join --in-dir ./qr --out work.packet   # on the other machine

# 3️⃣  On the other machine, Antigravity reassembles & resumes
agentpacket join   --in chunks.txt --out work.packet
agentpacket verify --in work.packet
agentpacket resume --in work.packet --agent antigravity
```

<img src="assets/terminal.png" alt="AgentPacket terminal demo: create, checkpoint, pack, split, join, verify, resume" width="100%">

<div align="center">
<img src="assets/qr-demo/part-001.png" alt="A real scannable AgentPacket QR chunk (part 1 of 2)" width="260">
<br/>
<em>☝️ A real, scannable QR chunk from the demo packet — scan part 1 & 2, then <code>agentpacket qr-join</code>.</em>
</div>

> 🤖 **No CLI handy?** Paste the resume prompt into *any* model on **OpenRouter** — that's the whole integration.

---

## 🧩 How it works

<img src="assets/workflow.png" alt="AgentPacket workflow: create + checkpoint, pack + encrypt, split + travel, join + verify, resume + continue" width="100%">

1. **Create + checkpoint** — the agent records goal, progress and next steps as it works
2. **Pack + encrypt** — sealed with a SHA-256 hash chain; optional passphrase encryption
3. **Split + travel** — numbered, checksummed chunks for WhatsApp · SMS · QR · USB · email
4. **Join + verify** — reassembles in *any order*; integrity and hash chain checked
5. **Resume + continue** — compact prompt; the next agent continues with **no rework**

**Two agents kept working offline?** `agentpacket merge` de-duplicates checkpoints and *reports conflicts instead of hiding them*.

Full format spec: [`docs/PROTOCOL.md`](docs/PROTOCOL.md) — free for anyone to implement, in any language.

---

## ✨ Features

| | Feature | Details |
|---|---|---|
| 📦 | **Portable packet format** | `agentpacket/1` JSON working file + gzipped `.packet` for travel |
| ⛓️ | **Hash-chained checkpoints** | Tamper-evident history of who did what, and when |
| 🔒 | **Passphrase encryption** | PBKDF2 + HMAC keystream, stdlib-only (see [Security](#-security)) |
| 💬 | **Chat-transport split/join** | WhatsApp · SMS · Telegram · email — survives out-of-order delivery |
| 📷 | **QR transport** | One QR PNG per chunk — photograph/print/scan packets across the air gap (`agentpacket[qr]`) |
| 🧙 | **`agentpacket init` wizard** | Detects your agents and wires MCP config + skill into Hermes, Antigravity, Claude Code, Cursor & OpenCode automatically |
| 🔀 | **Offline merge** | Union checkpoints, de-duplicate, surface conflicts |
| 🧹 | **Redaction** | Best-effort secret scrubbing before you share a packet |
| ⚡ | **Token-lean resume prompts** | Any agent — or cheap OpenRouter model — continues without redoing work |
| 🔌 | **MCP server + CLI + skill** | Hermes · Antigravity · Claude Code · Cursor · OpenCode · all MCP clients |
| 🪶 | **Zero dependencies** | Python ≥ 3.10 stdlib only — made for offline & air-gapped machines |

---

## 🆚 How is this different?

| Existing approach | Why it isn't enough |
|---|---|
| Agent memory (Mem0, deja-vu, …) | Stores *preferences across tasks* inside one vendor — not one task's state you can carry away |
| Handoff MCP servers | Need a shared, always-online server both agents can reach |
| Session converters (casr, …) | Convert sessions on *one* machine between CLIs |
| File transfer (airgap-transfer, `tar` + USB) | Move raw files/models — no checkpoints, no merge, no resume prompt |
| **AgentPacket** | **One file carries the work itself: goal + hash-chained checkpoints + next steps, encrypted, splittable into chat chunks, mergeable after offline branches, resumable anywhere** |

---

## 📦 Installation

```bash
npm install -g agentpacket              # Node wrapper (needs Python >= 3.10)
npx -y agentpacket --help               # …or run it without installing
agentpacket-mcp                         # MCP server (stdio) for Hermes / Antigravity / Claude Code
pip install git+https://github.com/fyfixCOM/agentpacket   # Python, from GitHub
pip install -e ".[qr]"                    # optional: QR code export
uv tool install agentpacket             # or with uv
pipx install agentpacket                # or with pipx
```

<details>
<summary><b>From source (offline-friendly)</b></summary>

```bash
git clone https://github.com/fyfixCOM/agentpacket && cd agentpacket
pip install -e .        # zero dependencies — works fully offline after this
agentpacket --help
```

</details>

---

## 🔌 MCP setup

AgentPacket ships a dependency-free MCP (Model Context Protocol) server over stdio. Pick your client:

<details>
<summary><b>🤖 Hermes Agent</b></summary>

Add to your MCP servers config ([example](examples/mcp-hermes.yaml)):

```yaml
mcp_servers:
  agentpacket:
    command: agentpacket-mcp
    args: []
```

Then copy [`skills/agentpacket/SKILL.md`](skills/agentpacket/SKILL.md) to `~/.hermes/skills/` so Hermes knows when to pack & resume.

</details>

<details>
<summary><b>🚀 Google Antigravity</b></summary>

Add to your MCP config ([example](examples/mcp-antigravity.json)):

```json
{
  "mcpServers": {
    "agentpacket": { "command": "agentpacket-mcp", "args": [] }
  }
}
```

Skill location: `~/.gemini/antigravity/skills/`.

</details>

<details>
<summary><b>🧠 Claude Code</b></summary>

```bash
claude mcp add agentpacket -- uvx --from agentpacket agentpacket-mcp
# …or via npm/npx (no uv needed):
claude mcp add agentpacket -- npx -y agentpacket-mcp
```

([`examples/mcp-claude-code.json`](examples/mcp-claude-code.json) for manual config.)

</details>

<details>
<summary><b>🖱️ Cursor / OpenCode / any MCP client</b></summary>

```json
{
  "mcpServers": {
    "agentpacket": { "command": "agentpacket-mcp", "args": [] }
  }
}
```

Run `agentpacket-mcp` over stdio — no network, no telemetry, no account.

</details>

<details>
<summary><b>🌐 OpenRouter (any model, no MCP needed)</b></summary>

```bash
agentpacket resume --in work.packet --agent openrouter > resume-prompt.md
```

Paste `resume-prompt.md` as your first message to any OpenRouter model. The prompt is deliberately token-lean: goal, done (do-not-redo), next steps, files, constraints.

</details>

### MCP tools

| Tool | What it does |
|---|---|
| `packet_create` | Start a packet for a task you're handing off or resuming later |
| `packet_add_checkpoint` | Record progress: summary, done, next, files touched |
| `packet_resume_prompt` | Render a compact resume prompt for the next agent |
| `packet_verify` | Verify the checkpoint hash chain after transfer |
| `packet_info` | Summarise a packet: status, authors, files, head hash |
| `packet_merge` | Merge two offline branches of the same packet |
| `packet_redact` | Best-effort secret removal before sharing |

---

## 🖥️ CLI reference

| Command | Purpose |
|---|---|
| `agentpacket create` | Create a new packet (plain JSON working file) |
| `agentpacket add` | Append a checkpoint to a packet |
| `agentpacket pack` | Seal + optionally encrypt into a `.packet` file |
| `agentpacket unpack` | Unpack a `.packet` file to plain JSON |
| `agentpacket split` | Split into numbered chat-friendly chunks |
| `agentpacket join` | Reassemble chunks (any order, integrity-checked) |
| `agentpacket merge` | Merge two packets with the same id |
| `agentpacket redact` | Redact likely secrets before sharing |
| `agentpacket qr` | Export a packet as QR PNGs, one chunk per code |
| `agentpacket qr-join` | Reassemble a packet from a folder of QR images |
| `agentpacket init` | Detect installed agents; wire MCP config + skill (`--dry-run` previews) |
| `agentpacket resume` | Print a resume prompt for the next agent |
| `agentpacket verify` | Verify the hash chain |
| `agentpacket info` | Show packet summary |

Run the full offline demo anytime:

```bash
python3 examples/demo.py
```

---

## 🌍 Use cases

- 🧑‍💻 **Developer** — quota dies mid-task in Claude Code; resume in Antigravity or a cheap OpenRouter model
- 🛠️ **Field & disaster teams** — work moves by WhatsApp/USB where there's no signal
- 🚢 **Maritime & rural** — ferries, villages, farms: sneakernet is the network
- 🔐 **Air-gapped labs** — audited, checksummed packets cross the gap legally
- ✈️ **Travelers** — start on the laptop at home, continue on the tablet at the hotel
- 👥 **Teams** — hand a task to a teammate's agent with full history attached

---

## 🗺️ Roadmap

- [x] **v0.1** — format spec, CLI, MCP server, skill-pack, split/join, merge, redact, resume prompts
- [x] **v0.2** — QR transport + `agentpacket init` wizard
- [ ] **v0.3** — SMS transport adapters (GSM modem, Twilio, Africa's Talking)
- [ ] **v0.4** — LoRa / Meshtastic transport for off-grid teams
- [ ] **v1.0** — ed25519 packet signing (author identity across machines), expiry & selective disclosure, visual diff/merge UI

Contributions welcome — especially new transports. See [Contributing](#-contributing).

---

## 🤝 Contributing

The highest-value contributions: **new transports** (QR, SMS, LoRa, email…), **new agent adapters**, and **resume-prompt tuning**. Zero runtime dependencies is a hard rule — offline-first means stdlib-only.

```bash
git clone https://github.com/fyfixCOM/agentpacket && cd agentpacket
pip install -e .
python3 -m unittest discover -s tests -v     # 13 tests
python3 examples/demo.py
```

Read [`CONTRIBUTING.md`](CONTRIBUTING.md) for the full guide.

---

## 🔒 Security

- **Integrity:** every checkpoint is SHA-256 hash-chained; split reassembly is whole-file checksummed
- **Confidentiality:** optional passphrase encryption (PBKDF2-HMAC-SHA256 + HMAC keystream)
- **Honest limits:** the encryption is small and unaudited — fine for chat-app/USB privacy, not a vault. Redaction is best-effort. A packet is *data, not authority* — review received packets before acting on them.

Full model: [`SECURITY.md`](SECURITY.md)

---

## 📄 License

MIT — see [`LICENSE`](LICENSE). The format spec ([`docs/PROTOCOL.md`](docs/PROTOCOL.md)) is free for anyone to implement.

<div align="center">

<img src="assets/logo.png" alt="AgentPacket logo" width="72">

**AgentPacket** — built for an offline-first world 🌍📦

⭐ Star this repo if your agents have ever lost context to a dead battery.

</div>
