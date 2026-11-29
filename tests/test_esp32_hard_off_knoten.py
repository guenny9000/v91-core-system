"""Doku-pinnende Tests fuer docs/V91-ESP32-HARD-OFF-KNOTEN.md (Vorlage)."""
import re
from pathlib import Path

DOC = Path(__file__).resolve().parents[1] / "docs" / "V91-ESP32-HARD-OFF-KNOTEN.md"
RAW = DOC.read_text(encoding="ascii")
T = re.sub(r"\s+", " ", RAW)


def test_vorlage_nicht_echtlauf():
    assert "SCRIPTED != INSTALLED" in T
    assert "Vorlage != ECHTLAUF" in T
    assert "TESTBAR != GEFLASHT" in T


def test_matrix_vier_kategorien():
    for k in ("KERNLASTEN", "TRAEGE/INDUKTIVE LASTEN", "RECHENKNOTEN",
              "KLEINSTVERBRAUCHER"):
        assert k in T, "fehlende Kategorie: " + k


def test_schwellen_wie_kanon_663():
    assert "500 W" in T and "200 W" in T
    assert "Min-ON 15" in T or "MIN_ON_SEC = 15" in T
    assert "MIN_OFF_SEC = 30" in T
    assert "KEINE zweite Parameter-Wahrheit" in T or "KEINE zweite" in T


def test_keine_fiktive_evidenz():
    assert "550.0" in T  # nur als dokumentierte ENTFERNUNG erwaehnt
    assert "FIKTIVE EVIDENZ" in T
    assert "fail-closed" in T


def test_kernlast_und_unknown_stopp():
    assert "KERNLAST" in T
    assert "UNKNOWN = Stopp" in T


def test_foederation_read_only():
    assert "READ-ONLY" in T
    assert "KEIN Knoten akzeptiert eingehende SCHALT-Befehle" in T


def test_bistabil_und_weckpfad():
    assert "BISTABILE" in T
    assert "0,0 W" in T
    assert "Weckpfad" in T


def test_korrekturen_dokumentiert():
    assert "mojibake" in T
    assert "ENFTERNT" in T or "ENTFERNT" in T


def test_no_duplicate_reuse():
    assert "hard_off_controller.py" in T
    assert "ALLEINVERBINDLICH" in T


def test_ascii_und_groesse():
    RAW.encode("ascii")
    assert len(RAW.encode()) < 8192
