"""Passphrase encryption for AgentPacket payloads (standard library only).

WARNING: this is a small, unaudited construction built for convenience
offline transfer (PBKDF2-HMAC-SHA256 key derivation + an HMAC-based
keystream XOR + an HMAC integrity tag). It keeps casual observers out; it is
NOT a substitute for audited cryptography when facing a determined attacker.
See SECURITY.md.
"""

from __future__ import annotations

import base64
import hashlib
import hmac
import os

_PBKDF2_ROUNDS = 200_000
_SALT_BYTES = 16


def _derive_key(passphrase: str, salt: bytes) -> bytes:
    return hashlib.pbkdf2_hmac(
        "sha256", passphrase.encode("utf-8"), salt, _PBKDF2_ROUNDS, dklen=32
    )


def _keystream(key: bytes, salt: bytes, length: int) -> bytes:
    out = bytearray()
    counter = 0
    while len(out) < length:
        block = hmac.new(key, salt + counter.to_bytes(8, "big"), hashlib.sha256).digest()
        out.extend(block)
        counter += 1
    return bytes(out[:length])


def _xor(data: bytes, stream: bytes) -> bytes:
    return bytes(b ^ s for b, s in zip(data, stream))


def encrypt(data: bytes, passphrase: str) -> dict:
    """Encrypt `data`; returns the JSON-serialisable envelope fields."""
    salt = os.urandom(_SALT_BYTES)
    key = _derive_key(passphrase, salt)
    cipher = _xor(data, _keystream(key, salt, len(data)))
    tag = hmac.new(key, b"agentpacket-tag:" + cipher, hashlib.sha256).hexdigest()
    return {
        "salt": base64.b64encode(salt).decode("ascii"),
        "tag": tag,
        "data": base64.b64encode(cipher).decode("ascii"),
    }


def decrypt(envelope: dict, passphrase: str) -> bytes:
    """Decrypt an envelope produced by :func:`encrypt`. Raises ValueError on failure."""
    salt = base64.b64decode(envelope["salt"])
    key = _derive_key(passphrase, salt)
    cipher = base64.b64decode(envelope["data"])
    expected = hmac.new(key, b"agentpacket-tag:" + cipher, hashlib.sha256).hexdigest()
    if not hmac.compare_digest(expected, envelope["tag"]):
        raise ValueError("decryption failed: wrong passphrase or corrupted packet")
    return _xor(cipher, _keystream(key, salt, len(cipher)))
