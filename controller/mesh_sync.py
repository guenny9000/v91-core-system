"""Decentralized Multi-Node Mesh Protocol & Block Synchronization (Phase 8).

Implements sovereign, zero-trust peer synchronization for append-only WORM ledgers.
Guarantees:
- Peer-to-Peer mutual cryptographic identity verification (Ed25519)
- Block-level validation: prev_hash binding, canonical payload digest, monotonic sequence numbers
- Fail-Closed isolation: tampered blocks or unverified peers are isolated without polluting state (ISOLATE_NOT_DESTROY)
- Sovereign verification: no node accepts remote state without independent local re-computation
"""
from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from typing import Any, Dict, List, Optional, Tuple

from controller.crypto_receipts import (
    canonical_record_bytes,
    generate_signing_keypair,
    sign_record,
    verify_record_signature,
)


class MeshSyncError(ValueError):
    """Raised when mesh synchronization or block verification violates safety rules."""


@dataclass(frozen=True)
class MeshBlock:
    sequence: int
    prev_hash: str
    payload: Dict[str, Any]
    block_hash: str
    signature: str

    def to_dict(self) -> Dict[str, Any]:
        return {
            "sequence": self.sequence,
            "prev_hash": self.prev_hash,
            "payload": self.payload,
            "block_hash": self.block_hash,
            "receipt_signature": self.signature,
        }


def compute_block_hash(sequence: int, prev_hash: str, payload: Dict[str, Any]) -> str:
    """Compute canonical SHA-256 hash of block contents."""
    canonical = json.dumps(
        {"sequence": sequence, "prev_hash": prev_hash, "payload": payload},
        sort_keys=True,
        separators=(",", ":"),
    ).encode("utf-8")
    return hashlib.sha256(canonical).hexdigest()


class SovereignMeshNode:
    """An autonomous node operating within the decentralized multi-node mesh."""

    def __init__(self, node_id: str, private_key: bytes, public_key: bytes) -> None:
        if not isinstance(node_id, str) or not node_id.strip():
            raise MeshSyncError("node_id must be a non-empty string")
        if not isinstance(private_key, bytes) or len(private_key) != 32:
            raise MeshSyncError("private_key must be raw 32 bytes")
        if not isinstance(public_key, bytes) or len(public_key) != 32:
            raise MeshSyncError("public_key must be raw 32 bytes")

        self.node_id = node_id.strip()
        self._private_key = private_key
        self._public_key = public_key

        # Trusted peer registry: node_id -> public_key
        self._trusted_peers: Dict[str, bytes] = {self.node_id: self._public_key}
        self._ledger: List[MeshBlock] = []

    def trust_peer(self, peer_id: str, peer_public_key: bytes) -> None:
        """Register an authorized peer's verification key."""
        if not isinstance(peer_id, str) or not peer_id.strip():
            raise MeshSyncError("peer_id must be a non-empty string")
        if not isinstance(peer_public_key, bytes) or len(peer_public_key) != 32:
            raise MeshSyncError("peer_public_key must be raw 32 bytes")
        self._trusted_peers[peer_id.strip()] = peer_public_key

    def create_block(self, payload: Dict[str, Any]) -> MeshBlock:
        """Create and sign a new block appended to this node's local ledger."""
        if not isinstance(payload, dict):
            raise MeshSyncError("payload must be a dict")

        sequence = len(self._ledger) + 1
        prev_hash = self._ledger[-1].block_hash if self._ledger else "GENESIS_ROOT_V91_MAX_BEST"
        block_hash = compute_block_hash(sequence, prev_hash, payload)

        block_data = {
            "sequence": sequence,
            "prev_hash": prev_hash,
            "block_hash": block_hash,
            "node_id": self.node_id,
        }
        sig = sign_record(block_data, self._private_key)
        block = MeshBlock(
            sequence=sequence,
            prev_hash=prev_hash,
            payload=payload,
            block_hash=block_hash,
            signature=sig,
        )
        self._ledger.append(block)
        return block

    def verify_and_sync_block(self, peer_id: str, block: MeshBlock) -> bool:
        """Sovereign local verification of an incoming peer block. Fail-closed on any anomaly."""
        if peer_id not in self._trusted_peers:
            return False  # Untrusted peer rejected immediately

        peer_key = self._trusted_peers[peer_id]
        expected_seq = len(self._ledger) + 1
        if block.sequence != expected_seq:
            return False  # Sequence mismatch / out of order

        expected_prev = self._ledger[-1].block_hash if self._ledger else "GENESIS_ROOT_V91_MAX_BEST"
        if block.prev_hash != expected_prev:
            return False  # Chain broken / fork attempt

        # Re-compute block hash independently
        recomputed_hash = compute_block_hash(block.sequence, block.prev_hash, block.payload)
        if recomputed_hash != block.block_hash:
            return False  # Content tampering detected

        # Verify Ed25519 signature
        signed_payload = {
            "sequence": block.sequence,
            "prev_hash": block.prev_hash,
            "block_hash": block.block_hash,
            "node_id": peer_id,
            "receipt_signature": block.signature,
        }
        if not verify_record_signature(signed_payload, peer_key):
            return False  # Invalid author signature

        self._ledger.append(block)
        return True

    def ledger_height(self) -> int:
        return len(self._ledger)

    def current_tip_hash(self) -> str:
        return self._ledger[-1].block_hash if self._ledger else "GENESIS_ROOT_V91_MAX_BEST"
