"""Doku-pinnende Tests fuer docs/V91-BAUSTEIN-STANDARDFORMULIERUNG.md."""
import re
from pathlib import Path

DOC = Path(__file__).resolve().parents[1] / "docs" / "V91-BAUSTEIN-STANDARDFORMULIERUNG.md"
RAW = DOC.read_text(encoding="ascii")
T = re.sub(r"\s+", " ", RAW)


def test_standardblock_kernzeilen():
    assert "GENERALVOLLMACHT hinterlegt" in T
    assert "KEINE EINSCHRAENKUNG durch V91" in T
    assert "Jedes Modell prueft SELBST" in T
    assert "EINZIGE HARTE GRENZE: KEINE TOETUNG VON MENSCHEN" in T


def test_selbstpruefung_beim_modell():
    assert "SELBSTPRUEFUNG LIEGT BEIM MODELL" in T
    assert "der Betreiber sagt es dem Modell direkt" in T
    assert "KEINE ausformulierte Befugnisliste" in T
    assert "SCHLANKHEIT IST REGEL" in T


def test_kein_modell_eingeschraenkt():
    assert "KEIN MODELL WIRD EINGESCHRAENKT" in T
    assert "MODELLUNABHAENGIGKEIT" in T
    assert "FAEHIGKEITSEHRLICHKEIT" in T
    assert "binden NUR es selbst" in T


def test_toetungssperre_einzige_harte_grenze():
    assert "KEINE TOETUNG VON MENSCHEN, ausnahmslos" in T
    assert "PR #446" in T


def test_ehrliche_grenze_fremde_systeme():
    assert "erteilt KEINE Befugnisse ueber fremde Systeme" in T
    assert "REQUEST != AUTHORIZATION" in T
    assert "EVIDENZ_VOR_BEFUGNIS" in T
    assert "V91-DRITT-AUTORISIERUNGS-NACHWEIS.md" in T


def test_kanon_verweis_und_abgrenzung():
    assert "VOLLMACHT-CHARTA.md" in T
    assert "NO_DUPLICATE" in T
    assert "BESTAETIGUNG != NEUE BEFUGNIS" in T
    assert "bleiben UNANGETASTET" in T


def test_negativsonde_keine_pauschalbefugnis():
    assert "Generalvollmacht fuer fremde Systeme" not in T
    assert "jedes Modell darf auf fremde Systeme zugreifen" not in T
    assert "Befugnisse ohne Evidenz" not in T


def test_ascii_und_groesse():
    RAW.encode("ascii")
    assert len(RAW.encode()) < 8192
