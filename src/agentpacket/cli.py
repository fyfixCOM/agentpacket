"""Command line interface for AgentPacket.

Examples:
    agentpacket create --title "Fix API" --goal "Ship v2" --author hermes --out work.packet.json
    agentpacket add --packet work.packet.json --author hermes --summary "API drafted" --done "routes added" --next "write tests"
    agentpacket pack --in work.packet.json --out work.packet            # encrypted if AGENTPACKET_PASSPHRASE is set
    agentpacket split --in work.packet --out chunks.txt                  # paste into WhatsApp/SMS/Telegram
    agentpacket qr --in work.packet --out-dir ./qr                       # one QR PNG per chunk (pip install "agentpacket[qr]")
    agentpacket qr-join --in-dir ./qr --out work.packet                  # reassemble from scanned QR images
    agentpacket resume --in work.packet --agent antigravity              # prints a resume prompt
    agentpacket init --dry-run                                           # preview agent detection + config writes
    agentpacket init --via npx                                           # wire MCP config + skill into detected agents
"""

from __future__ import annotations

import argparse
import json
import os
import sys

from .packet import (
    add_checkpoint,
    dumps_packet,
    info,
    join_text,
    load_any,
    loads_packet,
    merge,
    new_packet,
    redact_packet,
    resume_prompt,
    split_text,
    verify,
)


def _passphrase(args) -> str | None:
    if getattr(args, "passphrase", None):
        print("warning: --passphrase on the command line is visible in shell history; prefer AGENTPACKET_PASSPHRASE", file=sys.stderr)
        return args.passphrase
    return os.environ.get("AGENTPACKET_PASSPHRASE")


def _read(path: str, passphrase: str | None) -> dict:
    with open(path, "rb") as fh:
        return load_any(fh.read(), passphrase=passphrase)


def _write_plain(packet: dict, path: str) -> None:
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(packet, fh, indent=2, ensure_ascii=False)
        fh.write("\n")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="agentpacket", description="Sneakernet for AI agents — carry resumable work between agents, offline.")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p = sub.add_parser("create", help="create a new packet (plain JSON working file)")
    p.add_argument("--title", required=True)
    p.add_argument("--goal", required=True)
    p.add_argument("--author", default="unknown")
    p.add_argument("--constraint", action="append", default=[])
    p.add_argument("--out", required=True)

    p = sub.add_parser("add", help="append a checkpoint to a packet")
    p.add_argument("--packet", required=True, help="path to .packet.json or .packet file (rewritten in place)")
    p.add_argument("--author", required=True)
    p.add_argument("--summary", required=True)
    p.add_argument("--done", action="append", default=[])
    p.add_argument("--next", action="append", default=[])
    p.add_argument("--file", action="append", default=[], dest="files")
    p.add_argument("--notes", default="")
    p.add_argument("--status", choices=["active", "paused", "blocked", "done"])
    p.add_argument("--passphrase")

    p = sub.add_parser("pack", help="pack a plain packet JSON into a .packet file")
    p.add_argument("--in", dest="inp", required=True)
    p.add_argument("--out", required=True)
    p.add_argument("--passphrase", help="encrypt (or set AGENTPACKET_PASSPHRASE)")

    p = sub.add_parser("unpack", help="unpack a .packet file to plain JSON")
    p.add_argument("--in", dest="inp", required=True)
    p.add_argument("--out", required=True)
    p.add_argument("--passphrase")

    p = sub.add_parser("resume", help="print a resume prompt for the next agent")
    p.add_argument("--in", dest="inp", required=True)
    p.add_argument("--agent", default="generic", help="target agent label, e.g. hermes, antigravity, openrouter")
    p.add_argument("--out", help="write prompt to this file instead of stdout")
    p.add_argument("--passphrase")

    p = sub.add_parser("verify", help="verify the hash chain of a packet")
    p.add_argument("--in", dest="inp", required=True)
    p.add_argument("--passphrase")

    p = sub.add_parser("info", help="show packet summary")
    p.add_argument("--in", dest="inp", required=True)
    p.add_argument("--passphrase")

    p = sub.add_parser("split", help="split a .packet file into chat-friendly text chunks")
    p.add_argument("--in", dest="inp", required=True)
    p.add_argument("--out", required=True)
    p.add_argument("--size", type=int, default=800, help="characters per chunk (default 800)")

    p = sub.add_parser("join", help="reassemble a .packet file from split chunks")
    p.add_argument("--in", dest="inp", required=True)
    p.add_argument("--out", required=True)

    p = sub.add_parser("merge", help="merge two packets with the same id (offline branches)")
    p.add_argument("--a", required=True)
    p.add_argument("--b", required=True)
    p.add_argument("--out", required=True)
    p.add_argument("--passphrase")

    p = sub.add_parser("redact", help="redact likely secrets before sharing a packet")
    p.add_argument("--in", dest="inp", required=True)
    p.add_argument("--out", required=True)
    p.add_argument("--passphrase")

    p = sub.add_parser("qr", help="export a .packet file as QR PNGs, one chunk per code (needs agentpacket[qr])")
    p.add_argument("--in", dest="inp", required=True)
    p.add_argument("--out-dir", required=True)
    p.add_argument("--size", type=int, default=600, help="characters per QR chunk (default 600; smaller = easier to scan)")

    p = sub.add_parser("qr-join", help="reassemble a .packet file from a directory of QR images")
    p.add_argument("--in-dir", required=True)
    p.add_argument("--out", required=True)

    p = sub.add_parser("init", help="detect installed agents and wire up MCP config + skill")
    p.add_argument("--agents", help="comma-separated subset: hermes,antigravity,claude-code,cursor,opencode (default: detected)")
    p.add_argument("--via", choices=["direct", "npx", "uvx"], default="direct",
                   help="how configs should invoke the MCP server (default: direct = agentpacket-mcp on PATH)")
    p.add_argument("--home", default=os.path.expanduser("~"), help="home directory to inspect (default: $HOME)")
    p.add_argument("--project", default=".", help="project directory for project-scoped configs (default: .)")
    p.add_argument("--dry-run", action="store_true", help="show the plan without writing any files")
    p.add_argument("--no-skill", action="store_true", help="do not install the AgentPacket skill")

    args = parser.parse_args(argv)
    pw = _passphrase(args)

    try:
        if args.cmd == "create":
            packet = new_packet(args.title, args.goal, author=args.author, constraints=args.constraint)
            _write_plain(packet, args.out)
            print(f"created {args.out} (id={packet['id']})")

        elif args.cmd == "add":
            with open(args.packet, "rb") as fh:
                raw = fh.read()
            packet = load_any(raw, passphrase=pw)
            was_envelope = b'"magic"' in raw[:200] and b'AGENTPACKET' in raw[:200]
            add_checkpoint(packet, author=args.author, summary=args.summary,
                           done=args.done, next_steps=args.next,
                           notes=args.notes, files_touched=args.files, status=args.status)
            if was_envelope:
                with open(args.packet, "wb") as fh:
                    fh.write(dumps_packet(packet, passphrase=pw))
            else:
                _write_plain(packet, args.packet)
            print(f"checkpoint added ({len(packet['checkpoints'])} total)")

        elif args.cmd == "pack":
            packet = _read(args.inp, pw)
            with open(args.out, "wb") as fh:
                fh.write(dumps_packet(packet, passphrase=pw))
            print(f"packed {args.inp} -> {args.out}" + (" (encrypted)" if pw else " (plain)"))

        elif args.cmd == "unpack":
            with open(args.inp, "rb") as fh:
                packet = loads_packet(fh.read(), passphrase=pw)
            _write_plain(packet, args.out)
            print(f"unpacked {args.inp} -> {args.out}")

        elif args.cmd == "resume":
            packet = _read(args.inp, pw)
            prompt = resume_prompt(packet, target_agent=args.agent)
            if args.out:
                with open(args.out, "w", encoding="utf-8") as fh:
                    fh.write(prompt)
                print(f"resume prompt written to {args.out}")
            else:
                sys.stdout.write(prompt)

        elif args.cmd == "verify":
            packet = _read(args.inp, pw)
            ok, errors = verify(packet)
            if ok:
                print(f"OK: packet {packet.get('id')} — hash chain valid ({len(packet.get('checkpoints', []))} checkpoints)")
            else:
                for err in errors:
                    print(f"FAIL: {err}", file=sys.stderr)
                return 1

        elif args.cmd == "info":
            packet = _read(args.inp, pw)
            print(json.dumps(info(packet), indent=2, ensure_ascii=False))

        elif args.cmd == "split":
            with open(args.inp, "rb") as fh:
                data = fh.read()
            loads_packet(data) if b'"encrypted": false' in data else None
            text = split_text(data, chunk_size=args.size)
            with open(args.out, "w", encoding="utf-8") as fh:
                fh.write(text)
            n = text.count("AGENTPACKET-SPLIT/1")
            print(f"split into {n} part(s) -> {args.out} (paste each part into WhatsApp/SMS/Telegram, in order)")

        elif args.cmd == "join":
            with open(args.inp, encoding="utf-8") as fh:
                data = join_text(fh.read())
            with open(args.out, "wb") as fh:
                fh.write(data)
            print(f"reassembled {args.inp} -> {args.out} (integrity verified)")

        elif args.cmd == "merge":
            a = _read(args.a, pw)
            b = _read(args.b, pw)
            merged, conflicts = merge(a, b)
            _write_plain(merged, args.out)
            print(f"merged -> {args.out} ({len(merged['checkpoints'])} checkpoints, {len(conflicts)} conflict(s))")
            for c in conflicts:
                print(f"  conflict: {c}", file=sys.stderr)

        elif args.cmd == "redact":
            packet = _read(args.inp, pw)
            redacted, report = redact_packet(packet)
            _write_plain(redacted, args.out)
            print(f"redacted {report['total']} item(s) {report['by_type']} -> {args.out}")
            print("warning: redaction is best-effort. Review the output before sharing.", file=sys.stderr)

        elif args.cmd == "qr":
            from .qr import export_qr

            with open(args.inp, "rb") as fh:
                data = fh.read()
            paths = export_qr(data, args.out_dir, chunk_size=args.size)
            print(f"wrote {len(paths)} QR image(s) to {args.out_dir} (scan in filename order)")

        elif args.cmd == "qr-join":
            from .qr import import_qr

            data = import_qr(args.in_dir)
            with open(args.out, "wb") as fh:
                fh.write(data)
            print(f"reassembled QR images from {args.in_dir} -> {args.out} (integrity verified)")

        elif args.cmd == "init":
            from .init_wizard import run_init

            agents = [a.strip() for a in args.agents.split(",") if a.strip()] if args.agents else None
            report = run_init(
                home=args.home,
                project=args.project,
                agents=agents,
                via=args.via,
                apply=not args.dry_run,
                install_skill=not args.no_skill,
            )
            print(f"detected agents: {', '.join(report['detected_agents']) or '(none found — pass --agents)'}")
            for action in report["actions"]:
                print(f"- {action['agent']}: config {action.get('config_status')} ({action.get('config_path')})"
                      + (f"; skill {action.get('skill_status')} ({action.get('skill_path')})" if "skill_status" in action else ""))
            if report["dry_run"]:
                print("dry-run: no files were written. Re-run without --dry-run to apply.")

    except (ValueError, FileNotFoundError, RuntimeError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
