# Contributing to AgentPacket

The easiest, highest-value contributions:

1. **New transports** — adapters that carry split chunks over a new channel
   (QR codes, SMS gateways, LoRa/Meshtastic, email, Bluetooth, …). Transports
   only need to move text blocks produced by `agentpacket split`.
2. **New agent adapters** — install snippets + skills for agents we don't
   cover yet (see `examples/` and `skills/agentpacket/SKILL.md`).
3. **Resume-prompt tuning** — better, leaner prompts per target agent.
4. **Bug reports with packets** — attach a minimal `.packet.json` that
   reproduces the problem (redact secrets first).

## Dev setup

```bash
git clone https://github.com/<you>/agentpacket && cd agentpacket
python3 -m venv .venv && source .venv/bin/activate
pip install -e .
python3 -m unittest discover -s tests -v
python3 examples/demo.py
```

## Ground rules

- **Zero runtime dependencies.** Standard library only — this is a feature
  for offline/air-gapped use. Proposals to add a dependency need a strong case.
- Format changes need a spec update in `docs/PROTOCOL.md` and a version bump
  (`agentpacket/2`), never a silent change to v1.
- Keep the core transport-agnostic: new channels belong in adapters, not in
  `packet.py`.
- Tests for new behaviour, please — especially around merge/redact/verify.

## Roadmap ideas (pick one!)

- QR-code transport (chunk → QR images / animated QR)
- SMS transport via local GSM modem / Twilio / Africa's Talking
- Packet signing with ed25519 (author identity across machines)
- Expiry + selective disclosure (share goal+next steps, hide file contents)
- Web UI to diff/merge two packets visually
- Native adapters: Hermes plugin, Antigravity skill install script
