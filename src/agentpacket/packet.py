"""Core AgentPacket logic: creation, hash-chained checkpoints, packing,
splitting for chat transports (WhatsApp/SMS/QR), offline merge, redaction,
verification and resume-prompt generation.

A packet is plain JSON internally::

    {
      "format": "agentpacket/1",
      "id": "<uuid4 hex>",
      "title": "...",
      "goal": "...",
      "status": "active" | "paused" | "blocked" | "done",
      "created_at": "2026-01-01T00:00:00Z",
      "updated_at": "...",
      "constraints": ["..."],
      "files_touched": ["src/app.py"],
      "checkpoints": [
        {"ts": "...", "author": "hermes", "summary": "...",
         "done": ["..."], "next": ["..."], "notes": "",
         "files_touched": ["..."], "prev_hash": "...", "hash": "..."}
      ],
      "meta": {}
    }

Each checkpoint hash covers its own content plus the previous checkpoint's
hash, so tampering with history is detectable with :func:`verify`.
"""

from __future__ import annotations

import base64
import copy
import gzip
import hashlib
import json
import re
import uuid
from datetime import datetime, timezone

from . import crypto

FORMAT = "agentpacket/1"
MAGIC = "AGENTPACKET/1"
GENESIS = "GENESIS"
SPLIT_MAGIC = "AGENTPACKET-SPLIT/1"


def _now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _canonical(obj) -> bytes:
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")


def _checkpoint_hash(prev_hash: str, cp: dict) -> str:
    body = {k: v for k, v in cp.items() if k not in ("hash", "index")}
    return hashlib.sha256(prev_hash.encode("utf-8") + b":" + _canonical(body)).hexdigest()


# --------------------------------------------------------------------------- #
# Creation / checkpoints
# --------------------------------------------------------------------------- #

def new_packet(title: str, goal: str, author: str = "unknown",
               constraints: list[str] | None = None) -> dict:
    now = _now()
    packet = {
        "format": FORMAT,
        "id": uuid.uuid4().hex,
        "title": title,
        "goal": goal,
        "status": "active",
        "created_at": now,
        "updated_at": now,
        "constraints": list(constraints or []),
        "files_touched": [],
        "checkpoints": [],
        "meta": {"created_by": author},
    }
    return packet


def add_checkpoint(packet: dict, author: str, summary: str,
                   done: list[str] | None = None,
                   next_steps: list[str] | None = None,
                   notes: str = "",
                   files_touched: list[str] | None = None,
                   status: str | None = None,
                   ts: str | None = None) -> dict:
    """Append a checkpoint to `packet` (mutates and returns it)."""
    prev_hash = packet["checkpoints"][-1]["hash"] if packet["checkpoints"] else GENESIS
    cp = {
        "ts": ts or _now(),
        "author": author,
        "summary": summary,
        "done": list(done or []),
        "next": list(next_steps or []),
        "notes": notes,
        "files_touched": list(files_touched or []),
        "prev_hash": prev_hash,
    }
    cp["hash"] = _checkpoint_hash(prev_hash, cp)
    packet["checkpoints"].append(cp)
    packet["updated_at"] = cp["ts"]
    if status:
        packet["status"] = status
    for f in cp["files_touched"]:
        if f not in packet["files_touched"]:
            packet["files_touched"].append(f)
    return packet


def rechain(packet: dict) -> dict:
    """Recompute the hash chain in-place (used after merge/redaction)."""
    prev = GENESIS
    # Preserve a record of the original head hashes when re-chaining a merge.
    for cp in packet["checkpoints"]:
        cp["prev_hash"] = prev
        cp["hash"] = _checkpoint_hash(prev, cp)
        prev = cp["hash"]
    return packet


def verify(packet: dict) -> tuple[bool, list[str]]:
    """Verify format and the checkpoint hash chain. Returns (ok, errors)."""
    errors: list[str] = []
    if packet.get("format") != FORMAT:
        errors.append(f"unsupported format: {packet.get('format')!r} (expected {FORMAT!r})")
    seen_hashes = set()
    for i, cp in enumerate(packet.get("checkpoints", [])):
        expected = _checkpoint_hash(cp.get("prev_hash", ""), cp)
        if expected != cp.get("hash"):
            errors.append(f"checkpoint {i} ({cp.get('ts')}): hash mismatch — content was altered after it was sealed")
        if cp.get("hash") in seen_hashes:
            errors.append(f"checkpoint {i}: duplicate hash")
        seen_hashes.add(cp.get("hash"))
    return (not errors, errors)


def info(packet: dict) -> dict:
    authors = sorted({cp.get("author", "?") for cp in packet.get("checkpoints", [])})
    return {
        "id": packet.get("id"),
        "title": packet.get("title"),
        "goal": packet.get("goal"),
        "status": packet.get("status"),
        "created_at": packet.get("created_at"),
        "updated_at": packet.get("updated_at"),
        "checkpoints": len(packet.get("checkpoints", [])),
        "authors": authors,
        "files_touched": packet.get("files_touched", []),
        "head_hash": packet["checkpoints"][-1]["hash"] if packet.get("checkpoints") else None,
        "merges": len(packet.get("meta", {}).get("merges", [])),
    }


# --------------------------------------------------------------------------- #
# Pack / unpack (.packet files)
# --------------------------------------------------------------------------- #

def dumps_packet(packet: dict, passphrase: str | None = None) -> bytes:
    """Serialise a packet to `.packet` bytes (JSON envelope, gzipped payload)."""
    raw = _canonical(packet)
    compressed = gzip.compress(raw)
    envelope: dict = {"magic": MAGIC, "version": 1}
    if passphrase:
        envelope["encrypted"] = True
        envelope.update(crypto.encrypt(compressed, passphrase))
    else:
        envelope["encrypted"] = False
        envelope["sha256"] = hashlib.sha256(raw).hexdigest()
        envelope["data"] = base64.b64encode(compressed).decode("ascii")
    return json.dumps(envelope, indent=2).encode("utf-8")


def loads_packet(data: bytes, passphrase: str | None = None) -> dict:
    """Parse `.packet` bytes back into a packet dict."""
    try:
        envelope = json.loads(data.decode("utf-8"))
    except Exception as exc:
        raise ValueError(f"not an AgentPacket file: {exc}") from exc
    if envelope.get("magic") != MAGIC:
        raise ValueError("not an AgentPacket file (bad magic header)")
    if envelope.get("encrypted"):
        if not passphrase:
            raise ValueError("packet is encrypted: pass a passphrase (AGENTPACKET_PASSPHRASE env or --passphrase)")
        compressed = crypto.decrypt(envelope, passphrase)
    else:
        compressed = base64.b64decode(envelope["data"])
    raw = gzip.decompress(compressed)
    if not envelope.get("encrypted") and envelope.get("sha256"):
        if hashlib.sha256(raw).hexdigest() != envelope["sha256"]:
            raise ValueError("integrity check failed: payload sha256 mismatch")
    return json.loads(raw.decode("utf-8"))


def load_any(data: bytes, passphrase: str | None = None) -> dict:
    """Load either a plain packet JSON or a packed `.packet` envelope."""
    try:
        obj = json.loads(data.decode("utf-8"))
    except Exception as exc:
        raise ValueError(f"cannot parse packet file: {exc}") from exc
    if isinstance(obj, dict) and obj.get("magic") == MAGIC:
        return loads_packet(data, passphrase=passphrase)
    if isinstance(obj, dict) and obj.get("format") == FORMAT:
        return obj
    raise ValueError("unrecognised packet file (expected agentpacket/1 JSON or AGENTPACKET/1 envelope)")


# --------------------------------------------------------------------------- #
# Split / join for chat transports (WhatsApp, SMS, Telegram, QR, email)
# --------------------------------------------------------------------------- #

def split_text(data: bytes, chunk_size: int = 800) -> str:
    """Split packet bytes into numbered, checksummed text parts.

    Each part is a self-describing block that can be pasted into WhatsApp,
    SMS, Telegram, email or shown as QR payloads. Reassemble with
    :func:`join_text`.
    """
    if chunk_size < 64:
        raise ValueError("chunk_size too small (min 64)")
    text = data.decode("utf-8")
    digest = hashlib.sha256(data).hexdigest()
    chunks = [text[i:i + chunk_size] for i in range(0, len(text), chunk_size)] or [""]
    total = len(chunks)
    blocks = []
    for idx, chunk in enumerate(chunks, start=1):
        blocks.append(
            f"{SPLIT_MAGIC} part={idx}/{total} sha256={digest}\n{chunk}\nAGENTPACKET-ENDPART"
        )
    return "\n".join(blocks)


def join_text(text: str) -> bytes:
    """Reassemble packet bytes from :func:`split_text` output (any order)."""
    pattern = re.compile(
        re.escape(SPLIT_MAGIC) + r" part=(\d+)/(\d+) sha256=([0-9a-f]{64})\n(.*?)\nAGENTPACKET-ENDPART",
        re.DOTALL,
    )
    parts: dict[int, str] = {}
    total = None
    digest = None
    for m in pattern.finditer(text):
        idx, tot, sha, chunk = int(m.group(1)), int(m.group(2)), m.group(3), m.group(4)
        if total is None:
            total, digest = tot, sha
        if idx in parts:
            raise ValueError(f"duplicate part {idx}")
        parts[idx] = chunk
    if total is None:
        raise ValueError("no AGENTPACKET-SPLIT parts found in input")
    missing = [i for i in range(1, total + 1) if i not in parts]
    if missing:
        raise ValueError(f"missing parts: {missing} (have {sorted(parts)}, expected 1..{total})")
    data = "".join(parts[i] for i in range(1, total + 1)).encode("utf-8")
    if hashlib.sha256(data).hexdigest() != digest:
        raise ValueError("integrity check failed: reassembled sha256 mismatch (a chunk was altered in transit)")
    return data


# --------------------------------------------------------------------------- #
# Offline merge
# --------------------------------------------------------------------------- #

def merge(a: dict, b: dict) -> tuple[dict, list[str]]:
    """Merge two packets that share the same `id` (worked on offline, separately).

    Checkpoints are unioned by hash, de-duplicated and ordered by timestamp.
    Two checkpoints with the same timestamp + author but different content
    are reported as conflicts (both are kept — nothing is silently dropped).
    The merged chain is re-sealed; parent head hashes are recorded in
    `meta.merges` for audit.
    """
    if a.get("id") != b.get("id"):
        raise ValueError("cannot merge packets with different ids (they are different tasks)")
    merged = copy.deepcopy(a)
    by_hash: dict[str, dict] = {}
    for cp in a.get("checkpoints", []) + b.get("checkpoints", []):
        by_hash[cp["hash"]] = cp

    conflicts: list[str] = []
    by_key: dict[tuple, dict] = {}
    for cp in by_hash.values():
        key = (cp.get("ts"), cp.get("author"))
        if key in by_key and by_key[key]["hash"] != cp["hash"]:
            conflicts.append(
                f"conflicting checkpoints at {cp.get('ts')} by {cp.get('author')}: "
                f"kept both ({by_key[key]['hash'][:8]}… and {cp['hash'][:8]}…)"
            )
        else:
            by_key[key] = cp

    checkpoints = sorted(by_hash.values(), key=lambda c: (c.get("ts", ""), c.get("hash", "")))
    merged["checkpoints"] = checkpoints
    # Status follows the most recently updated side.
    newer = b if b.get("updated_at", "") >= a.get("updated_at", "") else a
    merged["status"] = newer.get("status", a.get("status", "active"))
    merged["updated_at"] = max(a.get("updated_at", ""), b.get("updated_at", ""))
    merged["files_touched"] = sorted(set(a.get("files_touched", [])) | set(b.get("files_touched", [])))
    merged.setdefault("meta", {}).setdefault("merges", []).append({
        "ts": _now(),
        "parents": [
            a["checkpoints"][-1]["hash"] if a.get("checkpoints") else GENESIS,
            b["checkpoints"][-1]["hash"] if b.get("checkpoints") else GENESIS,
        ],
        "conflicts": len(conflicts),
    })
    rechain(merged)
    return merged, conflicts


# --------------------------------------------------------------------------- #
# Redaction
# --------------------------------------------------------------------------- #

_REDACTIONS: list[tuple[str, re.Pattern]] = [
    ("private_key", re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----.*?-----END [A-Z ]*PRIVATE KEY-----", re.DOTALL)),
    ("aws_key", re.compile(r"\bAKIA[0-9A-Z]{16}\b")),
    ("github_token", re.compile(r"\b(?:ghp|gho|ghu|ghs|ghr)_[A-Za-z0-9]{20,}\b")),
    ("github_pat", re.compile(r"\bgithub_pat_[A-Za-z0-9_]{20,}\b")),
    ("api_key", re.compile(r"\bsk-[A-Za-z0-9_-]{16,}\b")),
    ("bearer", re.compile(r"\bBearer\s+\S+", re.IGNORECASE)),
    ("secret_assignment", re.compile(r"(?i)\b(password|passwd|secret|api[_-]?key|token)\b\s*[:=]\s*\S+")),
    ("email", re.compile(r"\b[\w.+-]+@[\w-]+\.[\w.]+\b")),
]


def redact_packet(packet: dict) -> tuple[dict, dict]:
    """Best-effort secret redaction. Returns (redacted_packet, report).

    Redaction changes checkpoint content, so the hash chain is re-sealed and
    `meta.redactions` records what was removed. This is a safety net, not a
    guarantee — review before sharing.
    """
    redacted = copy.deepcopy(packet)
    counts: dict[str, int] = {}

    def walk(value):
        if isinstance(value, str):
            out = value
            for name, pattern in _REDACTIONS:
                out, n = pattern.subn(f"[REDACTED:{name}]", out)
                if n:
                    counts[name] = counts.get(name, 0) + n
            return out
        if isinstance(value, list):
            return [walk(v) for v in value]
        if isinstance(value, dict):
            return {k: walk(v) for k, v in value.items()}
        return value

    # Hashes are recomputed by rechain(); never redact the chain fields.
    for cp in redacted.get("checkpoints", []):
        for field in ("summary", "notes"):
            cp[field] = walk(cp.get(field, ""))
        cp["done"] = walk(cp.get("done", []))
        cp["next"] = walk(cp.get("next", []))
        cp["files_touched"] = walk(cp.get("files_touched", []))
    redacted["constraints"] = walk(redacted.get("constraints", []))
    rechain(redacted)
    report = {"total": sum(counts.values()), "by_type": counts}
    redacted.setdefault("meta", {})["redactions"] = report
    return redacted, report


# --------------------------------------------------------------------------- #
# Resume prompt
# --------------------------------------------------------------------------- #

def resume_prompt(packet: dict, target_agent: str = "generic") -> str:
    """Render a compact, token-lean prompt to hand to the next agent."""
    done_items: list[str] = []
    for cp in packet.get("checkpoints", []):
        done_items.extend(cp.get("done", []))

    last = packet["checkpoints"][-1] if packet.get("checkpoints") else None
    next_steps = list(last.get("next", [])) if last else []
    files = packet.get("files_touched", [])
    constraints = packet.get("constraints", [])

    lines = [
        f"# Resume: {packet.get('title', 'Untitled task')}",
        "",
        f"You are picking up an in-progress task (previously worked on by: "
        f"{', '.join(info(packet)['authors']) or 'unknown'}). "
        f"Target agent: {target_agent}.",
        "",
        f"**Goal:** {packet.get('goal', '')}",
        f"**Status:** {packet.get('status', 'active')}",
        "",
        "## Already done (do NOT redo)",
    ]
    lines += [f"- [x] {d}" for d in done_items] or ["- (nothing recorded yet)"]
    lines += ["", "## Next steps (start here)"]
    lines += [f"{i}. {n}" for i, n in enumerate(next_steps, 1)] or ["1. Review the checkpoints below and continue from the goal."]
    if files:
        lines += ["", "## Files touched"] + [f"- `{f}`" for f in files]
    if constraints:
        lines += ["", "## Constraints"] + [f"- {c}" for c in constraints]
    if packet.get("checkpoints"):
        lines += ["", "## Recent checkpoints"]
        for cp in packet["checkpoints"][-3:]:
            lines.append(f"- **{cp.get('ts')} · {cp.get('author')}**: {cp.get('summary')}")
    lines += [
        "",
        "## Instructions",
        "- Continue from the first unfinished next step; do not repeat work listed as done.",
        "- If a file mentioned above has changed since its checkpoint, inspect it before editing.",
        "- When you stop, add a new checkpoint (summary, done, next) so the next agent can resume the same way.",
        f"- Packet id: `{packet.get('id')}` · checkpoints: {len(packet.get('checkpoints', []))} · head: `{(info(packet)['head_hash'] or '')[:12]}`",
    ]
    return "\n".join(lines) + "\n"
