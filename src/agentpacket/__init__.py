"""AgentPacket: sneakernet for AI agents.

Carry resumable work between Hermes, Antigravity, Claude Code, Cursor and any
OpenRouter model — by USB, WhatsApp, QR or SMS. No server. No cloud.
"""

from .packet import (
    FORMAT,
    add_checkpoint,
    info,
    join_text,
    loads_packet,
    merge,
    new_packet,
    rechain,
    redact_packet,
    resume_prompt,
    split_text,
    verify,
    dumps_packet,
)

__version__ = "0.1.0"
__all__ = [
    "FORMAT",
    "__version__",
    "add_checkpoint",
    "dumps_packet",
    "info",
    "join_text",
    "loads_packet",
    "merge",
    "new_packet",
    "rechain",
    "redact_packet",
    "resume_prompt",
    "split_text",
    "verify",
]
