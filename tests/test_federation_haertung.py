"""Federation hardening tests (PR #760): replay/queue concurrency, restart
safety and quarantine chain integrity under concurrent writers.

Honest scope (SYNTHETIC_TEST_DATA, tempfile-only):
- These tests use REAL processes and REAL files, but synthetic envelopes.
- They prove the concurrency/restore CONTRACT of the building blocks, not
  a running two-node federation (SCRIPTED != INSTALLED, #103 stays open).
- Receiver end-to-end checks that need the Ed25519 backend are gated with
  skipUnless and are BINDING in CI (pattern from PR #746).
"""
import subprocess
import sys
import textwrap
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from controller import federation_receiver as fr
from controller.federation_receiver import (
    FederationError,
    FederationReplayStore,
    QuarantineLedger,
)

REPO_ROOT = Path(__file__).resolve().parents[1]

_CLAIM_WORKER = textwrap.dedent(
    """
    import sys
    from pathlib import Path
    sys.path.insert(0, {root!r})
    from controller.federation_receiver import FederationReplayStore
    store = FederationReplayStore(sys.argv[1])
    ok, reason = store.claim(sys.argv[2], int(sys.argv[3]), int(sys.argv[4]))
    print("WIN" if ok else "LOSE:" + reason)
    """
)

_APPEND_WORKER = textwrap.dedent(
    """
    import sys
    from pathlib import Path
    sys.path.insert(0, {root!r})
    from controller.federation_receiver import QuarantineLedger
    ledger = QuarantineLedger(sys.argv[1])
    ledger.append(b"reject-" + sys.argv[2].encode("ascii"), "race probe", sys.argv[2])
    """
)


def _spawn(code: str, *args: str) -> list[tuple[int, str]]:
    script = code.format(root=str(REPO_ROOT))
    procs = [
        subprocess.Popen(
            [sys.executable, "-c", script, *[str(a) for a in args]],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
        )
        for _ in range(8)
    ]
    results = []
    for proc in procs:
        out, err = proc.communicate()
        results.append((proc.returncode, out.strip()))
        assert proc.returncode == 0, f"worker crashed (fail-closed violated): {err}"
    return results


def _seed_floor(db: Path, up_to: int) -> None:
    store = FederationReplayStore(db)
    for sequence in range(1, up_to + 1):
        accepted, reason = store.claim("node-a", 1, sequence)
        assert accepted, reason


def test_claim_race_update_path_exactly_one_winner(tmp_path):
    """8 processes claim the SAME next sequence: exactly one may win."""
    db = tmp_path / "replay.db"
    _seed_floor(db, 5)
    results = _spawn(_CLAIM_WORKER, db, "node-a", 1, 6)
    wins = [out for code, out in results if out == "WIN"]
    assert len(wins) == 1, f"replay floor must advance exactly once, got {results}"
    for code, out in results:
        assert code == 0 and (out == "WIN" or out.startswith("LOSE:"))
    store = FederationReplayStore(db)
    accepted, reason = store.claim("node-a", 1, 6)
    assert not accepted and "duplicate" in reason


def test_claim_race_first_insert_exactly_one_winner(tmp_path):
    """8 processes open a fresh floor concurrently: one winner, no crash."""
    db = tmp_path / "replay.db"
    FederationReplayStore(db)  # create schema
    results = _spawn(_CLAIM_WORKER, db, "node-b", 1, 1)
    wins = [out for code, out in results if out == "WIN"]
    assert len(wins) == 1, f"first claim must happen exactly once, got {results}"


def test_floor_survives_restart(tmp_path):
    """Durable replay floor: restart does not reset the floor (crash-safety
    of committed claims; SQLite transactions are atomic even on crash)."""
    db = tmp_path / "replay.db"
    _seed_floor(db, 5)
    store = FederationReplayStore(db)  # NEW instance = simulated restart
    accepted, reason = store.claim("node-a", 1, 5)
    assert not accepted and "duplicate" in reason
    accepted, reason = store.claim("node-a", 1, 7)
    assert not accepted and "gap" in reason
    accepted, reason = store.claim("node-a", 1, 6)
    assert accepted, reason


def test_epoch_rules_survive_restart(tmp_path):
    """Epoch floor is durable: stale epoch rejected, new epoch restarts at 1."""
    db = tmp_path / "replay.db"
    _seed_floor(db, 3)
    store = FederationReplayStore(db)
    accepted, reason = store.claim("node-a", 1, 4)
    assert accepted, reason
    store = FederationReplayStore(db)
    accepted, reason = store.claim("node-a", 1, 4)
    assert not accepted and "duplicate" in reason
    accepted, reason = store.claim("node-a", 2, 2)
    assert not accepted and "restart at sequence 1" in reason
    accepted, reason = store.claim("node-a", 2, 1)
    assert accepted, reason
    accepted, reason = store.claim("node-a", 1, 5)
    assert not accepted and "stale epoch" in reason


def test_quarantine_concurrent_appends_chain_stays_valid(tmp_path):
    """8 processes append quarantines concurrently: no fork, no torn line."""
    path = tmp_path / "quarantine.jsonl"
    QuarantineLedger(path)  # create file contract
    results = _spawn(_APPEND_WORKER, path, "peer-x")
    assert all(code == 0 for code, _ in results)
    lines = [line for line in path.read_text(encoding="utf-8").splitlines() if line]
    assert len(lines) == 8
    ledger = QuarantineLedger(path)  # full chain re-verification
    assert ledger is not None


def test_quarantine_two_instances_alternating_no_fork(tmp_path):
    """Two in-memory instances in one process must not fork the chain
    (tail is re-derived from the file under the lock on every append)."""
    path = tmp_path / "quarantine.jsonl"
    first = QuarantineLedger(path)
    second = QuarantineLedger(path)
    for round_index in range(6):
        writer = first if round_index % 2 == 0 else second
        writer.append(b"payload-%d" % round_index, "alternating", "peer-y")
    lines = [line for line in path.read_text(encoding="utf-8").splitlines() if line]
    assert len(lines) == 6
    QuarantineLedger(path)  # raises FederationError on any fork


def test_quarantine_torn_write_fail_closed(tmp_path):
    """A torn/corrupt tail entry makes the ledger refuse ALL appends."""
    path = tmp_path / "quarantine.jsonl"
    ledger = QuarantineLedger(path)
    ledger.append(b"good", "ok", "peer-z")
    with open(path, "a", encoding="utf-8") as handle:
        handle.write('{"kind": "FEDERATION_QUARANTINE", "prev_hash"')  # torn write
    with pytest.raises(FederationError):
        QuarantineLedger(path)
    with pytest.raises(FederationError):
        ledger.append(b"after-torn", "must be refused", "peer-z")


def test_receiver_refuses_operation_without_crypto_backend(tmp_path):
    """OPTIONAL_DEPENDENCY != SILENT_DEGRADE: without the Ed25519 backend
    the receiver refuses to construct (fail-closed), never accepts blind."""
    original = fr._HAS_CRYPTOGRAPHY
    fr._HAS_CRYPTOGRAPHY = False
    try:
        with pytest.raises(FederationError):
            fr.FederationReceiver(
                peer_keys={"node-a": object()},
                replay_store=FederationReplayStore(tmp_path / "replay.db"),
            )
    finally:
        fr._HAS_CRYPTOGRAPHY = original


@pytest.mark.skipif(
    not fr._HAS_CRYPTOGRAPHY,
    reason="Ed25519 backend unavailable in this environment; binding in CI",
)
def test_receiver_replay_protection_survives_restart(tmp_path):
    """End-to-end: an accepted envelope is REJECTED again after a restart
    of the replay store (durable replay protection, not in-memory)."""
    import json

    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

    from controller.federation_receiver import FederationReceiver

    now = 1_000_000
    private_key = Ed25519PrivateKey.generate()

    def envelope_bytes(sequence):
        envelope = {
            "schema_version": 1,
            "peer_id": "node-a",
            "epoch": 1,
            "sequence": sequence,
            "issued_at": now,
            "payload": {"kind": "measurement", "value": 1.5},
        }
        signed = dict(envelope)
        envelope["signature"] = private_key.sign(
            json.dumps(signed, sort_keys=True, separators=(",", ":")).encode("utf-8")
        ).hex()
        return json.dumps(envelope, sort_keys=True).encode("utf-8")

    def make_receiver():
        return FederationReceiver(
            peer_keys={"node-a": private_key.public_key()},
            replay_store=FederationReplayStore(tmp_path / "replay.db"),
            now_provider=lambda: now,
            max_messages_per_minute=1000,
        )

    receiver = make_receiver()
    assert receiver.receive(envelope_bytes(1)).status == "ACCEPTED"
    receiver = make_receiver()  # simulated restart (new store instance, same file)
    replay = receiver.receive(envelope_bytes(1))
    assert replay.status == "REJECTED" and "duplicate" in replay.reason
    assert receiver.receive(envelope_bytes(2)).status == "ACCEPTED"
