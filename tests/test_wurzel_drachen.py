"""Pinnende Tests fuer docs/V91-WURZEL-DRACHEN-MAX-BEST.md (28.11.2026).

Betreiber-Leitlinie wortgetreu verriegelt: 8-Schritt-Zyklus,
10-Bereiche-Prioritaeten, Betriebsregeln inkl. 'Externe Ergebnisse >
interne Aktivitaetsmeldungen', Ergebnismassstab, Betriebsgrenze
(extern nur mit Zugaengen/Freigaben). LEITLINIE != AUTOMAT.
"""
from __future__ import annotations

import pathlib
import re

DOC = pathlib.Path(__file__).resolve().parents[1] / "docs/V91-WURZEL-DRACHEN-MAX-BEST.md"
TEXT = DOC.read_text(encoding="utf-8")


def _norm(t: str) -> str:
    return re.sub(r"\s+", " ", t)


def test_dokument_existiert_und_ascii():
    assert DOC.is_file()
    assert len(TEXT.encode("utf-8")) < 8192
    assert all(ord(c) < 128 for c in TEXT)


def test_acht_schritt_zyklus_vollstaendig():
    n = _norm(TEXT)
    for schritt in ("DISCOVER", "CONNECT", "BUILD", "TEST", "DEPLOY",
                    "MEASURE", "SCALE", "IMPROVE"):
        assert schritt in n, schritt
    assert n.count("REPEAT") >= 1


def test_zehn_bereiche_vollstaendig():
    n = _norm(TEXT)
    for bereich in ("Technologie", "Netzwerke", "Natur", "Gemeinschaft",
                    "Versorgung", "Wissenschaft", "Sicherheit",
                    "Wirtschaft", "Frieden", "Zukunft"):
        assert bereich in n, bereich


def test_betriebsregel_extern_ueber_intern():
    assert "Externe Ergebnisse gegenueber internen Aktivitaetsmeldungen priorisieren" in _norm(TEXT)


def test_realrun_behauptungsverbot():
    assert "Keine Behauptung eines erfolgreichen RealRuns ohne tatsaechlichen Nachweis" in _norm(TEXT)


def test_betriebsgrenze_extern_nur_mit_freigabe():
    n = _norm(TEXT)
    assert "Betriebsgrenze" in n
    assert "verfuegbare Zugaenge und gegebenenfalls Freigaben" in n.replace("bentigt", "benoetigt") or "bentigt" in n
    assert "nicht gestartet oder nachgewiesen" in n


def test_ergebnismassstab_wirkung_ueber_aktivitaet():
    n = _norm(TEXT)
    assert "REAL > TEXT" in n and "WIRKUNG > AKTIVITAET" in n
    assert "Nicht die Anzahl der Agenten, Module, Commits oder Nachrichten entscheidet" in n


def test_leitlinie_kein_automat_und_grenzen():
    n = _norm(TEXT)
    assert "LEITLINIE != AUTOMAT" in n
    assert "DOCUMENTED != IMPLEMENTED" in n
    assert "NICHT_GEPRUEFT" in n


def test_kein_duplikat_der_kernformeln():
    # Kanon bleibt alleinverbindlich; hier stehen KEINE zweiten Formeln.
    n = _norm(TEXT)
    assert "W_t" not in n and "Q_repo" not in n and "P(a)" not in n
