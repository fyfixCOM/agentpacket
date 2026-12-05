"""`agentpacket init` — detect installed agents and wire up MCP + skill.

Detection is heuristic (config directories under $HOME or the project).
Applying writes/merges each agent's MCP config (with a `.agentpacket.bak`
backup of any file it touches) and copies the bundled AgentPacket skill
into the agent's skills directory. `--dry-run` (the default in tests)
reports the plan without writing anything.

Supported agents: hermes, antigravity, claude-code, cursor, opencode.
"""

from __future__ import annotations

import json
import os
import shutil

AGENT_NAMES = ("hermes", "antigravity", "claude-code", "cursor", "opencode")

# Marker directories (relative to $HOME) that suggest an agent is installed,
# and where its AgentPacket skill should live.
_MARKERS = {
    "hermes": [".hermes"],
    "antigravity": [".gemini/antigravity", ".gemini/config"],
    "claude-code": [".claude"],
    "cursor": [".cursor"],
    "opencode": [".config/opencode"],
}

_SKILL_DIRS = {
    "hermes": ".hermes/skills/agentpacket",
    "antigravity": ".gemini/antigravity/skills/agentpacket",
    "claude-code": ".claude/skills/agentpacket",
    "cursor": ".cursor/skills/agentpacket",
    "opencode": ".config/opencode/skills/agentpacket",
}


def detect_agents(home: str, project: str) -> list[str]:
    found = []
    for name, markers in _MARKERS.items():
        if any(os.path.isdir(os.path.join(home, m)) for m in markers):
            found.append(name)
            continue
        # Project-local signals.
        project_markers = {
            "claude-code": [".claude"],
            "cursor": [".cursor"],
            "opencode": ["opencode.json", ".opencode"],
            "antigravity": [".agents"],
            "hermes": [".hermes"],
        }[name]
        if any(os.path.exists(os.path.join(project, m)) for m in project_markers):
            found.append(name)
    return found


def mcp_entry(via: str) -> dict:
    if via == "npx":
        return {"command": "npx", "args": ["-y", "agentpacket-mcp"]}
    if via == "uvx":
        return {"command": "uvx", "args": ["--from", "agentpacket", "agentpacket-mcp"]}
    if via == "direct":
        return {"command": "agentpacket-mcp", "args": []}
    raise ValueError(f"unknown --via {via!r} (expected direct|npx|uvx)")


def _opencode_entry(via: str) -> dict:
    entry = mcp_entry(via)
    return {"type": "local", "command": [entry["command"], *entry["args"]]}


def _backup(path: str) -> None:
    if os.path.exists(path):
        shutil.copyfile(path, path + ".agentpacket.bak")


def _merge_json(path: str, key: str, agent_key: str, value: dict, apply: bool) -> str:
    """Merge `value` into JSON config at `path` under `key.agent_key`. Returns status."""
    data: dict = {}
    if os.path.exists(path):
        try:
            with open(path, encoding="utf-8") as fh:
                data = json.load(fh)
            if not isinstance(data, dict):
                return "skipped: existing file is not a JSON object"
        except (json.JSONDecodeError, UnicodeDecodeError):
            return "skipped: existing file is not plain JSON (JSONC?) — edit it manually"
    section = data.setdefault(key, {})
    if not isinstance(section, dict):
        return f"skipped: '{key}' in existing config is not an object"
    if section.get(agent_key) == value:
        return "already-configured"
    if not apply:
        return "would-write"
    _backup(path)
    section[agent_key] = value
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(data, fh, indent=2)
        fh.write("\n")
    return "written"


def _hermes_yaml_merge(path: str, via: str, apply: bool) -> str:
    """Insert the agentpacket entry into Hermes' config.yaml (text merge)."""
    entry_lines = [
        "  agentpacket:",
        f"    command: {mcp_entry(via)['command']}",
        "    args: [" + ", ".join(mcp_entry(via)["args"]) + "]",
    ]
    if not os.path.exists(path):
        return "skipped: ~/.hermes/config.yaml not found (see examples/mcp-hermes.yaml)"
    with open(path, encoding="utf-8") as fh:
        text = fh.read()
    if "agentpacket:" in text:
        return "already-configured"
    if not apply:
        return "would-write"
    _backup(path)
    lines = text.splitlines()
    for idx, line in enumerate(lines):
        if line.rstrip() == "mcp_servers:":
            lines[idx + 1:idx + 1] = entry_lines
            break
    else:
        if lines and lines[-1] != "":
            lines.append("")
        lines.append("mcp_servers:")
        lines.extend(entry_lines)
    with open(path, "w", encoding="utf-8") as fh:
        fh.write("\n".join(lines) + "\n")
    return "written"


def _skill_text() -> str:
    try:
        from importlib import resources

        return (resources.files("agentpacket") / "data" / "SKILL.md").read_text(encoding="utf-8")
    except Exception:
        fallback = os.path.join(os.path.dirname(__file__), "data", "SKILL.md")
        with open(fallback, encoding="utf-8") as fh:
            return fh.read()


def _install_skill(home: str, agent: str, apply: bool) -> tuple[str, str]:
    dest_dir = os.path.join(home, _SKILL_DIRS[agent])
    dest = os.path.join(dest_dir, "SKILL.md")
    if not apply:
        return dest, "would-write"
    os.makedirs(dest_dir, exist_ok=True)
    with open(dest, "w", encoding="utf-8") as fh:
        fh.write(_skill_text())
    return dest, "written"


def run_init(home: str, project: str, agents: list[str] | None = None,
             via: str = "direct", apply: bool = True,
             install_skill: bool = True) -> dict:
    home = os.path.expanduser(home)
    project = os.path.abspath(project)
    detected = detect_agents(home, project)
    selected = agents if agents else detected
    unknown = [a for a in selected if a not in AGENT_NAMES]
    if unknown:
        raise ValueError(f"unknown agent(s): {unknown} (expected {list(AGENT_NAMES)})")

    entry = mcp_entry(via)
    actions = []
    for agent in selected:
        action: dict = {"agent": agent}

        if agent == "antigravity":
            cfg = os.path.join(home, ".gemini/antigravity/mcp_config.json")
            action["config_path"] = cfg
            action["config_status"] = _merge_json(cfg, "mcpServers", "agentpacket", entry, apply)
        elif agent == "cursor":
            cfg = os.path.join(home, ".cursor/mcp.json")
            action["config_path"] = cfg
            action["config_status"] = _merge_json(cfg, "mcpServers", "agentpacket", entry, apply)
        elif agent == "claude-code":
            cfg = os.path.join(project, ".mcp.json")
            action["config_path"] = cfg
            action["config_status"] = _merge_json(cfg, "mcpServers", "agentpacket", entry, apply)
        elif agent == "opencode":
            cfg = os.path.join(project, "opencode.json")
            action["config_path"] = cfg
            action["config_status"] = _merge_json(cfg, "mcp", "agentpacket", _opencode_entry(via), apply)
        elif agent == "hermes":
            cfg = os.path.join(home, ".hermes/config.yaml")
            action["config_path"] = cfg
            action["config_status"] = _hermes_yaml_merge(cfg, via, apply)

        if install_skill:
            skill_path, skill_status = _install_skill(home, agent, apply)
            action["skill_path"] = skill_path
            action["skill_status"] = skill_status
        actions.append(action)

    return {
        "dry_run": not apply,
        "via": via,
        "detected_agents": detected,
        "selected_agents": selected,
        "actions": actions,
    }
