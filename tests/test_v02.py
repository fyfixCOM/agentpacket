import json
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from agentpacket.init_wizard import detect_agents, run_init  # noqa: E402
from agentpacket.packet import (  # noqa: E402
    add_checkpoint,
    dumps_packet,
    loads_packet,
    new_packet,
)

try:
    import qrcode  # noqa: F401

    HAS_QR = True
except ImportError:
    HAS_QR = False


def _sample_blob():
    p = new_packet("Ship v2", "Ship billing v2", author="hermes")
    add_checkpoint(p, author="hermes", summary="drafted", done=["routes"], next_steps=["tests"])
    return dumps_packet(p, passphrase="pw-test-123")


class QrTests(unittest.TestCase):
    @unittest.skipUnless(HAS_QR, "qrcode extra not installed (pip install 'agentpacket[qr]')")
    def test_export_writes_pngs_and_roundtrips_if_decoder_available(self):
        from agentpacket.qr import export_qr, import_qr

        blob = _sample_blob()
        with tempfile.TemporaryDirectory() as td:
            paths = export_qr(blob, td, chunk_size=300)
            self.assertGreaterEqual(len(paths), 2)
            for path in paths:
                self.assertTrue(os.path.isfile(path))
                self.assertTrue(path.endswith(".png"))
            try:
                restored = import_qr(td)
            except RuntimeError:
                self.skipTest("no QR decoder backend (pyzbar/opencv) in this environment")
            packet = loads_packet(restored, passphrase="pw-test-123")
            self.assertEqual(packet["title"], "Ship v2")


class InitWizardTests(unittest.TestCase):
    def _fake_home(self, td):
        home = os.path.join(td, "home")
        project = os.path.join(td, "project")
        os.makedirs(os.path.join(home, ".cursor"))
        os.makedirs(os.path.join(home, ".hermes"))
        os.makedirs(project)
        # Pre-existing cursor config with another server that must survive.
        with open(os.path.join(home, ".cursor", "mcp.json"), "w", encoding="utf-8") as fh:
            json.dump({"mcpServers": {"other": {"command": "x", "args": []}}}, fh)
        with open(os.path.join(home, ".hermes", "config.yaml"), "w", encoding="utf-8") as fh:
            fh.write("model: test\nmcp_servers:\n  existing:\n    command: y\n")
        return home, project

    def test_detect_agents(self):
        with tempfile.TemporaryDirectory() as td:
            home, project = self._fake_home(td)
            detected = detect_agents(home, project)
            self.assertIn("cursor", detected)
            self.assertIn("hermes", detected)
            self.assertNotIn("antigravity", detected)

    def test_dry_run_writes_nothing(self):
        with tempfile.TemporaryDirectory() as td:
            home, project = self._fake_home(td)
            report = run_init(home, project, agents=["cursor"], via="npx", apply=False)
            self.assertTrue(report["dry_run"])
            with open(os.path.join(home, ".cursor", "mcp.json"), encoding="utf-8") as fh:
                data = json.load(fh)
            self.assertNotIn("agentpacket", data["mcpServers"])
            self.assertFalse(os.path.exists(os.path.join(home, ".cursor/skills/agentpacket/SKILL.md")))

    def test_apply_merges_configs_and_installs_skill(self):
        with tempfile.TemporaryDirectory() as td:
            home, project = self._fake_home(td)
            report = run_init(home, project, agents=["cursor", "hermes", "opencode"],
                              via="npx", apply=True)
            statuses = {a["agent"]: a["config_status"] for a in report["actions"]}
            self.assertEqual(statuses["cursor"], "written")
            self.assertEqual(statuses["hermes"], "written")
            self.assertEqual(statuses["opencode"], "written")

            with open(os.path.join(home, ".cursor", "mcp.json"), encoding="utf-8") as fh:
                data = json.load(fh)
            self.assertIn("other", data["mcpServers"])  # preserved
            self.assertEqual(data["mcpServers"]["agentpacket"]["command"], "npx")
            self.assertTrue(os.path.exists(os.path.join(home, ".cursor", "mcp.json.agentpacket.bak")))

            with open(os.path.join(home, ".hermes", "config.yaml"), encoding="utf-8") as fh:
                yaml_text = fh.read()
            self.assertIn("agentpacket:", yaml_text)
            self.assertIn("existing:", yaml_text)  # preserved

            with open(os.path.join(project, "opencode.json"), encoding="utf-8") as fh:
                oc = json.load(fh)
            self.assertEqual(oc["mcp"]["agentpacket"]["type"], "local")
            self.assertEqual(oc["mcp"]["agentpacket"]["command"], ["npx", "-y", "agentpacket-mcp"])

            self.assertTrue(os.path.isfile(os.path.join(home, ".cursor/skills/agentpacket/SKILL.md")))

            # Idempotent: second run reports already-configured, no corruption.
            report2 = run_init(home, project, agents=["cursor"], via="npx", apply=True)
            self.assertEqual(report2["actions"][0]["config_status"], "already-configured")


if __name__ == "__main__":
    unittest.main()
