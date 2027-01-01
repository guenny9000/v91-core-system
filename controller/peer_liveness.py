#!/usr/bin/env python3
"""
V91-SYSTEM-HEADER (AGATHON-SEALED v2.4)
---------------------------------------------------------------------
STATUS: ACTIVE | VERIFICATION: REQUIRED (CLAIM != EVIDENCE)
AXIOM: Schöpfung dient dem Erhalt, der Regeneration und der Zukunft.
---------------------------------------------------------------------
Read-only peer liveness digest for V91 (Issue #37, resilient
synchronization evidence).

Answers ONE question fail-closed: how many peers does THIS node hold
FRESH VERIFIED evidence about right now (ALIVE_VERIFIED at read time),
and is a configured minimum met? It REUSES the cooperation register's
export (controller/cooperation_register.py, export_report with
include_event_log=False) and changes nothing (NO_DUPLICATE_SYSTEMS,
read-only).

Rules:
- LIVENESS != REMOTE_HEALTH: ALIVE_VERIFIED means "fresh verified
  evidence from this peer exists in the local register", never that
  the peer is actually healthy (EVIDENCE != CLAIM,
  DETECTION != AUTHORIZATION).
- UNKNOWN != PASS: UNKNOWN or STALE peers never count as alive; a
  malformed report yields NICHT_GEPRUEFT, never a guessed count.
- QUORUM_MET only if alive_verified >= min_verified_peers AND at least
  one peer is present; an empty register is QUORUM_NOT_MET, not MET.
- Open conflicts are reported as counts, never auto-resolved
  (ISOLATE_NOT_DESTROY).
- No network, no daemon, no writes; the caller drives time through the
  register's now_provider.

Honest limits: the register is an in-memory MVP; DIGEST != BROADCAST;
a digest handed to another system grants no rights
(EXPORT != AUTHORIZATION); LIVENESS DIGEST != PRODUCTION OPERATION.
"""
from __future__ import annotations

import argparse
import json
import pathlib
import sys
from typing import Any, Mapping

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))

try:  # Paket-Import (Tests/CI starten ab Wurzel)
    from controller.cooperation_register import (
        HEALTHY_STATE,
        SCHEMA_VERSION,
        STALE_STATE,
        UNKNOWN_STATE,
    )
except ImportError:  # Skript-Modus: python controller/peer_liveness.py
    from cooperation_register import (  # type: ignore
        HEALTHY_STATE,
        SCHEMA_VERSION,
        STALE_STATE,
        UNKNOWN_STATE,
    )

FORMAT_VERSION = "v91.peer_liveness.v1"
REPORT_KIND = "LOCAL_REGISTER_EXPORT"
KNOWN_HEALTH = frozenset({HEALTHY_STATE, STALE_STATE, UNKNOWN_STATE})
QUORUM_MET = "QUORUM_MET"
QUORUM_NOT_MET = "QUORUM_NOT_MET"
NICHT_GEPRUEFT = "NICHT_GEPRUEFT"
MAX_PEERS = 100000


class PeerLivenessError(ValueError):
    """Caller errors (bad parameters), never data rejects."""


def _require_min_peers(value: Any) -> int:
    if isinstance(value, bool) or not isinstance(value, int) or value < 1:
        raise PeerLivenessError("min_verified_peers must be a positive int")
    if value > MAX_PEERS:
        raise PeerLivenessError(f"min_verified_peers must be <= {MAX_PEERS}")
    return value


def _validate_report(report: Any) -> dict[str, Any]:
    """Validate a register export shape fail-closed; returns the peers mapping."""
    if not isinstance(report, Mapping):
        raise PeerLivenessError("report must be a mapping")
    if report.get("report_kind") != REPORT_KIND:
        raise PeerLivenessError(f"report_kind must be {REPORT_KIND}")
    if report.get("schema_version") != SCHEMA_VERSION:
        raise PeerLivenessError("unsupported register schema_version")
    peers = report.get("peers")
    if not isinstance(peers, Mapping):
        raise PeerLivenessError("report.peers must be a mapping")
    if len(peers) > MAX_PEERS:
        raise PeerLivenessError(f"report has more than {MAX_PEERS} peers")
    for peer_id, entry in peers.items():
        if not isinstance(peer_id, str) or not peer_id.strip():
            raise PeerLivenessError("peer ids must be non-empty strings")
        if not isinstance(entry, Mapping):
            raise PeerLivenessError(f"peer entry for {peer_id!r} must be a mapping")
        if entry.get("health") not in KNOWN_HEALTH:
            raise PeerLivenessError(
                f"peer {peer_id!r} has unknown health {entry.get('health')!r}"
            )
    return dict(peers)


def digest_report(report: Any, *, min_verified_peers: int) -> dict[str, Any]:
    """Read-only liveness digest over one LOCAL_REGISTER_EXPORT dict.

    Data problems -> verdict NICHT_GEPRUEFT with grund, never a guessed
    count. Caller errors (bad min_verified_peers, non-register object)
    raise PeerLivenessError.
    """
    minimum = _require_min_peers(min_verified_peers)
    result: dict[str, Any] = {
        "format": FORMAT_VERSION,
        "min_verified_peers": minimum,
    }
    try:
        peers = _validate_report(report)
    except PeerLivenessError as exc:
        result.update({"verdict": NICHT_GEPRUEFT, "grund": str(exc)})
        return result
    counts = {HEALTHY_STATE: 0, STALE_STATE: 0, UNKNOWN_STATE: 0}
    conflicts = 0
    for peer_id in sorted(peers):
        entry = peers[peer_id]
        counts[entry["health"]] += 1
        raw_conflicts = entry.get("open_conflicts")
        if isinstance(raw_conflicts, bool) or not isinstance(raw_conflicts, int) or raw_conflicts < 0:
            result.update({"verdict": NICHT_GEPRUEFT,
                           "grund": f"peer {peer_id!r}: open_conflicts invalid"})
            return result
        conflicts += raw_conflicts
    alive = counts[HEALTHY_STATE]
    verdict = QUORUM_MET if (alive >= minimum and len(peers) > 0) else QUORUM_NOT_MET
    result.update({
        "verdict": verdict,
        "peer_count": len(peers),
        "counts": counts,
        "open_conflicts": conflicts,
        "alive_verified": alive,
    })
    if verdict == QUORUM_NOT_MET:
        if len(peers) == 0:
            result["grund"] = "register empty: no verified peer evidence at all (UNKNOWN != PASS)"
        else:
            result["grund"] = f"alive_verified={alive} < min_verified_peers={minimum}"
    return result


def digest_register(register: Any, *, min_verified_peers: int) -> dict[str, Any]:
    """Digest straight from a CooperationRegister (REUSE export_report)."""
    minimum = _require_min_peers(min_verified_peers)
    if not callable(getattr(register, "export_report", None)):
        raise PeerLivenessError("register must provide export_report()")
    report = register.export_report(include_event_log=False)
    return digest_report(report, min_verified_peers=minimum)


def _self_check() -> int:
    """Synthetic self-check; no real peer data is fabricated."""
    good = {
        "schema_version": SCHEMA_VERSION,
        "report_kind": REPORT_KIND,
        "peers": {
            "a": {"health": HEALTHY_STATE, "open_conflicts": 0},
            "b": {"health": HEALTHY_STATE, "open_conflicts": 1},
            "c": {"health": STALE_STATE, "open_conflicts": 0},
        },
    }
    met = digest_report(good, min_verified_peers=2)
    not_met = digest_report(good, min_verified_peers=3)
    empty = digest_report(
        {"schema_version": SCHEMA_VERSION, "report_kind": REPORT_KIND, "peers": {}},
        min_verified_peers=1,
    )
    bad = digest_report({"report_kind": "WRONG"}, min_verified_peers=1)
    checks = [
        met["verdict"] == QUORUM_MET and met["alive_verified"] == 2 and met["open_conflicts"] == 1,
        not_met["verdict"] == QUORUM_NOT_MET,
        empty["verdict"] == QUORUM_NOT_MET,
        bad["verdict"] == NICHT_GEPRUEFT,
    ]
    payload = {
        "mechanism": "getestet",
        "synthetic_test_data": True,
        "reale_peer_daten": NICHT_GEPRUEFT,
        "checks": checks,
    }
    print(json.dumps(payload, ensure_ascii=True, sort_keys=True))
    return 0 if all(checks) else 1


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(
        description="Peer liveness digest (read-only, fail-closed)")
    parser.add_argument("--self-check", action="store_true",
                        help="Kurz-Selbstpruefung (synthetische Daten)")
    args = parser.parse_args(argv)
    if args.self_check:
        return _self_check()
    parser.print_usage()
    return 2


if __name__ == "__main__":
    sys.exit(main())
