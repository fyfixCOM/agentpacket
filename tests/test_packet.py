import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from agentpacket.packet import (  # noqa: E402
    add_checkpoint,
    dumps_packet,
    join_text,
    loads_packet,
    merge,
    new_packet,
    redact_packet,
    resume_prompt,
    split_text,
    verify,
)


def sample_packet():
    p = new_packet("Fix API", "Ship v2 of the billing API", author="hermes",
                   constraints=["never touch billing.py totals"])
    add_checkpoint(p, author="hermes", summary="API drafted",
                   done=["routes added", "schema migrated"],
                   next_steps=["write tests", "run load test"],
                   files_touched=["src/api.py"])
    return p


class PackTests(unittest.TestCase):
    def test_plain_roundtrip(self):
        p = sample_packet()
        out = loads_packet(dumps_packet(p))
        self.assertEqual(out["id"], p["id"])
        self.assertEqual(len(out["checkpoints"]), 1)

    def test_encrypted_roundtrip_and_wrong_passphrase(self):
        p = sample_packet()
        blob = dumps_packet(p, passphrase="correct horse battery staple")
        out = loads_packet(blob, passphrase="correct horse battery staple")
        self.assertEqual(out["title"], "Fix API")
        with self.assertRaises(ValueError):
            loads_packet(blob, passphrase="wrong")
        with self.assertRaises(ValueError):
            loads_packet(blob)  # passphrase required

    def test_verify_detects_tampering(self):
        p = sample_packet()
        ok, errors = verify(p)
        self.assertTrue(ok, errors)
        p["checkpoints"][0]["summary"] = "quietly changed history"
        ok, errors = verify(p)
        self.assertFalse(ok)
        self.assertTrue(any("hash mismatch" in e for e in errors))


class SplitJoinTests(unittest.TestCase):
    def test_roundtrip_in_order_and_shuffled(self):
        blob = dumps_packet(sample_packet(), passphrase="pw12345")
        text = split_text(blob, chunk_size=120)
        self.assertIn("AGENTPACKET-SPLIT/1", text)
        restored = join_text(text)
        self.assertEqual(restored, blob)
        # Parts may arrive out of order (chat apps reorder messages!)
        blocks = text.split("AGENTPACKET-SPLIT/1")
        shuffled = "AGENTPACKET-SPLIT/1".join([blocks[0]] + list(reversed(blocks[1:])))
        self.assertEqual(join_text(shuffled), blob)

    def test_missing_part_is_reported(self):
        blob = dumps_packet(sample_packet())
        text = split_text(blob, chunk_size=100)
        blocks = text.split("\nAGENTPACKET-SPLIT/1")
        partial = "\nAGENTPACKET-SPLIT/1".join(blocks[:2])  # drop the rest
        with self.assertRaises(ValueError) as ctx:
            join_text(partial)
        self.assertIn("missing parts", str(ctx.exception))


class MergeTests(unittest.TestCase):
    def test_merge_dedupes_shared_history(self):
        base = sample_packet()
        branch_b = sample_packet()
        branch_b["id"] = base["id"]
        branch_b["checkpoints"] = [dict(cp) for cp in base["checkpoints"]]
        add_checkpoint(branch_b, author="antigravity", summary="tests written",
                       done=["tests pass"], next_steps=["deploy"])
        merged, conflicts = merge(base, branch_b)
        self.assertEqual(len(merged["checkpoints"]), 2)
        self.assertEqual(conflicts, [])
        ok, errors = verify(merged)
        self.assertTrue(ok, errors)

    def test_merge_reports_conflicts_and_keeps_both(self):
        a = sample_packet()
        b = new_packet("Fix API", "Ship v2 of the billing API", author="antigravity")
        b["id"] = a["id"]
        # Same timestamp + author, different content -> conflict.
        cp_a = dict(a["checkpoints"][0]); cp_b = dict(cp_a)
        cp_b["summary"] = "totally different summary"
        from agentpacket.packet import _checkpoint_hash, GENESIS
        cp_b["hash"] = _checkpoint_hash(GENESIS, {k: v for k, v in cp_b.items() if k != "hash"})
        a["checkpoints"] = [cp_a]
        b["checkpoints"] = [cp_b]
        merged, conflicts = merge(a, b)
        self.assertEqual(len(merged["checkpoints"]), 2)
        self.assertEqual(len(conflicts), 1)

    def test_merge_rejects_different_ids(self):
        with self.assertRaises(ValueError):
            merge(sample_packet(), new_packet("Other", "goal"))


class RedactAndResumeTests(unittest.TestCase):
    def test_redact_removes_secrets_and_reseals(self):
        p = sample_packet()
        add_checkpoint(p, author="hermes", summary="used key sk-abcdefghij1234567890 and password=hunter2 for deploy")
        redacted, report = redact_packet(p)
        self.assertGreaterEqual(report["total"], 2)
        blob = str(redacted)
        self.assertNotIn("sk-abcdefghij1234567890", blob)
        self.assertNotIn("hunter2", blob)
        ok, errors = verify(redacted)
        self.assertTrue(ok, errors)

    def test_resume_prompt(self):
        prompt = resume_prompt(sample_packet(), target_agent="antigravity")
        self.assertIn("Ship v2 of the billing API", prompt)
        self.assertIn("routes added", prompt)
        self.assertIn("write tests", prompt)
        self.assertIn("do NOT redo", prompt)
        self.assertIn("antigravity", prompt)


if __name__ == "__main__":
    unittest.main()
