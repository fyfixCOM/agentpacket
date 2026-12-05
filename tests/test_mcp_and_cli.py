import os
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from agentpacket.mcp_server import handle  # noqa: E402

ROOT = os.path.join(os.path.dirname(__file__), "..")


class McpTests(unittest.TestCase):
    def test_initialize_and_tools_list(self):
        resp = handle({"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {}})
        self.assertEqual(resp["result"]["serverInfo"]["name"], "agentpacket")
        resp = handle({"jsonrpc": "2.0", "id": 2, "method": "tools/list"})
        names = [t["name"] for t in resp["result"]["tools"]]
        for expected in ("packet_create", "packet_add_checkpoint", "packet_resume_prompt",
                         "packet_verify", "packet_info", "packet_merge", "packet_redact"):
            self.assertIn(expected, names)

    def test_tool_call_flow(self):
        resp = handle({"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": {
            "name": "packet_create",
            "arguments": {"title": "Demo", "goal": "Demo goal", "author": "hermes"}}})
        packet = resp["result"]["structuredContent"]
        resp = handle({"jsonrpc": "2.0", "id": 2, "method": "tools/call", "params": {
            "name": "packet_add_checkpoint",
            "arguments": {"packet": packet, "author": "hermes", "summary": "started",
                          "done": ["setup"], "next": ["build"]}}})
        packet = resp["result"]["structuredContent"]
        resp = handle({"jsonrpc": "2.0", "id": 3, "method": "tools/call", "params": {
            "name": "packet_resume_prompt", "arguments": {"packet": packet, "target_agent": "antigravity"}}})
        text = resp["result"]["content"][0]["text"]
        self.assertIn("build", text)
        resp = handle({"jsonrpc": "2.0", "id": 4, "method": "tools/call", "params": {
            "name": "packet_verify", "arguments": {"packet": packet}}})
        self.assertTrue(resp["result"]["structuredContent"]["ok"])


class CliTests(unittest.TestCase):
    def run_cli(self, *args, env_extra=None):
        env = dict(os.environ)
        env["PYTHONPATH"] = os.path.join(ROOT, "src")
        if env_extra:
            env.update(env_extra)
        return subprocess.run(
            [sys.executable, "-m", "agentpacket", *args],
            capture_output=True, text=True, cwd=ROOT, env=env, timeout=60,
        )

    def test_full_offline_flow(self):
        with tempfile.TemporaryDirectory() as td:
            work = os.path.join(td, "work.packet.json")
            packed = os.path.join(td, "work.packet")
            chunks = os.path.join(td, "chunks.txt")
            rejoined = os.path.join(td, "rejoined.packet")
            prompt = os.path.join(td, "resume.md")

            r = self.run_cli("create", "--title", "Ship v2", "--goal", "Ship billing v2",
                             "--author", "hermes", "--out", work)
            self.assertEqual(r.returncode, 0, r.stderr)
            r = self.run_cli("add", "--packet", work, "--author", "hermes",
                             "--summary", "draft done", "--done", "routes", "--next", "tests")
            self.assertEqual(r.returncode, 0, r.stderr)
            env = {"AGENTPACKET_PASSPHRASE": "test-passphrase-123"}
            r = self.run_cli("pack", "--in", work, "--out", packed, env_extra=env)
            self.assertEqual(r.returncode, 0, r.stderr)
            r = self.run_cli("split", "--in", packed, "--out", chunks, "--size", "200")
            self.assertEqual(r.returncode, 0, r.stderr)
            r = self.run_cli("join", "--in", chunks, "--out", rejoined)
            self.assertEqual(r.returncode, 0, r.stderr)
            r = self.run_cli("verify", "--in", rejoined, env_extra=env)
            self.assertEqual(r.returncode, 0, r.stderr)
            r = self.run_cli("resume", "--in", rejoined, "--agent", "antigravity",
                             "--out", prompt, env_extra=env)
            self.assertEqual(r.returncode, 0, r.stderr)
            with open(prompt, encoding="utf-8") as fh:
                text = fh.read()
            self.assertIn("tests", text)
            self.assertIn("antigravity", text)


if __name__ == "__main__":
    unittest.main()
