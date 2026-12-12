"""Helfer fuer den prozessuebergreifenden Vote-Store-Test (Issue #167).

Kapselt Stimmen-Erzeugung mit Festwerten, damit ein Subprozess dieselben
Stimmen deterministisch bauen kann (SYNTHETIC_TEST_DATA, kein Netz).
"""
import hashlib

from controller.agent_consensus import sign_vote

KEYS = {"node-a": b"a" * 32, "node-b": b"b" * 32, "node-c": b"c" * 32}
DIGEST = hashlib.sha256(b"vote store test proposal").hexdigest()


def make_vote(agent, sequence=1, approve=True, epoch=7, digest=DIGEST):
    return sign_vote(agent_id=agent, proposal_digest=digest, epoch=epoch,
                     sequence=sequence, issued_at=1000, approve=approve,
                     agent_key=KEYS[agent])
