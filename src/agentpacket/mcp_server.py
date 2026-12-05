"""Minimal, dependency-free MCP (Model Context Protocol) server over stdio.

Implements the subset of MCP needed by Hermes, Antigravity, Claude Code,
Cursor, OpenCode and other MCP clients: `initialize`, `ping`, `tools/list`,
`tools/call`. Transport is newline-delimited JSON-RPC 2.0 on stdio, exactly
as MCP stdio clients expect. No network, no telemetry.
"""

from __future__ import annotations

import json
import sys

from .packet import (
    add_checkpoint,
    info,
    merge,
    new_packet,
    redact_packet,
    resume_prompt,
    verify,
)

SERVER_NAME = "agentpacket"
SERVER_VERSION = "0.2.0"
PROTOCOL_VERSION = "2024-11-05"

TOOLS = [
    {
        "name": "packet_create",
        "description": "Create a new AgentPacket for a task you are about to hand off or resume later (e.g. before going offline). Returns the packet JSON; save it as a .packet.json working file.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "title": {"type": "string"},
                "goal": {"type": "string"},
                "author": {"type": "string", "description": "Your agent name, e.g. hermes, antigravity"},
                "constraints": {"type": "array", "items": {"type": "string"}},
            },
            "required": ["title", "goal"],
        },
    },
    {
        "name": "packet_add_checkpoint",
        "description": "Append a checkpoint to a packet: what was done, what is next, files touched. Call this whenever you stop, switch context, or are about to hand off.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "packet": {"type": "object", "description": "The packet JSON object"},
                "author": {"type": "string"},
                "summary": {"type": "string"},
                "done": {"type": "array", "items": {"type": "string"}},
                "next": {"type": "array", "items": {"type": "string"}},
                "notes": {"type": "string"},
                "files_touched": {"type": "array", "items": {"type": "string"}},
                "status": {"type": "string", "enum": ["active", "paused", "blocked", "done"]},
            },
            "required": ["packet", "author", "summary"],
        },
    },
    {
        "name": "packet_resume_prompt",
        "description": "Render a compact resume prompt from a packet, ready to paste into another agent (Hermes, Antigravity, Claude Code, or a cheap OpenRouter model).",
        "inputSchema": {
            "type": "object",
            "properties": {
                "packet": {"type": "object"},
                "target_agent": {"type": "string", "default": "generic"},
            },
            "required": ["packet"],
        },
    },
    {
        "name": "packet_verify",
        "description": "Verify a packet's checkpoint hash chain (detects tampering or corruption after offline transfer).",
        "inputSchema": {
            "type": "object",
            "properties": {"packet": {"type": "object"}},
            "required": ["packet"],
        },
    },
    {
        "name": "packet_info",
        "description": "Summarise a packet: status, checkpoint count, authors, files touched, head hash.",
        "inputSchema": {
            "type": "object",
            "properties": {"packet": {"type": "object"}},
            "required": ["packet"],
        },
    },
    {
        "name": "packet_merge",
        "description": "Merge two packets with the same id that were worked on offline on different machines. Returns the merged packet plus any conflicts.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "a": {"type": "object"},
                "b": {"type": "object"},
            },
            "required": ["a", "b"],
        },
    },
    {
        "name": "packet_redact",
        "description": "Best-effort redaction of likely secrets (API keys, tokens, passwords, emails) before sharing a packet. Always review the result.",
        "inputSchema": {
            "type": "object",
            "properties": {"packet": {"type": "object"}},
            "required": ["packet"],
        },
    },
]


def _result_text(payload) -> dict:
    return {
        "content": [{"type": "text", "text": json.dumps(payload, ensure_ascii=False, indent=2)}],
        "structuredContent": payload if isinstance(payload, dict) else {"result": payload},
    }


def _call_tool(name: str, args: dict) -> dict:
    if name == "packet_create":
        return _result_text(new_packet(
            title=args["title"], goal=args["goal"],
            author=args.get("author", "unknown"),
            constraints=args.get("constraints"),
        ))
    if name == "packet_add_checkpoint":
        packet = args["packet"]
        add_checkpoint(
            packet,
            author=args["author"],
            summary=args["summary"],
            done=args.get("done"),
            next_steps=args.get("next"),
            notes=args.get("notes", ""),
            files_touched=args.get("files_touched"),
            status=args.get("status"),
        )
        return _result_text(packet)
    if name == "packet_resume_prompt":
        prompt = resume_prompt(args["packet"], target_agent=args.get("target_agent", "generic"))
        return {"content": [{"type": "text", "text": prompt}]}
    if name == "packet_verify":
        ok, errors = verify(args["packet"])
        return _result_text({"ok": ok, "errors": errors})
    if name == "packet_info":
        return _result_text(info(args["packet"]))
    if name == "packet_merge":
        merged, conflicts = merge(args["a"], args["b"])
        return _result_text({"packet": merged, "conflicts": conflicts})
    if name == "packet_redact":
        redacted, report = redact_packet(args["packet"])
        return _result_text({"packet": redacted, "report": report})
    raise ValueError(f"unknown tool: {name}")


def handle(request: dict) -> dict | None:
    """Handle one JSON-RPC request. Returns a response dict, or None for notifications."""
    method = request.get("method", "")
    req_id = request.get("id")

    def respond(result):
        return {"jsonrpc": "2.0", "id": req_id, "result": result}

    def respond_error(code, message):
        return {"jsonrpc": "2.0", "id": req_id, "error": {"code": code, "message": message}}

    if method == "initialize":
        return respond({
            "protocolVersion": PROTOCOL_VERSION,
            "capabilities": {"tools": {}},
            "serverInfo": {"name": SERVER_NAME, "version": SERVER_VERSION},
        })
    if method in ("notifications/initialized", "notifications/cancelled"):
        return None
    if method == "ping":
        return respond({})
    if method == "tools/list":
        return respond({"tools": TOOLS})
    if method == "tools/call":
        params = request.get("params", {})
        try:
            return respond(_call_tool(params.get("name", ""), params.get("arguments", {}) or {}))
        except Exception as exc:  # surface tool errors to the client, keep server alive
            return respond({"isError": True, "content": [{"type": "text", "text": f"error: {exc}"}]})
    if req_id is None:
        return None
    return respond_error(-32601, f"method not found: {method}")


def main() -> int:
    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        try:
            request = json.loads(line)
        except json.JSONDecodeError:
            continue
        response = handle(request)
        if response is not None:
            sys.stdout.write(json.dumps(response, ensure_ascii=False) + "\n")
            sys.stdout.flush()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
