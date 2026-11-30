"""Doku-pinnende Tests fuer docs/V91-LEDGER-CONTINUITY-AUDIT-2026-11-30.md."""
import re
from pathlib import Path

DOC = Path(__file__).resolve().parents[1] / "docs" / "V91-LEDGER-CONTINUITY-AUDIT-2026-11-30.md"
RAW = DOC.read_text(encoding="ascii")
T = re.sub(r"\s+", " ", RAW)


def test_vier_regeln_verriegelt():
    assert "ZEITSTEMPEL STRIKT" in T
    assert "NICHT_ZAHLBAR" in T
    assert "KETTENBRUCH GENAU EINMAL" in T
    assert "KEINEN zweiten falschen Bruch" in T
    assert "LEERZEILE = BEFUND" in T
    assert "SOLL-PROFIL != GESETZ" in T


def test_phantom_nachmessung_ehrlich():
    assert "EXISTIERT NICHT im Bestand" in T
    assert "Phantom-Entwurf" in T
    assert "APPROVED/IDLE/VETO" in T
    assert "timestamp_utc" in T
    assert "issued_at (int, Unix-Sekunden" in T


def test_echter_fund_pr680():
    assert "PR #680" in T
    assert "filterte Leerzeilen still" in T


def test_reuse_und_grenzen():
    assert "AUDIT != LADEN" in T
    assert "AUDIT != EINGRIFF != VOLLZUG" in T
    assert "BEFUND != PASS" in T
    assert "KANON == ABLEITUNG != ZWEITE_WAHRHEIT" in T
    assert "NICHT_GEPRUEFT" in T


def test_betrieb_und_exitcodes():
    assert "--soll-approve" in T
    assert "0 = VERIFIZIERT" in T
    assert "2 = NICHT_PRUEFBAR" in T
    assert "SOLAR-DESKTOP-01 ist Betreiber-Sache" in T


def test_ascii_und_groesse():
    RAW.encode("ascii")
    assert len(RAW.encode()) < 8192
