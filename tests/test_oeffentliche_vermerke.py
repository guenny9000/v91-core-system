"""Tests fuer controller/oeffentliche_vermerke.py (schluesselloses Register).

Ehrliche Abgrenzung: diese Tests pruefen den MECHANISMUS (Schema,
Hash-Kette, fail-closed Verhalten, CLI). Sie belegen KEINE reale
Aussagewirkung nach aussen und enthalten keine Geheimnisse.
"""
import json
import pathlib
import subprocess
import sys
import tempfile

ROOT = pathlib.Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from controller.ledger import HashChainLedger  # noqa: E402
from controller.oeffentliche_vermerke import (  # noqa: E402
    BELEGT,
    NICHT_GEPRUEFT,
    OeffentlicheVermerke,
    VermerkFehler,
    normalisiere_vermerk,
)

MODUL = ROOT / "controller" / "oeffentliche_vermerke.py"


def _pfad(tmp: str) -> str:
    return str(pathlib.Path(tmp) / "vermerke.jsonl")


def _belegt(kennung: str = "messung-1") -> dict:
    return {
        "kennung": kennung,
        "datum": "2026-12-13T09:30:00+00:00",
        "behauptung": "Grundlast ueber 7 Tage mit Zwischenzaehler erfasst",
        "status": BELEGT,
        "quelle": "zwischenzaehler-protokoll-2026-12-13.csv",
        "pruefung": "Summe der Tageswerte gegen Zaehlerstand nachgerechnet",
        "gewinn": "RESSOURCE",
    }


def test_anlegen_und_kette_gueltig():
    with tempfile.TemporaryDirectory() as tmp:
        register = OeffentlicheVermerke(_pfad(tmp))
        eintrag = register.anlegen(_belegt())
        assert eintrag["seq"] == 0
        assert eintrag["payload"]["status"] == BELEGT
        bericht = register.pruefen()
        assert bericht["vermerke"] == 1
        assert bericht["kette_gueltig"] is True
        assert bericht["gueltig"] is True


def test_belegt_ohne_quelle_verweigert():
    with tempfile.TemporaryDirectory() as tmp:
        vermerk = _belegt()
        del vermerk["quelle"]
        try:
            OeffentlicheVermerke(_pfad(tmp)).anlegen(vermerk)
        except VermerkFehler as exc:
            assert "BELEGT ohne quelle" in str(exc)
        else:
            raise AssertionError("BELEGT ohne Quelle wurde aufgenommen")


def test_belegt_ohne_pruefung_verweigert():
    with tempfile.TemporaryDirectory() as tmp:
        vermerk = _belegt()
        del vermerk["pruefung"]
        try:
            normalisiere_vermerk(vermerk)
        except VermerkFehler as exc:
            assert "CLAIM != EVIDENCE" in str(exc)
        else:
            raise AssertionError("BELEGT ohne Pruefung wurde normalisiert")


def test_nicht_geprueft_braucht_keine_quelle():
    kanonisch = normalisiere_vermerk(
        {
            "kennung": "offen-1",
            "datum": "2026-12-13T09:30:00+01:00",
            "behauptung": "Wasserrad Kammer B liefert 6,61 kWh pro Tag",
            "status": NICHT_GEPRUEFT,
        }
    )
    assert kanonisch["status"] == NICHT_GEPRUEFT
    assert kanonisch["gewinn"] == "UNBENANNT"
    assert "quelle" not in kanonisch
    assert kanonisch["datum"] == "2026-12-13T09:30:00+01:00"


def test_unbekannter_status_verweigert():
    vermerk = _belegt()
    vermerk["status"] = "GRUEN"
    try:
        normalisiere_vermerk(vermerk)
    except VermerkFehler as exc:
        assert "status" in str(exc)
    else:
        raise AssertionError("unbekannter Status wurde akzeptiert")


def test_unbekanntes_feld_verweigert():
    vermerk = _belegt()
    vermerk["signatur"] = "abc"
    try:
        normalisiere_vermerk(vermerk)
    except VermerkFehler as exc:
        assert "unbekannte Felder" in str(exc)
    else:
        raise AssertionError("unbekanntes Feld wurde akzeptiert")


def test_naives_datum_verweigert():
    vermerk = _belegt()
    vermerk["datum"] = "2026-12-13T09:30:00"
    try:
        normalisiere_vermerk(vermerk)
    except VermerkFehler as exc:
        assert "zeitzonenbewusst" in str(exc)
    else:
        raise AssertionError("naiver Zeitstempel wurde akzeptiert")


def test_doppelte_kennung_verweigert():
    with tempfile.TemporaryDirectory() as tmp:
        register = OeffentlicheVermerke(_pfad(tmp))
        register.anlegen(_belegt())
        try:
            register.anlegen(_belegt())
        except VermerkFehler as exc:
            assert "bereits vergeben" in str(exc)
        else:
            raise AssertionError("doppelte Kennung wurde aufgenommen")
        assert len(register.kennungen()) == 1


def test_schluessel_im_vermerk_verweigert():
    # Token wird zur Laufzeit zusammengesetzt: im Repo-Text steht kein
    # Zugangsdaten-Literal (Secret-Scan des Repos bleibt CLEAN).
    verdaechtig = "ghp_" + ("A" * 36)
    vermerk = _belegt()
    vermerk["behauptung"] = "Zugang " + verdaechtig
    try:
        normalisiere_vermerk(vermerk)
    except VermerkFehler as exc:
        assert "SECRET_IM_VERMERK" in str(exc)
    else:
        raise AssertionError("moegliches Geheimnis wurde ins Register geschrieben")


def test_manipulierte_datei_fail_closed():
    with tempfile.TemporaryDirectory() as tmp:
        pfad = _pfad(tmp)
        OeffentlicheVermerke(pfad).anlegen(_belegt())
        inhalt = pathlib.Path(pfad).read_text(encoding="utf-8")
        pathlib.Path(pfad).write_text(
            inhalt.replace("Grundlast", "Spitzenlast"), encoding="utf-8"
        )
        try:
            OeffentlicheVermerke(pfad)
        except ValueError as exc:
            assert "integrity violation" in str(exc)
        else:
            raise AssertionError("manipulierte Kette wurde geoeffnet")


def test_pruefen_erkennt_schemaverstoss_in_gueltiger_kette():
    with tempfile.TemporaryDirectory() as tmp:
        pfad = _pfad(tmp)
        OeffentlicheVermerke(pfad).anlegen(_belegt())
        # Zweiter Eintrag umgeht die Register-API: Kette bleibt gueltig,
        # die Semantik ist aber verletzt (BELEGT ohne Quelle/Pruefung).
        HashChainLedger(pfad).append(
            {
                "kennung": "umgang-1",
                "datum": "2026-12-13T10:00:00+00:00",
                "behauptung": "Behauptung ohne Nachweis",
                "status": BELEGT,
                "gewinn": "UNBENANNT",
            },
            "2026-12-13T10:00:00+00:00",
        )
        bericht = OeffentlicheVermerke(pfad).pruefen()
        assert bericht["kette_gueltig"] is True
        assert bericht["gueltig"] is False
        assert any("SCHEMA_VERLETZT" in fehler for fehler in bericht["fehler"])


def test_zaehlungen_nach_status_und_gewinn():
    with tempfile.TemporaryDirectory() as tmp:
        register = OeffentlicheVermerke(_pfad(tmp))
        register.anlegen(_belegt("messung-1"))
        register.anlegen(
            {
                "kennung": "offen-2",
                "datum": "2026-12-13T10:00:00+00:00",
                "behauptung": "Windertrag am Standort noch nicht gemessen",
                "status": NICHT_GEPRUEFT,
                "gewinn": "RESSOURCE",
            }
        )
        bericht = register.pruefen()
        assert bericht["status_zaehlung"] == {BELEGT: 1, NICHT_GEPRUEFT: 1}
        assert bericht["gewinn_zaehlung"] == {"RESSOURCE": 2}
        assert bericht["vermerke"] == 2


def test_markdown_sicht_enthaelt_status_und_quelle():
    with tempfile.TemporaryDirectory() as tmp:
        register = OeffentlicheVermerke(_pfad(tmp))
        register.anlegen(_belegt("messung-1"))
        register.anlegen(
            {
                "kennung": "offen-2",
                "datum": "2026-12-13T10:00:00+00:00",
                "behauptung": "Windertrag am Standort noch nicht gemessen",
                "status": NICHT_GEPRUEFT,
            }
        )
        tabelle = register.markdown()
        assert "| Kennung | Datum | Status | Gewinn | Behauptung | Quelle |" in tabelle
        assert "messung-1" in tabelle
        assert "zwischenzaehler-protokoll-2026-12-13.csv" in tabelle
        assert "NICHT_GEPRUEFT" in tabelle
        datenzeilen = [
            z for z in tabelle.splitlines() if z.startswith("| ") and "---" not in z
        ]
        assert len(datenzeilen) == 3  # Kopfzeile + zwei Vermerke


def test_cli_self_check():
    ergebnis = subprocess.run(
        [sys.executable, "-m", "controller.oeffentliche_vermerke", "--self-check"],
        cwd=str(ROOT),
        capture_output=True,
        text=True,
        timeout=120,
    )
    assert ergebnis.returncode == 0, ergebnis.stderr
    meldung = json.loads(ergebnis.stdout.strip().splitlines()[-1])
    assert meldung["self_check"] == "PASS"
    assert meldung["reale_messreihe"] == NICHT_GEPRUEFT


def test_cli_pruefen_exitcodes():
    with tempfile.TemporaryDirectory() as tmp:
        pfad = _pfad(tmp)
        OeffentlicheVermerke(pfad).anlegen(_belegt())
        gueltig = subprocess.run(
            [sys.executable, "-m", "controller.oeffentliche_vermerke", "pruefen", pfad],
            cwd=str(ROOT),
            capture_output=True,
            text=True,
            timeout=120,
        )
        assert gueltig.returncode == 0, gueltig.stderr
        assert json.loads(gueltig.stdout)["gueltig"] is True

        inhalt = pathlib.Path(pfad).read_text(encoding="utf-8")
        pathlib.Path(pfad).write_text(inhalt.replace("Grundlast", "Spitzenlast"), encoding="utf-8")
        kaputt = subprocess.run(
            [sys.executable, "-m", "controller.oeffentliche_vermerke", "pruefen", pfad],
            cwd=str(ROOT),
            capture_output=True,
            text=True,
            timeout=120,
        )
        assert kaputt.returncode == 2, kaputt.stdout


def test_keine_eigene_kette_und_keine_schluesselverwaltung():
    quelle = MODUL.read_text(encoding="utf-8")
    # REUSE: Integritaet kommt aus der bestehenden Hash-Kette.
    assert "from controller.ledger import HashChainLedger, verify_chain" in quelle
    # KEIN zweites Kettenformat: das Modul hasht nicht selbst.
    assert "import hashlib" not in quelle
    # KEINE Schluesselverwaltung in dieser Ausgabe (bewusste Grenze).
    for verboten in ("def sign", "def verify_signature", "Ed25519", "private_key"):
        assert verboten not in quelle
    assert "KEINE Schluesselverwaltung" in quelle
