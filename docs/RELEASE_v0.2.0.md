# AgentPacket v0.2.0 — QR transport + `agentpacket init` 📦➡️📷

## Highlights

- **QR transport** — `agentpacket qr` exports a packet as numbered QR PNGs (one split chunk per code); `agentpacket qr-join` reassembles them from scanned/photographed images with full integrity checking. Optional extra, core stays zero-dependency:
  ```bash
  pip install "agentpacket[qr]"        # export
  pip install opencv-python-headless   # + scan PNGs back (or pyzbar)
  agentpacket qr --in work.packet --out-dir ./qr
  agentpacket qr-join --in-dir ./qr --out work.packet
  ```
- **`agentpacket init` wizard** — detects installed agents (Hermes, Antigravity, Claude Code, Cursor, OpenCode) and wires the MCP server + bundled skill into each one's real config (JSON merge with `.agentpacket.bak` backups; Hermes YAML text-merge; OpenCode's native format). `--dry-run` previews everything, `--via direct|npx|uvx` chooses how configs invoke the server, `--agents` overrides detection.
- QR decoding is multi-strategy (pyzbar → OpenCV detector → Aruco detector → grayscale/threshold variants) for robustness on real photos.

## Install

```bash
npm install -g agentpacket        # wrapper, updated to 0.2.0 by the publish workflow
pip install git+https://github.com/fyfixCOM/agentpacket
```

## Notes

- No format changes: v0.2.0 packets are fully compatible with v0.1.0 (`agentpacket/1` unchanged).
- The bundled skill now ships inside the Python package (`agentpacket/data/SKILL.md`) so `init` can install it from any install method.

## Next

SMS transport adapters → LoRa/Meshtastic → ed25519 signing → selective disclosure & visual merge UI.
