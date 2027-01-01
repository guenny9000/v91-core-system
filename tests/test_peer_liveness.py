"""Tests fuer controller/peer_liveness.py (unittest, stdlib-only)."""
import json
import os
import subprocess
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from controller.cooperation_register import (
    SCHEMA_VERSION,
    HEALTHY_STATE,
    STALE_STATE,
    UNKNOWN_STATE,
    CooperationRegister,
    Observation,
    Verification,
)
from controller.peer_liveness import (
    NICHT_GEPRUEFT,
    QUORUM_MET,
    QUORUM_NOT_MET,
    PeerLivenessError,
    digest_register,
    digest_report,
    main,
)

NOW = 1800000000.0  # fixed logical clock for all tests


def make_report(peers):
    return {
        "schema_version": SCHEMA_VERSION,
        "report_kind": "LOCAL_REGISTER_EXPORT",
        "peers": peers,
    }


def verified_obs(peer_id, seq, received_at=NOW):
    return Observation(
        peer_id=peer_id,
        key_id="k1",
        sequence=seq,
        received_at=received_at,
        software_version="1.0",
        capabilities=(),
        state=HEALTHY_STATE,
        verification=Verification(state=HEALTHY_STATE, reason="ok"),
    )


class DigestReportTest(unittest.TestCase):
    def test_quorum_met_counts_only_alive(self):
        rep = make_report({
            "a": {"health": HEALTHY_STATE, "open_conflicts": 0},
            "b": {"health": HEALTHY_STATE, "open_conflicts": 2},
            "c": {"health": STALE_STATE, "open_conflicts": 0},
            "d": {"health": UNKNOWN_STATE, "open_conflicts": 0},
        })
        out = digest_report(rep, min_verified_peers=2)
        self.assertEqual(out["verdict"], QUORUM_MET)
        self.assertEqual(out["alive_verified"], 2)
        self.assertEqual(out["peer_count"], 4)
        self.assertEqual(out["open_conflicts"], 2)
        self.assertEqual(out["counts"][STALE_STATE], 1)
        self.assertEqual(out["counts"][UNKNOWN_STATE], 1)

    def test_quorum_not_met_below_minimum(self):
        out = digest_report(
            make_report({"a": {"health": HEALTHY_STATE, "open_conflicts": 0}}),
            min_verified_peers=2)
        self.assertEqual(out["verdict"], QUORUM_NOT_MET)
        self.assertIn("grund", out)

    def test_empty_register_is_not_met(self):
        out = digest_report(make_report({}), min_verified_peers=1)
        self.assertEqual(out["verdict"], QUORUM_NOT_MET)
        self.assertEqual(out["alive_verified"], 0)

    def test_stale_and_unknown_never_count_as_alive(self):
        rep = make_report({
            "a": {"health": STALE_STATE, "open_conflicts": 0},
            "b": {"health": UNKNOWN_STATE, "open_conflicts": 0},
        })
        out = digest_report(rep, min_verified_peers=1)
        self.assertEqual(out["verdict"], QUORUM_NOT_MET)
        self.assertEqual(out["alive_verified"], 0)

    def test_malformed_report_is_nicht_geprueft_never_guessed(self):
        bad_reports = [
            "nope",
            {"report_kind": "WRONG"},
            {"schema_version": 999, "report_kind": "LOCAL_REGISTER_EXPORT", "peers": {}},
            make_report({"x": {"health": "MAYBE"}}),
            make_report({"x": "not-a-mapping"}),
        ]
        for bad in bad_reports:
            out = digest_report(bad, min_verified_peers=1)
            self.assertEqual(out["verdict"], NICHT_GEPRUEFT, msg=repr(bad))
            self.assertIn("grund", out)

    def test_invalid_open_conflicts_is_nicht_geprueft(self):
        rep = make_report({"a": {"health": HEALTHY_STATE, "open_conflicts": -1}})
        out = digest_report(rep, min_verified_peers=1)
        self.assertEqual(out["verdict"], NICHT_GEPRUEFT)

    def test_caller_errors_raise(self):
        with self.assertRaises(PeerLivenessError):
            digest_report(make_report({}), min_verified_peers=0)
        with self.assertRaises(PeerLivenessError):
            digest_report(make_report({}), min_verified_peers=True)
        with self.assertRaises(PeerLivenessError):
            digest_report(make_report({}), min_verified_peers=2.5)
        with self.assertRaises(PeerLivenessError):
            digest_register(object(), min_verified_peers=1)


class DigestRegisterTest(unittest.TestCase):
    def test_digest_register_reuses_export_report(self):
        reg = CooperationRegister(max_age_seconds=60.0, now_provider=lambda: NOW)
        reg.record(verified_obs("peer-a", 1))
        reg.record(verified_obs("peer-b", 1))
        out = digest_register(reg, min_verified_peers=2)
        self.assertEqual(out["verdict"], QUORUM_MET)
        self.assertEqual(out["alive_verified"], 2)
        self.assertEqual(out["peer_count"], 2)

    def test_stale_peer_is_not_counted_alive(self):
        # recorded at NOW, read at NOW+120 with max_age 60 -> STALE at read time
        reg = CooperationRegister(max_age_seconds=60.0,
                                  now_provider=lambda: NOW + 120.0)
        reg.record(verified_obs("peer-a", 1))
        out = digest_register(reg, min_verified_peers=1)
        self.assertEqual(out["verdict"], QUORUM_NOT_MET)
        self.assertEqual(out["counts"][STALE_STATE], 1)

    def test_failed_attempt_never_upgrades_view(self):
        reg = CooperationRegister(max_age_seconds=60.0, now_provider=lambda: NOW)
        bad = Observation(
            peer_id="peer-x", key_id="k1", sequence=1, received_at=NOW,
            software_version="1.0", capabilities=(), state="INVALID",
            verification=Verification(state="INVALID", reason="bad signature",
                                      signature_checked=False,
                                      freshness_checked=False,
                                      replay_checked=False),
        )
        reg.record(bad)
        out = digest_register(reg, min_verified_peers=1)
        self.assertEqual(out["verdict"], QUORUM_NOT_MET)
        self.assertEqual(out["counts"][UNKNOWN_STATE], 1)
        self.assertEqual(out["alive_verified"], 0)


class CliTest(unittest.TestCase):
    def test_self_check_exit0_and_honest_payload(self):
        repo_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        path = os.path.join(repo_root, "controller", "peer_liveness.py")
        proc = subprocess.run([sys.executable, path, "--self-check"],
                              capture_output=True, text=True)
        self.assertEqual(proc.returncode, 0, msg=proc.stderr)
        payload = json.loads(proc.stdout)
        self.assertTrue(all(payload["checks"]))
        self.assertEqual(payload["reale_peer_daten"], NICHT_GEPRUEFT)

    def test_main_without_args_exit2(self):
        self.assertEqual(main([]), 2)


if __name__ == "__main__":
    unittest.main()
