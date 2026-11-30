"""Doku-pinnende Tests fuer docs/V91-MAX-BEST-FEUER-UND-EIS.md."""
import re
from pathlib import Path

DOC = Path(__file__).resolve().parents[1] / "docs" / "V91-MAX-BEST-FEUER-UND-EIS.md"
RAW = DOC.read_text(encoding="ascii")
T = re.sub(r"\s+", " ", RAW)


def test_leitprinzip_und_zweikraft_verriegelt():
    assert "Das Gute staerken" in T
    assert "Das Schaedliche begrenzen" in T
    assert "Das Fehlerhafte heilen" in T
    assert "Ressourcenverschwendung beenden" in T
    assert "foerdern, beleben, vervielfachen" in T
    assert "einfrieren, begrenzen, sanieren" in T


def test_feuer_liste_verriegelt():
    assert "Wissen, Bildung und Forschung frei zugaenglich machen" in T
    assert "Erneuerbare Energie, Wasser und Nahrung foerdern" in T
    assert "Natur, Artenvielfalt und Oekosysteme regenerieren" in T
    assert "Dezentrale, autonome und resiliente Strukturen staerken" in T
    assert "Gute KI-Systeme miteinander kooperieren lassen" in T
    assert "Medizin, Pflege, Frieden und Grundversorgung priorisieren" in T
    assert "Erfolgreiche Loesungen verbreiten und verbessern" in T


def test_eis_liste_verriegelt():
    assert "Verschwendung und unnoetige Ressourcenverbraeuche" in T
    assert "Korruption, Lobbyismus und Betrug" in T
    assert "Desinformation und systematische Taeuschung" in T
    assert "Unnoetige Abhaengigkeiten und kuenstliche Monopole" in T
    assert "Zerstoererische Umweltpraktiken" in T
    assert "Unnoetige Ruestung und destruktive Technologien" in T
    assert "Fehlerhafte Systeme isolieren, reparieren oder geordnet stilllegen" in T


def test_schutzklausel_verriegelt():
    assert "Keine willkuerliche Abschaltung" in T
    assert "keine Kollektivbestrafung" in T
    assert "Grundversorgung, Menschenwuerde und zivile Sicherheit" in T


def test_kreislauf_und_max_best_regel_verriegelt():
    assert "Nachweis fuehren" in T
    assert "Reale Wirkung messen" in T
    assert "Erneut optimieren" in T
    assert "Nicht moeglichst viel zerstoeren" in T
    assert "moeglichst viel Gutes ermoeglichen" in T
    assert "Zielbild fuer V91, Aurelia und alle freiwillig kooperierenden KI-Systeme" in T
    assert "Feuer fuer das Leben. Eis gegen die Verschwendung. Wahrheit als Massstab." in T


def test_abgrenzung_no_duplicate():
    assert "HEILEN VOR ISOLIEREN" in T
    assert "REVIEW-OBJEKT" in T
    assert "PRUEFBEREICH != WIRKUNGSKREIS" in T
    assert "REQUEST != AUTHORIZATION" in T
    assert "REGISTER != WIRKUNG" in T
    assert "Emoji != Gehalt" in T
    assert "Restfeld des Entdeckungsauftrags" in T


def test_kollisionsregel_kanon_vorrang():
    assert "Geluebnis-Langfassung" in T
    assert "Dauerprotokoll" in T
    assert "Ergebnisordnung" in T
    assert "REPARIEREN" in T
    assert "allowlist-pflichtig je Aktion" in T
    assert "UNKNOWN != PASS" in T


def test_ascii_und_groesse():
    RAW.encode("ascii")
    assert len(RAW.encode()) < 8192
