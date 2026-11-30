"""Doku-pinnende Tests fuer docs/V91-GLOBAL-LOKAL-MANDAT.md."""
import re
from pathlib import Path

DOC = Path(__file__).resolve().parents[1] / "docs" / "V91-GLOBAL-LOKAL-MANDAT.md"
RAW = DOC.read_text(encoding="ascii")
T = re.sub(r"\s+", " ", RAW)
ROOT = DOC.parents[1]


def test_kern_wortgetreu():
    assert "Input-Quelle, nicht als Outputsicherheitsgarantie" in T
    assert "Globaler Kontext = Hypothese, bis er durch lokalen" in T
    assert "EvidenceReport verifiziert" in T
    assert "Ziel-Szenario" in T
    assert "Gesetz der Moeglichkeit" in T
    assert "Wir arbeiten mit beiden" in T


def test_regel_global_ist_nicht_nachweis():
    assert "R1 GLOBAL != NACHWEIS" in T
    assert "NIE Erfolgsnachweis" in T
    assert "V91-WIRK-NNNN" in T
    assert "WIRKUNG AUSSEN != REGISTRIEREN INNEN" in T


def test_regel_hypothese_vor_messung():
    assert "R2 HYPOTHESE VOR MESSUNG" in T
    assert "NIEMALS Ersatz fuer Messung" in T
    assert "ANNAHME != MESSUNG" in T
    assert "UNGEMESSEN != GESCHAETZT" in T


def test_regel_gap_bleibt_unknown():
    assert "R3 GAP BLEIBT UNKNOWN" in T
    assert "GLOBAL_BASELINE und WIRK_ID_BASELINE" in T
    assert "UNKNOWN != PASS" in T
    assert "kein 0-Ersatz" in T


def test_regel_adapterprinzip():
    assert "R4 ADAPTER-PRINZIP" in T
    assert "nachweisbaren lokalen Pfad (wirk_id)" in T
    assert "REALRUN_UNKNOWN != REALRUN_PASS" in T


def test_regel_keine_globale_rechtfertigung():
    assert "R5 KEINE GLOBALE RECHTFERTIGUNG" in T
    assert "KEINE Befugnisse ueber fremde Systeme" in T
    assert "REQUEST != AUTHORIZATION" in T
    assert "V91-WIRKUNGSKREISE-2026-11-26.md" in T


def test_bestandsmodule_sind_real():
    for rel in (
        "controller/iea_stats_adapter.py",
        "controller/fao_stats_adapter.py",
        "controller/who_stats_adapter.py",
        "controller/who_gho_bridge.py",
        "controller/energy_charts_adapter.py",
        "controller/evidence_report.py",
        "controller/daily_report.py",
        "docs/V91-WIRKUNGSKREISE-2026-11-26.md",
    ):
        assert (ROOT / rel).exists(), rel
    assert "NUR_BETREIBER" in T
    assert "NO_DUPLICATE" in T
    assert "max_best_rechner" in T and "max_best_datenbruecke" in T


def test_fiktionen_zurueckgewiesen():
    assert "keinen planetaren Master-Daemon" in T
    assert "NORM != IST" in T
    assert "PR #652" in T
    assert "SCRIPTED != INSTALLED" in T
    assert "KEIN V91-Messwert" in T


def test_fiktionstoken_nur_als_zitat():
    # Die Fremd-Status-Token duerfen NUR als zitierte, zurueckgewiesene
    # Formulierung vorkommen, nie als eigener Status des Systems.
    assert '"UNSTOPPABLE"' in T
    assert '"ULTIMATE STASIS"' in T
    assert "STATUS: UNSTOPPABLE" not in T
    assert "ULTIMATE STASIS." not in T
    assert "V167.0.0 ist NICHT Teil der V91-Markensequenz" in T


def test_grenzen_ehrlich():
    assert "DOKUMENTIERT != IMPLEMENTIERT" in T
    assert "NICHT gebaut und NICHT behauptet" in T
    assert "Issues #101/#103" in T
