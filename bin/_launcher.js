#!/usr/bin/env node
"use strict";
/**
 * Shared launcher for the AgentPacket npm wrapper.
 *
 * The AgentPacket core is Python (zero dependencies, stdlib only). This
 * launcher locates a Python >= 3.10 interpreter, puts the bundled `src/`
 * directory on PYTHONPATH, and execs the requested module with stdio
 * inherited — so `agentpacket-mcp` behaves exactly like a native MCP
 * stdio server for Hermes, Antigravity, Claude Code, Cursor, etc.
 */

const { spawn, spawnSync } = require("child_process");
const path = require("path");

function findPython() {
  const candidates = [];
  if (process.env.AGENTPACKET_PYTHON) candidates.push(process.env.AGENTPACKET_PYTHON);
  candidates.push("python3", "python");
  for (const candidate of candidates) {
    const result = spawnSync(
      candidate,
      ["-c", "import sys; raise SystemExit(0 if sys.version_info >= (3, 10) else 1)"],
      { stdio: "ignore" }
    );
    if (result.status === 0) return candidate;
  }
  return null;
}

function run(moduleName) {
  const python = findPython();
  if (!python) {
    console.error(
      "AgentPacket: Python >= 3.10 was not found on PATH.\n" +
        "Install Python 3.10+ (https://www.python.org/downloads/) or set\n" +
        "AGENTPACKET_PYTHON to a suitable interpreter, then retry."
    );
    process.exit(1);
  }

  const srcDir = path.join(__dirname, "..", "src");
  const env = {
    ...process.env,
    PYTHONPATH: srcDir + (process.env.PYTHONPATH ? path.delimiter + process.env.PYTHONPATH : ""),
  };

  const child = spawn(python, ["-m", moduleName, ...process.argv.slice(2)], {
    stdio: "inherit",
    env,
  });

  child.on("error", (err) => {
    console.error(`AgentPacket: failed to start ${python}: ${err.message}`);
    process.exit(1);
  });

  child.on("exit", (code, signal) => {
    if (signal) {
      process.kill(process.pid, signal);
    } else {
      process.exit(code === null || code === undefined ? 1 : code);
    }
  });
}

module.exports = { run, findPython };
