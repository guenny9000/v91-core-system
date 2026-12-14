#!/usr/bin/env python3
"""
V91-SYSTEM-HEADER (AGATHON-SEALED v2.4)
---------------------------------------------------------------------
STATUS: ACTIVE | VERIFICATION: REQUIRED (CLAIM != EVIDENCE)
AXIOM: Schöpfung dient dem Erhalt, der Regeneration und der Zukunft.
---------------------------------------------------------------------
Tests fuer controller/modulvertrag_bridge.py (Issue #526-Rest):
REUSE der bestehenden Vertraege (uas_record 113.0.0 + evidence_report),
KEINE neue Schnittstelle. Fail-closed-Negativsonden inklusive.
"""
from __future__ import annotations

import pathlib
import sys

_HERE = pathlib.Path(__file__).resolve().parent
_ROOT = _HERE.parent
if sys.path and pathlib.Path(sys.path[0]).resolve() == _HERE:
    sys.path.pop(0)
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

from controller import evidence_report as er  # noqa: E402
from controller import modulvertrag_bridge as mb  # noqa: E402
from controller import uas_record as uas  # noqa: E402

TS = "2026-12-14T19:00:00+00:00"
REF = "ledger::zaehler/2026-12"


def _vertrag(**over):
    basis = mb._self_check_fixture()
    basis.update(over)
    return basis


def test_energie_vertrag_konvertiert_zu_uas_113():
    ok, record, befunde = mb.vertrag_zu_uas_record(
        _vertrag(), "energie", action_id="UAS-T1", pr_ref="PR#T1",
        vibe_mark="VIBE-T1", commit_sha="a" * 40, head_sha="b" * 40,
    )
    assert ok, befunde
    assert record is not None
    assert record["schema_version"] == "113.0.0"
    assert record["cycle_stage"] == "FEEDBACK"
    rok, rerr = uas.validate_record(record)
    assert rok, rerr


def test_ungueltiger_vertrag_wird_fail_closed_nicht_konvertiert():
    vertrag = _vertrag(ergebnis={"e_gesamt_kwh": 100.0, "e_nutz_kwh": 40.0, "eta": 0.9})
    ok, record, befunde = mb.vertrag_zu_uas_record(
        vertrag, "energie", action_id="UAS-BAD", pr_ref="PR#BAD",
        vibe_mark="VIBE-BAD", commit_sha="a" * 40,
    )
    assert not ok and record is None and befunde


def test_belegt_ohne_referenz_wird_vom_modulvalidator_verweigert():
    vertrag = _vertrag(status="BELEGT")
    vertrag["quelle"]["referenz"] = ""
    ok, record, befunde = mb.vertrag_zu_uas_record(
        vertrag, "energie", action_id="UAS-B2", pr_ref="PR#B2",
        vibe_mark="VIBE-B2", commit_sha="a" * 40,
    )
    assert not ok and record is None


def test_evidence_report_belegt_mit_referenz():
    vertrag = _vertrag(status="BELEGT")
    report = mb.vertrag_zu_evidence_report(vertrag, "energie", created_at=TS)
    item = report["items"][0]
    assert item["status"] == "BELEGT"
    assert item["evidence"] == [REF]
    assert "WIRKUNG AUSSEN UNKNOWN" in item["note"]


def test_status_unknown_und_nicht_verfuegbar_gemappt():
    r1 = mb.vertrag_zu_evidence_report(_vertrag(status="UNKNOWN"), "energie", created_at=TS)
    assert r1["items"][0]["status"] == "UNKNOWN"
    r2 = mb.vertrag_zu_evidence_report(_vertrag(status="NICHT VERFUEGBAR"), "energie", created_at=TS)
    assert r2["items"][0]["status"] == "NICHT GEPRÜFT"


def test_uas_record_traegt_113_felder_ehrlich():
    ok, record, befunde = mb.vertrag_zu_uas_record(
        _vertrag(), "energie", action_id="UAS-T7", pr_ref="PR#T7",
        vibe_mark="VIBE-T7", commit_sha="c" * 40,
    )
    assert ok, befunde
    assert record["origin"]["actor_type"] == "AGENT"
    assert record["authorization"]["auth_verified"] is False
    assert record["risk_level"] == "LOW"
    assert record["rollback"] == {"available": False, "procedure": "NOT_AVAILABLE (laut Modulvertrag)"}
    assert record["follow_up_checks"][0]["status"] == "OPEN"
    assert "WIRKUNG_AUSSEN_UNKNOWN" in record["unknowns"]
    assert "BASELINE_UNKNOWN" in record["unknowns"]


def test_unbekannte_domaene_wird_abgelehnt():
    try:
        mb.vertrag_zu_evidence_item(_vertrag(), "chemie")
    except ValueError:
        return
    raise AssertionError("unbekannte domaene akzeptiert")


def test_evidence_report_build_report_validiert_fail_closed():
    vertrag = _vertrag(status="BELEGT")
    vertrag["quelle"]["referenz"] = ""
    try:
        mb.vertrag_zu_evidence_report(vertrag, "energie", created_at=TS)
    except er.EvidenceReportError:
        return
    raise AssertionError("BELEGT ohne Evidenz akzeptiert")


def test_self_check_cli_exit_0():
    assert mb.main(["--self-check"]) == 0
    assert mb.main([]) == 2
