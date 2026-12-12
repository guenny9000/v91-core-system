"""Tests: Saatgut-Nachweisblock Garten Edendorf (Issue #779, Baustein Saatgut).

Selbst enthalten: nur eigene Fixtures (SYNTHETIC_TEST_DATA), kein
Netz, keine Runner-Dateien. KEIN erfundener Keimwert bleibt gepinnt.
"""
import json
import subprocess
import sys
from pathlib import Path

import pytest

from controller import seed_inventory, uas_record, evidence_report
from controller.saatgut_nachweis import (
    STATUS_BELEGT,
    STATUS_NICHT_GEPRUEFT,
    VERMEHRUNGS_ARTEN,
    KeimfachEintrag,
    SaatgutCharge,
    SaatgutNachweisError,
    nachweis_block,
    uas_record_fuer_block,
    evidence_report_fuer_block,
)

Q = "SELF-CHECK-FIXTURE"
TS = "2026-12-12T07:00:00+00:00"


def _charge(**kw):
    base = dict(batch_id="b1", sorte="fixture-sorte", herkunft=Q,
                lagerbedingungen="12 C trocken", open_pollinated=True)
    base.update(kw)
    return SaatgutCharge(**base)


def _keimprobe(**kw):
    base = dict(sample_size=50, germinated_count=45, tested_at=TS,
                conditions="SYNTHETIC_TEST_DATA Keimschrank 20 C")
    base.update(kw)
    return seed_inventory.GerminationTest(**base)


def _block(charge=None, keimprobe="default", **kw):
    charge = charge or _charge()
    if keimprobe == "default":
        keimprobe = _keimprobe()
    base = dict(ziel="Saatguterhalt", wiederherstellungspfad="isolieren+Ersatz",
                quelle=Q, datum=TS)
    base.update(kw)
    return nachweis_block(charge, keimprobe, **base)


def test_keimfach_vertrag():
    k = KeimfachEintrag("kf1", "ANZUCHT", Q, TS, "12 C trocken")
    assert k.art == "ANZUCHT"
    with pytest.raises(SaatgutNachweisError):
        KeimfachEintrag("kf1", "HYBRID-ZUCHT", Q, TS, "x")
    with pytest.raises(SaatgutNachweisError):
        KeimfachEintrag("kf1", "ANZUCHT", "", TS, "x")
    with pytest.raises(SaatgutNachweisError):
        KeimfachEintrag("kf1", "ANZUCHT", Q, "2026-12-12T07:00:00", "x")  # naiv
    with pytest.raises(SaatgutNachweisError):
        KeimfachEintrag("kf1", "ANZUCHT", Q, "quatsch", "x")
    with pytest.raises(SaatgutNachweisError):
        KeimfachEintrag("", "ANZUCHT", Q, TS, "x")
    assert VERMEHRUNGS_ARTEN == ("ANZUCHT", "STECKLING", "JUNGPFLANZE", "BAUMSCHULE")


def test_charge_vertrag():
    with pytest.raises(SaatgutNachweisError):
        _charge(open_pollinated="ja")
    with pytest.raises(SaatgutNachweisError):
        _charge(batch_id="")
    with pytest.raises(SaatgutNachweisError):
        _charge(herkunft="  ")


def test_ohne_keimprobe_nicht_geprueft_kein_keimwert():
    b = _block(keimprobe=None)
    assert b.status == STATUS_NICHT_GEPRUEFT
    assert b.keimrate_pct is None  # NIEMALS 0-Ersatz, KEIN erfundener Keimwert
    assert b.samenfest is True


def test_mit_keimprobe_belegt_und_rate_aus_evidenz():
    b = _block()
    assert b.status == STATUS_BELEGT
    assert b.keimrate_pct == 90.0  # 45/50, aus der Keimprobe gerechnet
    assert "45/50" in b.messgroesse


def test_keimprobe_unter_minimum_nicht_belegt():
    b = _block(keimprobe=_keimprobe(sample_size=20, germinated_count=14))  # 70% < 75%
    assert b.status == STATUS_NICHT_GEPRUEFT
    assert b.keimrate_pct == 70.0


def test_nicht_samenfest_nicht_belegt():
    b = _block(charge=_charge(open_pollinated=False))
    assert b.status == STATUS_NICHT_GEPRUEFT


def test_claim_neq_evidence_in_seed_inventory_pinned():
    with pytest.raises(seed_inventory.SeedInventoryError):
        seed_inventory.evaluate_seed_batch(
            batch_id="b1", crop_name="s", open_pollinated=True,
            germination_rate_pct=99.0, germination_test=_keimprobe())  # 90 != 99


def test_falscher_keimprobe_typ_abgewiesen():
    with pytest.raises(SaatgutNachweisError):
        _block(keimprobe="keimprobe-Text-ist-keine-Evidenz")


def test_nachweis_block_luftleere_felder_abgewiesen():
    with pytest.raises(SaatgutNachweisError):
        _block(ziel="")
    with pytest.raises(SaatgutNachweisError):
        _block(datum="2026-12-12")  # kein ISO-Zeitstempel mit TZ


def test_uas_record_validiert_und_ist_113():
    b = _block()
    ok, errors, record = uas_record_fuer_block(
        b, action_id="a1", pr_ref="PR#9999", vibe_mark="VIBE-TEST",
        commit_sha="abc123", next_free_vibe_mark="VIBE-TEST2")
    assert ok and errors == []
    assert record["schema_version"] == "113.0.0"
    assert record["cycle_stage"] == "SCHEMA"
    assert record["authorization"]["auth_verified"] is False
    assert any("keimprobe" in e for e in record["evidence"])


def test_uas_record_mit_unbekanntem_feld_faellt():
    b = _block()
    ok, errors, record = uas_record_fuer_block(
        b, action_id="a1", pr_ref="PR#9999", vibe_mark="VIBE-TEST", commit_sha="abc123")
    record["daemon_aktiv"] = True  # Phantom-Feld
    ok2, errors2 = uas_record.validate_record(record)
    assert not ok2 and any("unbekannte Felder" in e for e in errors2)


def test_uas_gate_stufe_test_bedarf_auth_pinned():
    b = _block()
    _, _, record = uas_record_fuer_block(
        b, action_id="a1", pr_ref="PR#9999", vibe_mark="VIBE-TEST", commit_sha="abc123")
    record["cycle_stage"] = "TEST"  # gefaehrdete Stufe ohne auth_verified
    ok, errors = uas_record.validate_record(record)
    assert not ok and any("auth_verified == true" in e for e in errors)


def test_evidence_report_roundtrip():
    b = _block()
    rep = evidence_report_fuer_block(b, producer="v91-test")
    ok, reason = __import__("controller.evidence_report", fromlist=["verify_report"]).verify_report(rep)
    assert ok, reason
    assert rep["items"][0]["status"] == "BELEGT"
    assert rep["items"][0]["evidence"]


def test_evidence_report_nicht_geprueft_ohne_evidenz_ok():
    b = _block(keimprobe=None)
    rep = evidence_report_fuer_block(b, producer="v91-test")
    assert rep["items"][0]["status"] in evidence_report.VALID_STATUSES
    assert "NICHT" in rep["items"][0]["status"]
    assert rep["items"][0]["evidence"] == []


def test_evidence_report_belegt_ohne_evidenz_faellt():
    from controller import evidence_report
    with pytest.raises(evidence_report.EvidenceReportError):
        evidence_report.build_report(
            producer="v91-test", subject="s",
            items=[{"claim": "x", "status": "BELEGT", "evidence": []}])


def test_modul_datei_ascii_pure_ausser_pflichtzeile():
    src = (Path(__file__).resolve().parents[1] / "controller" / "saatgut_nachweis.py").read_text(encoding="utf-8")
    for line in src.splitlines():
        if line.strip().startswith("AXIOM:"):
            continue  # AGATHON-Pflichtzeile mit Umlaut erlaubt
        line.encode("ascii")  # wirft UnicodeEncodeError bei Umlauten im Body


def test_self_check_cli_laeuft():
    root = Path(__file__).resolve().parents[1]
    result = subprocess.run(
        [sys.executable, "controller/saatgut_nachweis.py", "--self-check"],
        cwd=str(root), capture_output=True, text=True, timeout=120)
    assert result.returncode == 0, result.stderr
    report = json.loads(result.stdout)
    assert report["mechanismus"] == "getestet"
    assert report["block_status_mit_keimprobe"] == STATUS_BELEGT
    assert report["keimrate_pct"] == 90.0
    assert report["block_status_ohne_keimprobe"] == STATUS_NICHT_GEPRUEFT
    assert report["keimrate_ohne_keimprobe"] is None
    assert report["uas_record_valid"] is True
    assert report["reale_keimprobe"] == "NICHT_GEPRUEFT"
    assert report["reale_messreihe"] == "NICHT_GEPRUEFT"
    assert report["wirkung_aussen"] == "NICHT_GEPRUEFT"
