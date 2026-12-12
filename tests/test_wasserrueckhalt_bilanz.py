"""Tests: Wasserrueckhalt-Bilanz Garten Edendorf (Issue #779).

Selbst enthalten: nur eigene Fixtures (SYNTHETIC_TEST_DATA), kein
Netz, keine Runner-Dateien. ABGELEITET != GEMESSEN bleibt gepinnt.
"""
import pytest

from controller.wasserrueckhalt_bilanz import (
    FLAECHEN_ARTEN,
    FlaecheAngabe,
    NICHT_GEPRUEFT,
    SpeicherAngabe,
    Status,
    WasserrueckhaltInputError,
    regenertrag,
    regenertrag_flachen,
    speichernutzung,
)

Q = "SELF-CHECK-FIXTURE"
TS = "2026-12-12T07:00:00Z"



def test_speicher_struktur_validiert():
    s = SpeicherAngabe("z", 1000.0, Q)
    assert s.nennvolumen_l == 1000.0
    with pytest.raises(WasserrueckhaltInputError):
        SpeicherAngabe("z", 0.0, Q)
    with pytest.raises(WasserrueckhaltInputError):
        SpeicherAngabe("z", -5.0, Q)
    with pytest.raises(WasserrueckhaltInputError):
        SpeicherAngabe("z", float("inf"), Q)
    with pytest.raises(WasserrueckhaltInputError):
        SpeicherAngabe("", 1000.0, Q)
    with pytest.raises(WasserrueckhaltInputError):
        SpeicherAngabe("z", 1000.0, "  ")


def test_flaeche_struktur_validiert():
    f = FlaecheAngabe("d", "DACH", 25.0, Q)
    assert f.art == "DACH"
    with pytest.raises(WasserrueckhaltInputError):
        FlaecheAngabe("d", "PARKPLATZ", 25.0, Q)
    with pytest.raises(WasserrueckhaltInputError):
        FlaecheAngabe("d", "DACH", 0.0, Q)
    with pytest.raises(WasserrueckhaltInputError):
        FlaecheAngabe("d", "DACH", float("nan"), Q)
    with pytest.raises(WasserrueckhaltInputError):
        FlaecheAngabe("d", "DACH", 25.0, "")


def test_nutzungsgrad_mathematik():
    s = SpeicherAngabe("z", 1000.0, Q)
    erg = speichernutzung(750.0, s)
    assert erg.anteil == 0.75
    assert erg.status is Status.ABGELEITET


def test_nutzungsgrad_ohne_messwert_ist_nicht_geprueft():
    erg = speichernutzung(None, SpeicherAngabe("z", 1000.0, Q))
    assert erg.status is NICHT_GEPRUEFT
    assert erg.anteil is None  # NIEMALS 0-Ersatz


def test_nutzungsgrad_uebervoll_ist_widerspruch():
    s = SpeicherAngabe("z", 1000.0, Q)
    with pytest.raises(WasserrueckhaltInputError):
        speichernutzung(1000.5, s)


def test_nutzungsgrad_negativ_verweigert():
    with pytest.raises(WasserrueckhaltInputError):
        speichernutzung(-1.0, SpeicherAngabe("z", 1000.0, Q))
    with pytest.raises(WasserrueckhaltInputError):
        speichernutzung(True, SpeicherAngabe("z", 1000.0, Q))


def test_regenertrag_definition_1mm_1m2_1l():
    f = FlaecheAngabe("d", "DACH", 25.0, Q)
    erg = regenertrag(12.0, f, quelle=Q, quelle_ts=TS)
    assert erg.liter == 300.0
    assert erg.status is Status.ABGELEITET
    assert erg.nach_flaeche == (("d", 300.0),)


def test_regenertrag_ohne_niederschlag_nicht_geprueft():
    f = FlaecheAngabe("d", "DACH", 25.0, Q)
    erg = regenertrag(None, f, quelle=Q, quelle_ts=TS)
    assert erg.status is NICHT_GEPRUEFT and erg.liter is None


def test_regenertrag_benoetigt_quelle_und_zeitstempel():
    f = FlaecheAngabe("d", "DACH", 25.0, Q)
    with pytest.raises(WasserrueckhaltInputError):
        regenertrag(12.0, f, quelle="", quelle_ts=TS)
    with pytest.raises(WasserrueckhaltInputError):
        regenertrag(12.0, f, quelle=Q, quelle_ts="")
    with pytest.raises(WasserrueckhaltInputError):
        regenertrag(-1.0, f, quelle=Q, quelle_ts=TS)


def test_regenertrag_null_niederschlag_ist_null_liter():
    f = FlaecheAngabe("d", "DACH", 25.0, Q)
    erg = regenertrag(0.0, f, quelle=Q, quelle_ts=TS)
    assert erg.liter == 0.0 and erg.status is Status.ABGELEITET


def test_regenertrag_flachen_summiert_je_flaeche():
    fs = [FlaecheAngabe("d1", "DACH", 25.0, Q),
          FlaecheAngabe("m1", "MULDE", 10.0, Q),
          FlaecheAngabe("t1", "TEICH", 40.0, Q)]
    erg = regenertrag_flachen(2.0, fs, quelle=Q, quelle_ts=TS)
    assert erg.liter == (2.0 * 25 + 2.0 * 10 + 2.0 * 40)
    assert dict(erg.nach_flaeche) == {"d1": 50.0, "m1": 20.0, "t1": 80.0}
    assert erg.status is Status.ABGELEITET


def test_regenertrag_flachen_leer_verweigert():
    with pytest.raises(WasserrueckhaltInputError):
        regenertrag_flachen(2.0, [], quelle=Q, quelle_ts=TS)


def test_regenertrag_flachen_ohne_messwert_nicht_geprueft():
    erg = regenertrag_flachen(None, [FlaecheAngabe("d", "DACH", 25.0, Q)],
                              quelle=Q, quelle_ts=TS)
    assert erg.status is NICHT_GEPRUEFT and erg.liter is None


def test_flaechen_arten_vertrag_pinned():
    assert FLAECHEN_ARTEN == ("DACH", "VERSICKERUNG", "MULDE", "GRABEN", "TEICH")


def test_self_check_cli_laeuft():
    import subprocess
    import sys
    from pathlib import Path
    root = Path(__file__).resolve().parents[1]
    result = subprocess.run(
        [sys.executable, "controller/wasserrueckhalt_bilanz.py", "--self-check"],
        cwd=str(root), capture_output=True, text=True, timeout=120)
    assert result.returncode == 0, result.stderr
    import json
    report = json.loads(result.stdout)
    assert report["mechanismus"] == "getestet"
    assert report["reale_messreihe"] == "NICHT_GEPRUEFT"
    assert report["wirkung_aussen"] == "NICHT_GEPRUEFT"
