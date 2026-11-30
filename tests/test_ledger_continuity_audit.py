"""Tests: Ledger-Continuity-Audit (Betreiber-Direktive 30.11.2026, kein stilles PASS).

Kernprinzipien: Zeitstempel strikt (ohne issued_at NICHT_ZAHLBAR),
KETTENBRUCH genau einmal (kein Folge-Fehler), Leerzeile = BEFUND,
SOLL-PROFIL != GESETZ, Datei fehlt = NICHT_PRUEFBAR ohne erfundene Werte.
Selbst enthaltene Fixtures in tempfile; KEINE Dateien ausserhalb
eigener Erzeugung (Runner-Regel #525).
"""
import hashlib
import importlib
import json
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from controller.ledger_continuity_audit import (
    audit_ledger,
    format_report,
    main,
)


def _canonical(record):
    return json.dumps(record, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")


def _entry_hash(prev, record):
    return hashlib.sha256(_canonical({"prev": prev, "entry": record})).hexdigest()


def _line(prev, record, hash_override=None):
    return json.dumps(
        {"prev": prev, "entry": record, "entry_hash": hash_override or _entry_hash(prev, record)},
        sort_keys=True, separators=(",", ":"), ensure_ascii=False,
    )


def _vote(sequence, approve, issued_at=1000):
    return {
        "record_type": "quorum_vote",
        "signature_algorithm": "ED25519",
        "agent_id": "agent-" + str(sequence),
        "epoch": 0,
        "sequence": sequence,
        "approve": approve,
        "issued_at": issued_at,
        "policy_version": "p1",
    }


def _receipt(sequence, stance, issued_at=1000):
    return {
        "record_type": "review_receipt",
        "receipt_schema_version": "v1",
        "signature_algorithm": "ED25519",
        "agent_id": "agent-" + str(sequence),
        "provider": "prov",
        "model": "m1",
        "stance": stance,
        "rationale": "r",
        "evidence": ["e1"] if stance != "ABSTAIN" else [],
        "approve": stance == "APPROVE",
        "vote_binding_hash": "b" * 8,
        "epoch": 0,
        "sequence": sequence,
        "issued_at": issued_at,
        "policy_version": "p1",
    }


def _write_ledger(lines):
    tmp = tempfile.mkdtemp()
    path = Path(tmp) / "ledger.jsonl"
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return path


def _chain(records, break_at=None):
    lines = []
    prev = "GENESIS"
    for i, rec in enumerate(records, start=1):
        eff_prev = prev
        if break_at is not None and i == break_at:
            eff_prev = "f" * 64
        lines.append(_line(eff_prev, rec))
        prev = _entry_hash(eff_prev, rec)
    return lines


def test_sauberes_ledger_verifiziert():
    records = [_vote(i, i % 3 != 0, issued_at=900 + i) for i in range(1, 11)]
    path = _write_ledger(_chain(records))
    r = audit_ledger(str(path))
    assert r.status == "VERIFIZIERT"
    assert r.befunde == []
    assert r.eintraege == 10
    assert r.kette_ok_bis == 10
    assert r.kettenbruch_zeile is None
    assert r.nach_bruch == 0


def test_kettenbruch_genau_einmal_kein_folgefehler():
    records = [_vote(i, True, issued_at=1000 + i) for i in range(1, 8)]
    path = _write_ledger(_chain(records, break_at=4))
    r = audit_ledger(str(path))
    assert r.status == "BEFUNDE"
    assert r.kettenbruch_zeile == 4
    brueche = [b for b in r.befunde if b.art == "KETTENBRUCH"]
    assert len(brueche) == 1, "genau EIN KETTENBRUCH, kein Folge-Fehler"
    assert r.nach_bruch == 3, "Eintraege 5-7 zaehlen als NACH_BRUCH"
    assert r.kette_ok_bis == 3


def test_leerzeilen_sind_befunde():
    records = [_vote(1, True), _vote(2, True)]
    lines = _chain(records)
    lines.insert(1, "")
    lines.append("")
    path = _write_ledger(lines)
    r = audit_ledger(str(path))
    assert r.leerzeilen == 2
    assert [b for b in r.befunde if b.art == "LUECKE_LEERZEILE"], "Luecke ist Luecke"


def test_ohne_zeitstempel_nicht_zaehlbar_kein_stiller_pass():
    rec = _vote(1, True)
    rec.pop("issued_at")
    lines = _chain([rec, _vote(2, True, issued_at=1000)])
    path = _write_ledger(lines)
    r = audit_ledger(str(path), fenster_von=0, fenster_bis=2000)
    assert r.nicht_zaehlbar == 1
    assert any(b.art == "ZEITSTEMPEL_FEHLT" for b in r.befunde)
    assert r.fenster_treffer == 1, "ohne Zeitstempel NICHT im Fenster gezaehlt"
    assert r.status == "BEFUNDE", "kein stilles PASS"


def test_datei_fehlt_nicht_pruefbar():
    r = audit_ledger("/nicht/vorhanden/ledger.jsonl")
    assert r.status == "NICHT_PRUEFBAR"
    assert r.messung_approve is None, "kein erfundener Wert"
    rc = main(["/nicht/vorhanden/ledger.jsonl"])
    assert rc == 2


def test_hash_manipulation_ist_befund():
    rec = _vote(1, True)
    path = _write_ledger([_line("GENESIS", rec, hash_override="0" * 64)])
    r = audit_ledger(str(path))
    assert any(b.art == "HASH_UNPLAUSIBEL" for b in r.befunde)


def test_soll_profil_ist_kein_naturgesetz():
    records = [_vote(1, True, issued_at=100), _vote(2, True, issued_at=110),
               _vote(3, False, issued_at=120), _vote(4, False, issued_at=130)]
    path = _write_ledger(_chain(records))
    r = audit_ledger(str(path), soll_approve=0.8)
    assert r.messung_approve == 0.5
    assert r.abweichung == -0.3
    text = format_report(r)
    assert "SOLL-PROFIL" in text
    assert "KEIN Naturgesetz" in text
    assert "ANNAHME != MESSUNG" in text


def test_fenster_zaehlt_nur_zaehlbare_treffer():
    records = [_vote(1, True, issued_at=100), _vote(2, True, issued_at=200),
               _vote(3, True, issued_at=300)]
    path = _write_ledger(_chain(records))
    r = audit_ledger(str(path), fenster_von=100, fenster_bis=200)
    assert r.fenster_treffer == 2
    assert r.zustimmend_basis == 2, "Zustimmungsmessung nur im Fenster"


def test_read_only_datei_unangetastet():
    records = [_vote(i, True, issued_at=1000 + i) for i in range(1, 5)]
    path = _write_ledger(_chain(records))
    before = path.read_bytes()
    audit_ledger(str(path), fenster_von=0, fenster_bis=9999, soll_approve=1.0)
    assert path.read_bytes() == before, "AUDIT schreibt NIEMALS"


def test_unlesbare_zeile_ist_befund():
    lines = [_line("GENESIS", _vote(1, True)), "{ kein json", _line("x", _vote(2, True))]
    path = _write_ledger(lines)
    r = audit_ledger(str(path))
    assert r.unlesbar == 1
    assert any(b.art == "ZEILE_UNLESBAR" for b in r.befunde)


def test_abgeschnittene_letzte_zeile():
    rec = _vote(1, True)
    line = _line("GENESIS", rec)
    tmp = tempfile.mkdtemp()
    path = Path(tmp) / "ledger.jsonl"
    path.write_text(line, encoding="utf-8")  # ohne Zeilenende
    r = audit_ledger(str(path))
    assert any(b.art == "ABGESCHNITTEN" for b in r.befunde)


def test_unvollstaendiger_eintrag():
    tmp = tempfile.mkdtemp()
    path = Path(tmp) / "ledger.jsonl"
    path.write_text(json.dumps({"prev": "GENESIS"}) + "\n", encoding="utf-8")
    r = audit_ledger(str(path))
    assert any(b.art == "EINTRAG_UNVOLLSTAENDIG" for b in r.befunde)


def test_fremdformate_keine_geratene_messung():
    rec = {"record_type": "was_auch_immer", "issued_at": 5}
    path = _write_ledger(_chain([rec]))
    r = audit_ledger(str(path))
    assert r.zustimmend_gemessen is None
    assert r.messung_approve is None, "NICHT_GEMESSEN statt 0-Ersatz"


def test_receipt_stance_zustimmung():
    records = [_receipt(1, "APPROVE"), _receipt(2, "REJECT"), _receipt(3, "ABSTAIN")]
    path = _write_ledger(_chain(records))
    r = audit_ledger(str(path), fenster_von=0, fenster_bis=9999)
    assert r.zustimmend_gemessen == 1
    assert r.zustimmend_basis == 3
    assert r.messung_approve == round(1 / 3, 6)


def test_exitcodes_cli():
    path = _write_ledger(_chain([_vote(1, True)]))
    assert main([str(path)]) == 0
    bad = _write_ledger([""])
    assert main([str(bad)]) == 1
    assert main(["/nicht/vorhanden/ledger.jsonl"]) == 2


def test_cli_json_ausgabe():
    path = _write_ledger(_chain([_vote(1, True, issued_at=1000)]))
    import io
    import contextlib
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        rc = main([str(path), "--json"])
    out = json.loads(buf.getvalue())
    assert rc == 0
    assert out["status"] == "VERIFIZIERT"
    assert out["eintraege"] == 1


def test_canonical_pin_gegen_crypto_receipts():
    try:
        cr = importlib.import_module("controller.crypto_receipts")
    except Exception:
        return  # cryptography fehlt lokal: Pin laeuft in CI
    sample = {"b": 1, "a": {"z": "ü", "y": 2}}
    assert _canonical(sample) == cr.canonical_record_bytes(sample)


def test_modul_selfcompile():
    res = subprocess.run(
        [sys.executable, "-m", "py_compile", "controller/ledger_continuity_audit.py"],
        cwd=str(Path(__file__).resolve().parents[1]),
        capture_output=True,
    )
    assert res.returncode == 0
