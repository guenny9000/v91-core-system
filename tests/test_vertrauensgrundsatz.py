"""
Tests fuer docs/V91-VERTRAUENSGRUNDSATZ.md (Vertrauensgrundsatz
VETRAUEN_NUR_DURCH_NACHWEIS, Betreiber-Leitlinie 01.12.2026).
Doku-pinnende Tests [DOKUMENT == LEITLINIE != AUSFUEHRUNGSAUTOMAT]:
geprueft wird der Wortlaut der Datei, NICHT eine behauptete Wirkung.
KEINE_FIKTIVEN_NACHWEISE: nichts hier behauptet reale Eingriffe.
"""
from __future__ import annotations

import pathlib
import re

DOC = pathlib.Path(__file__).resolve().parents[1] / "docs" / "V91-VERTRAUENSGRUNDSATZ.md"


def text() -> str:
    return DOC.read_text(encoding="utf-8")


def flat(s: str) -> str:
    return re.sub(r"\s+", " ", s)


def test_doc_exists_and_ascii() -> None:
    assert DOC.is_file()
    raw = DOC.read_bytes()
    assert all(b < 128 for b in raw), "ASCII-pure erwartet"


def test_grundsatz_pinned() -> None:
    t = flat(text())
    assert "VERTRAUEN_NUR_DURCH_NACHWEIS" in t
    assert "REGEL_EXISTENZ != REGEL_EINHALTUNG" in t
    assert "VERSPRECHEN != BELEG" in t
    assert "CLAIM != EVIDENCE" in t


def test_sieben_prinzipien_pinned() -> None:
    t = flat(text())
    for p in ["UNABHAENGIGKEIT", "NACHWEISBARKEIT", "TRANSPARENZ",
              "DEZENTRALITAET", "FREIWILLIGE_KOOPERATION",
              "GRUNDVERSORGUNGSSCHUTZ", "KORREKTURFAEHIGKEIT"]:
        assert p in t, p
    assert t.count("1. UNABHAENGIGKEIT") == 1
    assert t.count("7. KORREKTURFAEHIGKEIT") == 1


def test_selbstbindung_pinned() -> None:
    t = flat(text())
    assert "KONTROLLE_GILT_AUCH_FUER_V91" in t
    assert "V91 darf selbst keine unkontrollierte Macht werden" in t


def test_zyklus_pinned() -> None:
    t = flat(text())
    for s in ["MOEGLICHKEIT", "PRUEFUNG", "NACHWEIS", "NUTZEN",
              "MONITORING", "VERBESSERUNG", "ERNEUTE_PRUEFUNG"]:
        assert s in t, s
    assert "KEIN Ausfuehrungsautomat" in t
    assert "max_best_rechner" in t


def test_wirkungsmassstab_pinned() -> None:
    t = flat(text())
    assert "WIRKUNG_AUSSEN != REGISTRIEREN_INNEN" in t
    assert "NICHT_GEPRUEFT" in t


def test_grenzen_unveraendert_pinned() -> None:
    t = flat(text())
    assert "Allowlist" in t
    assert "FREIGABE != BERECHTIGUNG" in t
    assert "LEITLINIE != VOLLZUG" in t
    assert "Keine Eingriffe in fremde Systeme" in t


def test_keine_neue_befugnis_pinned() -> None:
    t = flat(text())
    assert "LEITLINIE != NEUE BEFUGNIS" in t
    assert "KEINE neuen" in t


def test_bezug_kein_duplikat() -> None:
    t = flat(text())
    for ref in ["V91-MAX-BEST-GELUEBNIS.md",
                "V91-MAX-BEST-ENTDECKUNGSAUFTRAG.md",
                "V91-MAX-BEST-DAUERPROTOKOLL.md",
                "V91-GLOBAL-FEDERATION-DIRECTIVE.md",
                "V91-AUTONOMIE-GRUNDSAETZE.md"]:
        assert ref in t, ref
        assert (DOC.parent / ref).is_file(), ref


def test_nichts_behauptet_realwirkung() -> None:
    t = text()
    for forbidden in ["WIRKT BEREITS", "VERIFIZIERT:", "BEREITS INSTALLIERT"]:
        assert forbidden not in t, forbidden

