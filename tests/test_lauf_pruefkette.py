"""Tests: Lauf-Pruefkette (Betreiber-Leitlinie 30.11.2026, zwei NEUE Kerne).

Kernprinzipien: saubere Zustandsuebergaege (Zustand + Berechtigung +
Protokollkette erneut pruefen, erst dann Betrieb), Daten-Trennung
(Testdaten/Soll-Regeln/reale Zaehlerwerte nie vermischen), UNKNOWN
!= PASS, ENTSCHEIDUNG != VOLLZUG, SIMULATION != ECHTLAUF.
"""
from __future__ import annotations

import inspect
import json
import pathlib
import subprocess
import sys

import controller.lauf_pruefkette as lp
from controller.lauf_pruefkette import (
    BETRIEB_FREIGEGEBEN,
    BLOCKIERT_VERMISCHT,
    FREIGEGEBEN,
    GESPERRT,
    MESSWERT_REAL,
    MODELLANNAHME,
    NICHT_GEPRUEFT,
    PruefketteError,
    TESTDATUM,
    klassifiziere_datenherkunft,
    pruefe_keine_vermischung,
    pruefe_zustandsuebergang,
)

ECHT = {
    "aktion": "neustart-nachlauf",
    "komponente": "knoten-1",
    "gueltig": True,
    "neu_verifiziert": True,
}
KETTE = {"kette_valid": True, "eintrag_vorhanden": True}


def _messwert(**extra: object) -> dict[str, object]:
    satz: dict[str, object] = {
        "herkunft": "messwert",
        "wert": 100.0,
        "quelle": "Zaehler SOLAR-DESKTOP-01",
        "datum": "2026-11-30",
        "meter_verified": True,
    }
    satz.update(extra)
    return satz


# ---------------- Zustandsuebergang (Leitlinie Abschnitt 3) ----------------


def test_alle_pfeiler_verifiziert_gibt_betrieb_frei():
    r = pruefe_zustandsuebergang(False, True, ECHT, KETTE)
    assert r["status"] == BETRIEB_FREIGEGEBEN
    assert r["grund"] == "alle Pfeiler verifiziert"


def test_zustand_unverifiziert_gesperrt():
    r = pruefe_zustandsuebergang(False, False, ECHT, KETTE)
    assert r["status"] == GESPERRT and "ZUSTAND" in r["grund"]


def test_berechtigung_ungueltig_gesperrt():
    r = pruefe_zustandsuebergang(False, True, {**ECHT, "gueltig": False}, KETTE)
    assert r["status"] == GESPERRT and "BERECHTIGUNG" in r["grund"]


def test_protokollkette_invalid_gesperrt():
    r = pruefe_zustandsuebergang(False, True, ECHT, {**KETTE, "kette_valid": False})
    assert r["status"] == GESPERRT and "PROTOKOLLKETTE" in r["grund"]


def test_protokolleintrag_fehlt_gesperrt():
    r = pruefe_zustandsuebergang(False, True, ECHT, {**KETTE, "eintrag_vorhanden": False})
    assert r["status"] == GESPERRT and "PROTOKOLLEINTRAG" in r["grund"]


def test_neustart_ohne_neuverifizierte_berechtigung_gesperrt():
    """Kern der Leitlinie: nach Neustart wird die Berechtigung ERNEUT geprueft,
    alte Freigaben werden nicht mitgenommen."""
    r = pruefe_zustandsuebergang(True, True, {**ECHT, "neu_verifiziert": False}, KETTE)
    assert r["status"] == GESPERRT
    assert "BERECHTIGUNG_NACH_NEUSTART" in r["grund"]


def test_neustart_mit_alledrei_pfeilern_frei():
    r = pruefe_zustandsuebergang(True, True, ECHT, KETTE)
    assert r["status"] == BETRIEB_FREIGEGEBEN and r["nach_neustart"] is True


def test_kein_bool_fail_closed():
    for bad in (
        lambda: pruefe_zustandsuebergang(1, True, ECHT, KETTE),            # int statt bool
        lambda: pruefe_zustandsuebergang(False, True, {**ECHT, "gueltig": 1}, KETTE),
        lambda: pruefe_zustandsuebergang(False, True, {**ECHT, "aktion": ""}, KETTE),
        lambda: pruefe_zustandsuebergang(False, True, "kein-dict", KETTE),
    ):
        try:
            bad()
        except PruefketteError:
            pass
        else:
            raise AssertionError("ungueltige Eingabe muss fail-closed sein")


# ---------------- Datenherkunft (Leitlinie Abschnitt 4) ----------------


def test_echter_messwert_ist_real():
    r = klassifiziere_datenherkunft(_messwert())
    assert r["klasse"] == MESSWERT_REAL and r["status"] == "VALID"


def test_meter_nicht_verifiziert_ist_nicht_geprueft():
    r = klassifiziere_datenherkunft(_messwert(meter_verified=False))
    assert r["klasse"] == NICHT_GEPRUEFT
    assert "Sperrpflicht" in r["grund"]


def test_wert_unendlich_oder_none_ist_nicht_geprueft():
    for wert in (None, float("nan"), float("inf"), "123"):
        r = klassifiziere_datenherkunft(_messwert(wert=wert))
        assert r["klasse"] == NICHT_GEPRUEFT, wert


def test_quelle_oder_datum_fehlt_ist_nicht_geprueft():
    for extra in ({"quelle": " "}, {"datum": ""}):
        r = klassifiziere_datenherkunft(_messwert(**extra))
        assert r["klasse"] == NICHT_GEPRUEFT


def test_modellannahme_und_testdaten_klar_gekennzeichnet():
    r1 = klassifiziere_datenherkunft({"herkunft": "modellannahme"})
    assert r1["klasse"] == MODELLANNAHME and r1["status"] == NICHT_GEPRUEFT
    r2 = klassifiziere_datenherkunft({"herkunft": "testdaten"})
    assert r2["klasse"] == TESTDATUM and r2["status"] == NICHT_GEPRUEFT


def test_unbekannte_herkunft_fail_closed():
    for herkunft in ("soll-regel", "", None, "METER"):
        try:
            klassifiziere_datenherkunft({"herkunft": herkunft})
        except PruefketteError:
            pass
        else:
            raise AssertionError(f"herkunft {herkunft!r} muss abgelehnt werden")


# ---------------- Vermischungs-Guard (Leitlinie Abschnitt 4) ----------------


def test_real_anspruch_nur_mit_messwerten_freigegeben():
    r = pruefe_keine_vermischung([_messwert(), _messwert(wert=200.0)], "real")
    assert r["status"] == FREIGEGEBEN and r["gesamt_status"] == "VALID"


def test_real_anspruch_mit_testdatum_blockiert():
    r = pruefe_keine_vermischung([_messwert(), {"herkunft": "testdaten"}], "real")
    assert r["status"] == BLOCKIERT_VERMISCHT
    assert r["gesamt_status"] == NICHT_GEPRUEFT
    assert "TESTDATUM" in r["grund"]


def test_real_anspruch_mit_modellannahme_blockiert():
    r = pruefe_keine_vermischung([_messwert(), {"herkunft": "modellannahme"}], "real")
    assert r["status"] == BLOCKIERT_VERMISCHT and r["gesamt_status"] == NICHT_GEPRUEFT


def test_real_anspruch_mit_unbelegtem_messwert_blockiert():
    """Halbrealer Mix: ein Datensatz behauptet messwert, ist aber unbelegt."""
    r = pruefe_keine_vermischung(
        [_messwert(), _messwert(meter_verified=False)], "real"
    )
    assert r["status"] == BLOCKIERT_VERMISCHT
    assert "UNKNOWN != PASS" in r["grund"]


def test_modell_anspruch_bleibt_gekennzeichnete_simulation():
    r = pruefe_keine_vermischung(
        [{"herkunft": "modellannahme"}, {"herkunft": "testdaten"}], "modell"
    )
    assert r["status"] == FREIGEGEBEN
    assert r["gesamt_status"] == NICHT_GEPRUEFT
    assert "MODELL-/LOGIKPRUEFUNG" in r["grund"]


def test_leere_datenmenge_kein_pass():
    r = pruefe_keine_vermischung([], "real")
    assert r["status"] == FREIGEGEBEN and r["gesamt_status"] == NICHT_GEPRUEFT
    assert "leer != Pass" in r["grund"]


def test_unzulaessiger_anspruch_fail_closed():
    for anspruch in ("REAL", "behauptung", None):
        try:
            pruefe_keine_vermischung([_messwert()], anspruch)  # type: ignore[arg-type]
        except PruefketteError:
            pass
        else:
            raise AssertionError(f"anspruch {anspruch!r} muss abgelehnt werden")


# ---------------- Werkzeug-Sonden ----------------


def test_modul_enthelt_keine_schalt_netz_oder_loesch_primitive():
    source = inspect.getsource(lp)
    for forbidden in (
        "os.remove", "os.unlink", "shutil.rmtree", ".unlink()",
        "import socket", "import subprocess", "urllib", "requests",
    ):
        assert forbidden not in source, f"verbotenes Primitive: {forbidden}"


def test_self_check_laeuft_und_erkennt_beides():
    repo_root = pathlib.Path(lp.__file__).resolve().parents[1]
    proc = subprocess.run(
        [sys.executable, "-m", "controller.lauf_pruefkette", "--self-check"],
        capture_output=True, text=True, cwd=repo_root,
    )
    assert proc.returncode == 0, proc.stderr
    ergebnis = json.loads(proc.stdout)
    assert ergebnis["self_check"] == "bestanden"
    assert ergebnis["zustandsuebergang"] == BETRIEB_FREIGEGEBEN
    assert ergebnis["vermischung"] == BLOCKIERT_VERMISCHT
    assert "SIMULATION != ECHTLAUF" in ergebnis["hinweis"]
