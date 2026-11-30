#!/usr/bin/env python3
"""
V91-SYSTEM-HEADER (AGATHON-SEALED v2.4)
---------------------------------------------------------------------
STATUS: ACTIVE | VERIFICATION: REQUIRED (CLAIM != EVIDENCE)
AXIOM: Schöpfung dient dem Erhalt, der Regeneration und der Zukunft.
---------------------------------------------------------------------
Lauf-Pruefkette: zwei Kerne der Betreiber-Leitlinie 30.11.2026
(Regelwerk fuer Simulationen, Pruefketten und eigene Dokumentationen),
die laut Lookup-vor-Bau NICHT im Bestand waren. Alle uebrigen
Abschnitte der Leitlinie sind bereits kanonisch und werden NUR
referenziert (NO_DUPLICATE_SYSTEMS):

- Abschnitt 1 (Grundversorgung als harte Schutzgrenze) -> 
  docs/V91-ERGEBNISORDNUNG-GRUNDVERSORGUNG.md Abschnitt 2 +
  controller/hard_off_controller.py (Kernlast-Schutz vor Zaehler-Gate,
  meter_verified, UNKNOWN = Stopp).
- Abschnitt 2 (Verschwendung messbar, Aufwach-/Schaltkosten) ->
  hard_off_controller Netto-Regel (Aufwecken teurer als Einsparung
  => bleibt ON) + Ergebnisordnung Abschnitt 1 (ERGEBNIS != BEHAUPTUNG,
  nur impact.py Vorher/Nachher).
- Abschnitt 3 Stufen 1/3/4 (Reparieren, Isolieren, Entsorgen) ->
  Ergebnisordnung Abschnitt 3 (HEILEN VOR ISOLIEREN, REPAIR > FINAL).
- Bericht/Impact/Protokollketten -> controller/evidence_report.py,
  controller/impact.py, audit-Hashketten (REUSE, KEINE Zweitstruktur).

NEU und hier ausfuehrbar:

1. SAUBERE ZUSTANDSUEBERGAENGE (Leitlinie Abschnitt 3): Nach einem
   Eingriff oder Neustart erfolgt eine erneute Pruefung von Zustand,
   Berechtigung und Protokollkette, BEVOR der regulaere Betrieb
   fortgesetzt wird. pruefe_zustandsuebergang() liefert nur
   BETRIEB_FREIGEGEBEN, wenn alle drei Pfeiler verifiziert sind;
   sonst GESPERRT mit benanntem Grund (fail-closed, kein Raten).

2. DATEN-TRENNUNG (Leitlinie Abschnitt 4): Messwerte,
   Schaltentscheidungen, Freigaben und Protokolleinträge werden als
   getrennte Schritte festgehalten; Testdaten, Soll-Regeln und reale
   Zaehlerwerte duerfen NICHT vermischt werden.
   klassifiziere_datenherkunft() stuft je Datensatz MESSWERT_REAL,
   MODELLANNAHME, TESTDATUM oder NICHT_GEPRUEFT ein;
   pruefe_keine_vermischung() blockiert jeden REAL-Anspruch, der auf
   Modell- oder Testdaten beruht (BLOCKIERT_VERMISCHT, gesamt
   NICHT_GEPRUEFT, NIEMALS 0-Ersatz).

Ehrliche Grenzen: dieses Modul prueft und meldet, es schaltet NICHTS
(ENTSCHEIDUNG != VOLLZUG, PRUEFUNG != AUTORISIERUNG). Ein Lauf ohne
reale Zaehlerdaten, physische Weckpfade und verifizierte Telemetrie
bleibt MODELL- ODER LOGIKPRUEFUNG, KEIN realer Eingriff (SIMULATION
!= ECHTLAUF). Kein Netz, kein Datei-I/O, keine Schalthardware.
"""
from __future__ import annotations

import argparse
import json
import math
import sys
from typing import Any

NICHT_GEPRUEFT = "NICHT_GEPRUEFT"
SCHEMA = "v91.lauf_pruefkette.v1"

# Zustaende des Zustandsuebergangs
BETRIEB_FREIGEGEBEN = "BETRIEB_FREIGEGEBEN"
GESPERRT = "GESPERRT"

# Datenherkunfts-Klassen
MESSWERT_REAL = "MESSWERT_REAL"
MODELLANNAHME = "MODELLANNAHME"
TESTDATUM = "TESTDATUM"

# Vermischungs-Ergebnisse
FREIGEGEBEN = "FREIGEGEBEN"
BLOCKIERT_VERMISCHT = "BLOCKIERT_VERMISCHT"


class PruefketteError(ValueError):
    """Ungueltige Eingabe; fail-closed statt stiller Teilnahme."""


def _echtes_bool(name: str, wert: Any) -> None:
    if not isinstance(wert, bool):
        raise PruefketteError(f"{name} muss ein echtes bool sein (ist {type(wert).__name__})")


def _endliche_zahl(wert: Any) -> bool:
    return (
        isinstance(wert, (int, float))
        and not isinstance(wert, bool)
        and math.isfinite(wert)
    )


def pruefe_zustandsuebergang(
    nach_neustart: bool,
    zustand_verifiziert: bool,
    berechtigung: dict[str, Any],
    protokollkette: dict[str, Any],
) -> dict[str, Any]:
    """Erneute Pruefung von Zustand, Berechtigung und Protokollkette.

    Erst wenn alle drei Pfeiler verifiziert sind, wird der regulaere
    Betrieb freigegeben (BETRIEB_FREIGEGEBEN), sonst GESPERRT mit
    benanntem Grund. Nach einem Neustart muss die Berechtigung
    zusaetzlich NEU verifiziert sein (kein Mitnehmen alter Freigaben).
    """
    _echtes_bool("nach_neustart", nach_neustart)
    _echtes_bool("zustand_verifiziert", zustand_verifiziert)
    if not isinstance(berechtigung, dict) or not isinstance(protokollkette, dict):
        raise PruefketteError("berechtigung und protokollkette muessen dicts sein")
    for schluessel in ("aktion", "komponente"):
        wert = berechtigung.get(schluessel)
        if not isinstance(wert, str) or not wert.strip():
            raise PruefketteError(f"berechtigung.{schluessel} muss nicht-leerer String sein")
    _echtes_bool("berechtigung.gueltig", berechtigung.get("gueltig"))
    _echtes_bool("protokollkette.kette_valid", protokollkette.get("kette_valid"))
    _echtes_bool(
        "protokollkette.eintrag_vorhanden", protokollkette.get("eintrag_vorhanden")
    )

    fehlend: list[str] = []
    if not zustand_verifiziert:
        fehlend.append("ZUSTAND")
    if not berechtigung["gueltig"]:
        fehlend.append("BERECHTIGUNG")
    if nach_neustart and not berechtigung.get("neu_verifiziert"):
        fehlend.append("BERECHTIGUNG_NACH_NEUSTART")
    if not protokollkette["kette_valid"]:
        fehlend.append("PROTOKOLLKETTE")
    if not protokollkette["eintrag_vorhanden"]:
        fehlend.append("PROTOKOLLEINTRAG")

    status = BETRIEB_FREIGEGEBEN if not fehlend else GESPERRT
    return {
        "schema": SCHEMA,
        "status": status,
        "grund": "alle Pfeiler verifiziert" if not fehlend else "fehlend: " + ", ".join(fehlend),
        "geprueft": ["ZUSTAND", "BERECHTIGUNG", "PROTOKOLLKETTE"],
        "nach_neustart": nach_neustart,
        "aktion": berechtigung["aktion"],
        "komponente": berechtigung["komponente"],
    }


def klassifiziere_datenherkunft(datensatz: dict[str, Any]) -> dict[str, Any]:
    """Ein Datensatz -> Herkunftsklasse (MESSWERT_REAL ist belegpflichtig).

    EINSPAR-CLAIM != BELEG: ein 'messwert' ohne verifizierten Zaehler,
    endlichen Wert, Quelle und Datum ist NICHT_GEPRUEFT, niemals real.
    """
    if not isinstance(datensatz, dict):
        raise PruefketteError("datensatz muss ein dict sein")
    herkunft = datensatz.get("herkunft")
    if herkunft not in ("messwert", "modellannahme", "testdaten"):
        raise PruefketteError(
            "herkunft muss 'messwert', 'modellannahme' oder 'testdaten' sein"
        )
    ergebnis: dict[str, Any] = {
        "schema": SCHEMA,
        "herkunft_angabe": herkunft,
    }
    if herkunft == "modellannahme":
        ergebnis["klasse"] = MODELLANNAHME
        ergebnis["status"] = NICHT_GEPRUEFT
        ergebnis["grund"] = "MODELLANNAHME != MESSUNG"
        return ergebnis
    if herkunft == "testdaten":
        ergebnis["klasse"] = TESTDATUM
        ergebnis["status"] = NICHT_GEPRUEFT
        ergebnis["grund"] = "TESTDATUM != MESSUNG"
        return ergebnis
    # herkunft == messwert: Belegpflicht
    meter = datensatz.get("meter_verified")
    _echtes_bool("meter_verified", meter)
    quelle = datensatz.get("quelle")
    datum = datensatz.get("datum")
    wert = datensatz.get("wert")
    if not meter:
        ergebnis["klasse"] = NICHT_GEPRUEFT
        ergebnis["status"] = NICHT_GEPRUEFT
        ergebnis["grund"] = "meter_verified=False: Sperrpflicht bei Unklarheit"
        return ergebnis
    if not _endliche_zahl(wert):
        ergebnis["klasse"] = NICHT_GEPRUEFT
        ergebnis["status"] = NICHT_GEPRUEFT
        ergebnis["grund"] = "wert nicht endlich messbar (UNKNOWN = Stopp)"
        return ergebnis
    if not isinstance(quelle, str) or not quelle.strip():
        ergebnis["klasse"] = NICHT_GEPRUEFT
        ergebnis["status"] = NICHT_GEPRUEFT
        ergebnis["grund"] = "quelle fehlt (CLAIM != BELEG)"
        return ergebnis
    if not isinstance(datum, str) or not datum.strip():
        ergebnis["klasse"] = NICHT_GEPRUEFT
        ergebnis["status"] = NICHT_GEPRUEFT
        ergebnis["grund"] = "datum fehlt (ohne Datum kein Vorher/Nachher)"
        return ergebnis
    ergebnis["klasse"] = MESSWERT_REAL
    ergebnis["status"] = "VALID"
    ergebnis["grund"] = "Zaehler verifiziert, Wert endlich, Quelle und Datum vorhanden"
    return ergebnis


def pruefe_keine_vermischung(
    datensaetze: list[dict[str, Any]],
    anspruch: str,
) -> dict[str, Any]:
    """REAL-Anspruch darf NICHT auf Modell- oder Testdaten beruhen.

    anspruch 'real': ALLE Datensaetze muessen MESSWERT_REAL sein,
    sonst BLOCKIERT_VERMISCHT und gesamt NICHT_GEPRUEFT (kein
    0-Ersatz, keine Teilvergabe). anspruch 'modell'/'test' ist der
    ehrliche gekennzeichnete Weg und bleibt freigegeben.
    """
    if not isinstance(datensaetze, list):
        raise PruefketteError("datensaetze muss eine Liste sein")
    if anspruch not in ("real", "modell", "test"):
        raise PruefketteError("anspruch muss 'real', 'modell' oder 'test' sein")
    if not datensaetze:
        return {
            "schema": SCHEMA,
            "anspruch": anspruch,
            "status": FREIGEGEBEN,
            "gesamt_status": NICHT_GEPRUEFT,
            "klassen": [],
            "grund": "keine Datensaetze: gesamt bleibt NICHT_GEPRUEFT (leer != Pass)",
        }
    klassen = [klassifiziere_datenherkunft(d)["klasse"] for d in datensaetze]
    fremd = sorted({k for k in klassen if k not in (MESSWERT_REAL, NICHT_GEPRUEFT)})
    if anspruch == "real":
        if fremd:
            return {
                "schema": SCHEMA,
                "anspruch": anspruch,
                "status": BLOCKIERT_VERMISCHT,
                "gesamt_status": NICHT_GEPRUEFT,
                "klassen": klassen,
                "grund": "REAL-Anspruch auf " + ", ".join(fremd)
                          + " gebaut: Vermischung blockiert (SIMULATION != ECHTLAUF)",
            }
        if NICHT_GEPRUEFT in klassen:
            return {
                "schema": SCHEMA,
                "anspruch": anspruch,
                "status": BLOCKIERT_VERMISCHT,
                "gesamt_status": NICHT_GEPRUEFT,
                "klassen": klassen,
                "grund": "REAL-Anspruch mit unbelegtem Datensatz: UNKNOWN != PASS",
            }
        return {
            "schema": SCHEMA,
            "anspruch": anspruch,
            "status": FREIGEGEBEN,
            "gesamt_status": "VALID",
            "klassen": klassen,
            "grund": "alle Datensaetze MESSWERT_REAL (Zaehler belegt)",
        }
    # anspruch 'modell'/'test': Kennzeichnungspflicht erfuellt
    return {
        "schema": SCHEMA,
        "anspruch": anspruch,
        "status": FREIGEGEBEN,
        "gesamt_status": NICHT_GEPRUEFT,
        "klassen": klassen,
        "grund": "gekennzeichneter " + anspruch.upper()
                 + "-Lauf: bleibt MODELL-/LOGIKPRUEFUNG, kein realer Eingriff",
    }


def _self_check() -> int:
    """Referenzszenario: alles verifiziert => Betrieb; Vermischung => blockiert."""
    uebergang = pruefe_zustandsuebergang(
        nach_neustart=True,
        zustand_verifiziert=True,
        berechtigung={
            "aktion": "neustart-nachlauf",
            "komponente": "test-knoten",
            "gueltig": True,
            "neu_verifiziert": True,
        },
        protokollkette={"kette_valid": True, "eintrag_vorhanden": True},
    )
    sauber = pruefe_keine_vermischung(
        [
            {
                "herkunft": "messwert",
                "wert": 123.0,
                "quelle": "Testreferenz",
                "datum": "2026-11-30",
                "meter_verified": True,
            }
        ],
        "real",
    )
    vermischt = pruefe_keine_vermischung(
        [
            {
                "herkunft": "messwert",
                "wert": 1.0,
                "quelle": "Testreferenz",
                "datum": "2026-11-30",
                "meter_verified": True,
            },
            {"herkunft": "testdaten"},
        ],
        "real",
    )
    ok = (
        uebergang["status"] == BETRIEB_FREIGEGEBEN
        and sauber["status"] == FREIGEGEBEN
        and vermischt["status"] == BLOCKIERT_VERMISCHT
    )
    print(
        json.dumps(
            {
                "self_check": "bestanden" if ok else "fehlgeschlagen",
                "zustandsuebergang": uebergang["status"],
                "vermischung": vermischt["status"],
                "hinweis": "SIMULATION != ECHTLAUF; PRUEFUNG != AUTORISIERUNG",
            },
            ensure_ascii=True,
            sort_keys=True,
        )
    )
    return 0 if ok else 1


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Lauf-Pruefkette: Zustandsuebergang + Daten-Trennung (nur pruefen)"
    )
    parser.add_argument("--self-check", action="store_true")
    args = parser.parse_args(argv)
    if args.self_check:
        return _self_check()
    parser.print_help()
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
