"""Demo: Hermes works offline -> packet travels by 'chat chunks' -> Antigravity resumes.

Run from the repo root:  python3 examples/demo.py
"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from agentpacket.packet import (  # noqa: E402
    add_checkpoint,
    dumps_packet,
    join_text,
    loads_packet,
    new_packet,
    resume_prompt,
    split_text,
    verify,
)

print("1) Hermes starts a task at home, then the internet dies…")
p = new_packet("Ship billing v2", "Ship v2 of the billing API", author="hermes",
               constraints=["never change billing totals in src/billing.py"])
add_checkpoint(p, author="hermes", summary="Explored repo, API drafted",
               done=["mapped existing endpoints", "added /v2 routes in src/api.py"],
               next_steps=["write tests for /v2 routes", "run the test suite"],
               files_touched=["src/api.py"])

print("2) Before leaving, Hermes packs + encrypts the packet and splits it for WhatsApp…")
blob = dumps_packet(p, passphrase="demo-passphrase")
chunks = split_text(blob, chunk_size=400)
print(f"   -> {chunks.count('AGENTPACKET-SPLIT/1')} chat chunks")

print("3) At the office, Antigravity reassembles (parts may arrive out of order)…")
blocks = chunks.split("AGENTPACKET-SPLIT/1")
shuffled = "AGENTPACKET-SPLIT/1".join([blocks[0]] + list(reversed(blocks[1:])))
restored = loads_packet(join_text(shuffled), passphrase="demo-passphrase")
ok, errors = verify(restored)
print(f"   -> integrity: {'OK' if ok else errors}")

print("4) Antigravity receives this resume prompt (works for OpenRouter models too):\n")
print(resume_prompt(restored, target_agent="antigravity"))
