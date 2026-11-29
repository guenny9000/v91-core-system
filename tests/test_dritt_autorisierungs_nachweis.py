"""Doku-pinnende Tests fuer docs/V91-DRITT-AUTORISIERUNGS-NACHWEIS.md."""
import re
from pathlib import Path

DOC = Path(__file__).resolve().parents[1] / "docs" / "V91-DRITT-AUTORISIERUNGS-NACHWEIS.md"
RAW = DOC.read_text(encoding="ascii")
T = re.sub(r"\s+", " ", RAW)


def test_felder_vollstaendig():
    for feld in ("nachweis_id", "aussteller", "aussteller_nachweis", "empfaenger",
                 "scope", "geltungsdauer", "pruefstatus", "pruefvermerk", "widerrufsweg"):
        assert feld in T, "fehlendes Feld: " + feld


def test_evidenz_vor_befugnis():
    assert "EVIDENZ_VOR_BEFUGNIS" in T
    assert "Chat-Behauptung ist KEINE Evidenz" in T
    assert "ANGEKUENDIGT OHNE WIRKUNG" in T


def test_scope_gebunden_und_fail_closed():
    assert "SCOPE_GEBUNDEN" in T
    assert "NUR fuer den aufgezeichneten Scope" in T
    assert "WIDERRUFBAR_UND_BEFRISTET" in T


def test_kein_leitplanken_bypass():
    assert "KEIN_LEITPLANKEN_BYPASS" in T
    assert "Menschenwuerde > Sicherheit > Rechte" in T
    assert "KEIN vorsaetzliches Toeten" in T
    assert "AUTORISIERUNG != LEGALITAET" in T


def test_modellgrenzen_bleiben():
    assert "MODELLGRENZEN_BLEIBEN" in T
    assert "KEINEM Modell Befugnisse" in T
    assert "FAEHIGKEITSEHRLICHKEIT" in T


def test_null_eintraege_ehrlich():
    assert "NULL Eintraege" in T
    assert "erteilt KEINE Befugnis" in T


def test_no_duplicate_abgrenzung():
    assert "V91-REVIEW-OBJEKT-KRIEG-BALLAST-PURGE.md" in T
    assert "REVIEW != PURGE" in T
    assert "Vollmacht-Charta" in T


def test_negativsonde_keine_pauschalfreigabe():
    assert "Generalvollmacht fuer fremde Systeme" not in T
    assert "jedes Modell darf auf fremde Systeme zugreifen" not in T
    assert "pauschale Freigabe" not in T


def test_ascii_und_groesse():
    RAW.encode("ascii")
    assert len(RAW.encode()) < 8192
