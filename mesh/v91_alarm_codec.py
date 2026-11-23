# -*- coding: utf-8 -*-
"""v91 LoRa emergency alarm codec

This module provides utilities to encode and decode a 16‑byte emergency alarm
packet that is transmitted over a LoRa channel. The packet structure is:

```
Byte 0   : Version (currently 0x01)
Byte 1‑4 : Unix timestamp (uint32, big‑endian)
Byte 5‑12: Truncated HMAC‑SHA256 of (version || timestamp) using a
          shared secret (8 bytes)
Byte 13‑15: Reserved (set to 0)
```

The shared secret must be supplied via the environment variable
``V91_LORA_SHARED_SECRET``. The secret is hashed with SHA‑256 and the first
8 bytes of the digest are used as the HMAC key.

The public API consists of two functions:
* ``pack_emergency_alarm()`` – returns a ``bytes`` object of length 16.
* ``unpack_emergency_alarm(packet)`` – validates length, version and HMAC and
  returns a ``dict`` with ``version`` and ``timestamp`` if the packet is valid;
  otherwise raises ``ValueError``.
"""

import os
import struct
import time
import hmac
import hashlib
from typing import Dict

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------
VERSION = 0x01
PACKET_SIZE = 16
RESERVED_BYTES = b"\x00\x00\x00"

def _derive_key() -> bytes:
    """Derive a 8‑byte HMAC key from the environment secret.

    The secret is fetched from ``V91_LORA_SHARED_SECRET``. If the variable is
    missing, a ``RuntimeError`` is raised – the orchestrator will catch this and
    abort the LoRa alarm path.
    """
    secret = os.getenv("V91_LORA_SHARED_SECRET")
    if not secret:
        raise RuntimeError("Environment variable V91_LORA_SHARED_SECRET is not set")
    # Hash the secret to obtain a fixed‑length key and truncate to 8 bytes.
    return hashlib.sha256(secret.encode("utf-8")).digest()[:8]

# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def pack_emergency_alarm(timestamp: int | None = None) -> bytes:
    """Create a 16‑byte LoRa emergency alarm packet.

    Parameters
    ----------
    timestamp: int | None
        Unix timestamp to embed. If ``None`` the current time is used.

    Returns
    -------
    bytes
        Exactly 16 bytes ready for transmission.
    """
    if timestamp is None:
        timestamp = int(time.time())
    # Build the payload that will be MAC'ed: version (1 byte) + timestamp (4 bytes)
    payload = struct.pack(">B I", VERSION, timestamp)
    key = _derive_key()
    mac = hmac.new(key, payload, hashlib.sha256).digest()[:8]
    packet = payload + mac + RESERVED_BYTES
    if len(packet) != PACKET_SIZE:
        # Defensive – should never happen
        raise RuntimeError(f"Encoded packet length {len(packet)} != {PACKET_SIZE}")
    return packet

def unpack_emergency_alarm(packet: bytes) -> Dict[str, int]:
    """Validate and decode a LoRa emergency alarm packet.

    Parameters
    ----------
    packet: bytes
        The raw 16‑byte packet.

    Returns
    -------
    dict
        ``{"version": int, "timestamp": int}`` if validation succeeds.

    Raises
    ------
    ValueError
        If the packet is malformed or the HMAC does not match.
    """
    if len(packet) != PACKET_SIZE:
        raise ValueError(f"Packet must be exactly {PACKET_SIZE} bytes")
    version, timestamp = struct.unpack(">B I", packet[:5])
    if version != VERSION:
        raise ValueError(f"Unsupported version {version}")
    mac_received = packet[5:13]
    key = _derive_key()
    payload = struct.pack(">B I", version, timestamp)
    mac_expected = hmac.new(key, payload, hashlib.sha256).digest()[:8]
    if not hmac.compare_digest(mac_received, mac_expected):
        raise ValueError("HMAC validation failed")
    # Reserved bytes are ignored but we can optionally verify they are zero.
    return {"version": version, "timestamp": timestamp}

# ---------------------------------------------------------------------------
# Simple self‑test (executed only when run as a script)
# ---------------------------------------------------------------------------
if __name__ == "__main__":
    try:
        pkt = pack_emergency_alarm()
        print(f"Packet ({len(pkt)} bytes): {pkt.hex()}")
        info = unpack_emergency_alarm(pkt)
        print(f"Decoded: version={info['version']}, timestamp={info['timestamp']}")
    except Exception as exc:  # pragma: no cover – defensive for dev runs
        print(f"Error: {exc}")
