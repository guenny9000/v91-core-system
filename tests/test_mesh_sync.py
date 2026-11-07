"""Tests for Decentralized Multi-Node Mesh Protocol & Block Synchronization (Phase 8)."""
import pytest

from controller.crypto_receipts import generate_signing_keypair
from controller.mesh_sync import MeshBlock, MeshSyncError, SovereignMeshNode, compute_block_hash


@pytest.fixture
def node_a():
    priv, pub = generate_signing_keypair()
    return SovereignMeshNode("node-a", priv, pub), pub


@pytest.fixture
def node_b():
    priv, pub = generate_signing_keypair()
    return SovereignMeshNode("node-b", priv, pub), pub


def test_genesis_block_creation_and_sync(node_a, node_b):
    node1, pub1 = node_a
    node2, pub2 = node_b

    node1.trust_peer("node-b", pub2)
    node2.trust_peer("node-a", pub1)

    block1 = node1.create_block({"action": "OBSERVE", "entropy": 0.12})
    assert block1.sequence == 1
    assert block1.prev_hash == "GENESIS_ROOT_V91_MAX_BEST"

    # Node B syncs block from Node A
    assert node2.verify_and_sync_block("node-a", block1) is True
    assert node2.ledger_height() == 1
    assert node2.current_tip_hash() == block1.block_hash


def test_untrusted_peer_is_rejected_fail_closed(node_a):
    node1, _ = node_a
    block = MeshBlock(
        sequence=1,
        prev_hash="GENESIS_ROOT_V91_MAX_BEST",
        payload={"action": "ATTACK"},
        block_hash="bad_hash",
        signature="bad_sig",
    )
    # Untrusted peer rejected without modifying ledger
    assert node1.verify_and_sync_block("untrusted-node", block) is False
    assert node1.ledger_height() == 0


def test_tampered_payload_is_isolated(node_a, node_b):
    node1, pub1 = node_a
    node2, pub2 = node_b
    node2.trust_peer("node-a", pub1)

    valid_block = node1.create_block({"action": "RECORD", "value": 42})
    # Tamper with payload
    tampered_block = MeshBlock(
        sequence=valid_block.sequence,
        prev_hash=valid_block.prev_hash,
        payload={"action": "RECORD", "value": 999},  # Modified
        block_hash=valid_block.block_hash,
        signature=valid_block.signature,
    )
    assert node2.verify_and_sync_block("node-a", tampered_block) is False
    assert node2.ledger_height() == 0


def test_out_of_order_block_rejected(node_a, node_b):
    node1, pub1 = node_a
    node2, pub2 = node_b
    node2.trust_peer("node-a", pub1)

    # Node 1 creates two blocks
    node1.create_block({"action": "STEP_1"})
    block2 = node1.create_block({"action": "STEP_2"})

    # Node 2 attempts to sync block 2 before block 1
    assert node2.verify_and_sync_block("node-a", block2) is False
    assert node2.ledger_height() == 0
