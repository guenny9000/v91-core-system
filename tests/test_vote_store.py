"""Tests: persistenter Vote-Store (Issue #167-Rest Persistenz).

Selbst enthalten: nur tempfile/ eigene Erzeugung (Dauerregel #525),
kein Netz, keine Runner-Dateien. STRUCTUR-Verifikation im Store,
Signaturpruefung bleibt agent_consensus/evaluate_consensus.
"""
import hashlib
import json
import threading

import pytest

from controller.agent_consensus import Decision, evaluate_consensus, sign_vote, Vote
from controller.vote_store import FORMAT, VoteStore, VoteStoreError

KEYS = {"node-a": b"a" * 32, "node-b": b"b" * 32, "node-c": b"c" * 32}
DIGEST = hashlib.sha256(b"vote store test proposal").hexdigest()


def make_vote(agent, sequence=1, approve=True, epoch=7, digest=DIGEST):
    return sign_vote(agent_id=agent, proposal_digest=digest, epoch=epoch,
                     sequence=sequence, issued_at=1000, approve=approve,
                     agent_key=KEYS[agent])


def test_roundtrip_and_replay_floors(tmp_path):
    store = VoteStore(tmp_path / "votes.jsonl")
    store.append_vote(make_vote("node-a", sequence=3))
    store.append_vote(make_vote("node-b", sequence=5))
    state = store.read_state()
    assert state.record_count == 2
    assert state.min_sequence_by_agent == {"node-a": 3, "node-b": 5}
    assert state.votes[0].agent_id == "node-a"
    assert state.votes[1].sequence == 5


def test_empty_or_missing_file_is_valid_empty_state(tmp_path):
    state = VoteStore(tmp_path / "missing.jsonl").read_state()
    assert state.votes == () and state.record_count == 0
    assert state.min_sequence_by_agent == {}


def test_duplicate_vote_refused(tmp_path):
    store = VoteStore(tmp_path / "votes.jsonl")
    store.append_vote(make_vote("node-a", sequence=1))
    with pytest.raises(VoteStoreError, match="DOPPEL != ANHANG"):
        store.append_vote(make_vote("node-a", sequence=1))


def test_same_agent_new_sequence_allowed(tmp_path):
    store = VoteStore(tmp_path / "votes.jsonl")
    store.append_vote(make_vote("node-a", sequence=1))
    store.append_vote(make_vote("node-a", sequence=2, approve=False))
    state = store.read_state()
    assert state.min_sequence_by_agent == {"node-a": 2}


def test_tampered_field_detected(tmp_path):
    store = VoteStore(tmp_path / "votes.jsonl")
    store.append_vote(make_vote("node-a", sequence=1))
    path = tmp_path / "votes.jsonl"
    lines = path.read_text(encoding="utf-8").splitlines()
    record = json.loads(lines[0])
    record["vote"]["approve"] = False
    lines[0] = json.dumps(record, sort_keys=True, separators=(",", ":"))
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    with pytest.raises(VoteStoreError, match="hash mismatch"):
        VoteStore(path).read_state()
    with pytest.raises(VoteStoreError):
        VoteStore(path).append_vote(make_vote("node-b", sequence=1))


def test_tail_truncation_undetectable_without_external_anchor(tmp_path):
    """Ehrliche Grenze: HASH_CHAIN != WORM. Das Entfernen der LETZTEN
    Zeilen bleibt ohne externen Anker (Kopf-Hash ausserhalb) unentdeckt;
    der Store behauptet KEINE Worm-Eigenschaft. Detektion deckt
    Verfaelschung, Luecken und Umordnung ab, nicht Schwund am Ende."""
    store = VoteStore(tmp_path / "votes.jsonl")
    store.append_vote(make_vote("node-a", sequence=1))
    store.append_vote(make_vote("node-b", sequence=1))
    path = tmp_path / "votes.jsonl"
    lines = path.read_text(encoding="utf-8").splitlines()
    path.write_text(lines[0] + "\n", encoding="utf-8")
    state = VoteStore(path).read_state()
    assert state.record_count == 1


def test_seq_gap_detected(tmp_path):
    store = VoteStore(tmp_path / "votes.jsonl")
    store.append_vote(make_vote("node-a", sequence=1))
    path = tmp_path / "votes.jsonl"
    lines = path.read_text(encoding="utf-8").splitlines()
    record = json.loads(lines[0])
    record["seq"] = 5
    lines[0] = json.dumps(record, sort_keys=True, separators=(",", ":"))
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    with pytest.raises(VoteStoreError):
        VoteStore(path).read_state()


def test_garbage_line_detected(tmp_path):
    path = tmp_path / "votes.jsonl"
    path.write_text("not json at all\n", encoding="utf-8")
    with pytest.raises(VoteStoreError):
        VoteStore(path).read_state()


def test_wrong_format_marker_detected(tmp_path):
    path = tmp_path / "votes.jsonl"
    path.write_text(json.dumps({"format": "other.v9", "seq": 0}) + "\n",
                    encoding="utf-8")
    with pytest.raises(VoteStoreError):
        VoteStore(path).read_state()


def test_structurally_invalid_vote_refused_before_append(tmp_path):
    store = VoteStore(tmp_path / "votes.jsonl")
    bad = Vote("node-a", "nothex", 1, 1, 1000, True, "ab" * 32)
    with pytest.raises(VoteStoreError):
        store.append_vote(bad)
    with pytest.raises(VoteStoreError):
        bad_bool = Vote("node-a", DIGEST, 1, 1, 1000, 1, "ab" * 32)
        store.append_vote(bad_bool)
    assert VoteStore(tmp_path / "votes.jsonl").read_state().record_count == 0


def test_integration_replay_floor_blocks_stale_vote(tmp_path):
    """Floor aus dem SPEICHER speert die neue Auswertung (PERSISTENZ != RAM)."""
    store = VoteStore(tmp_path / "votes.jsonl")
    store.append_vote(make_vote("node-a", sequence=4))
    floors = store.read_state().min_sequence_by_agent
    fresh = evaluate_consensus(
        [make_vote("node-a", sequence=4)],
        member_keys=KEYS, proposal_digest=DIGEST, epoch=7, now=1000,
        min_sequence_by_agent=floors)
    assert fresh.decision is Decision.NO_QUORUM
    assert any("stale" in item for item in fresh.invalid_votes)


def test_thread_safety_distinct_appends_all_well_formed(tmp_path):
    store = VoteStore(tmp_path / "votes.jsonl")
    errors: list[str] = []

    def worker(idx):
        try:
            store.append_vote(make_vote("node-a", sequence=idx + 1))
        except Exception as exc:  # noqa: BLE001 - Fehlersammler im Test
            errors.append(str(exc))

    threads = [threading.Thread(target=worker, args=(i,)) for i in range(8)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    assert errors == []
    state = store.read_state()
    assert state.record_count == 8
    assert state.min_sequence_by_agent == {"node-a": 8}


def test_cross_process_append_chain_stays_valid(tmp_path):
    import subprocess
    import sys
    path = tmp_path / "votes.jsonl"
    snippet = (
        "import sys; sys.path.insert(0, %r);"
        "from controller.vote_store import VoteStore;"
        "from tests._vote_store_helper import make_vote;"
        "store = VoteStore(%r);"
        "store.append_vote(make_vote('node-a', sequence=1));"
        "store.append_vote(make_vote('node-b', sequence=1))"
    ) % (str(_repo_root()), str(path))
    result = subprocess.run([sys.executable, "-c", snippet],
                            cwd=str(_repo_root()), capture_output=True,
                            text=True, timeout=120)
    assert result.returncode == 0, result.stderr
    state = VoteStore(path).read_state()
    assert state.record_count == 2
    assert state.min_sequence_by_agent == {"node-a": 1, "node-b": 1}


def _repo_root():
    from pathlib import Path
    return Path(__file__).resolve().parents[1]


def test_store_does_not_verify_signatures_but_preserves_them(tmp_path):
    """Store prueft KEINE Signaturen (Schluessel bleiben beim Aufrufer)."""
    store = VoteStore(tmp_path / "votes.jsonl")
    forged = Vote("node-a", DIGEST, 7, 1, 1000, True, "cd" * 32)
    store.append_vote(forged)  # Struktur gueltig, Signatur ungueltig
    state = store.read_state()
    assert state.votes[0].signature == "cd" * 32
