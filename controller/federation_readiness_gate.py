#!/usr/bin/env python3
"""
V91-SYSTEM-HEADER (AGATHON-SEALED v2.4)
---------------------------------------------------------------------
STATUS: ACTIVE | VERIFICATION: REQUIRED (CLAIM != EVIDENCE)
AXIOM: Schöpfung dient dem Erhalt, der Regeneration und der Zukunft.
---------------------------------------------------------------------
Federation-Readiness-Gate (Issue #103 / V91_Agathon #24).

Koppelt das Dienst-Inventar (controller/dienst_inventar.py, PR #693)
als Fail-Closed-Gate vor den externen Mehrknoten-UDP-Betrieb
(controller/federation_transport.py, Issue #103 Phase 2). Ein Node
darf den UDP-Peer-Transport nur dann nach aussen freischalten, wenn
der ss-Snapshot-Bericht nachweislich KEINE unerwarteten externen
Bindungen zeigt und der Foederations-Port als einzige externe
Bindung mit bekanntem Prozess offen ist.

Fail-closed-Regeln (UNKNOWN != PASS, DETECTION != AUTHORIZATION):
- GATE != MESSUNG: das Gate bewertet NUR einen gelieferten Bericht;
  es ruft selbst KEIN ss auf und beobachtet nichts.
- NICHT_ERHOBEN: ohne Snapshot-Bericht gibt es KEIN stilles PASS.
- UNGUELTIGE_ZEILE > 0: Messfehler blockieren (fail-closed).
- PROZESS_UNKNOWN am Foederations-Port: blockiert.
- Externe Bindung auf anderem Port als dem Foederations-Port: blockiert.
- Fehlende externe Bindung am Foederations-Port: NICHT_BEREIT
  (fuer den reinen Loopback-Betrieb ist das Gate nicht noetig).
- Berichte mit falschem Schema werden abgelehnt, nie gerettet.

Ehrliche Grenzen:
- SNAPSHOT != UEBERWACHUNG: eine Momentaufnahme belegt keine
  dauerhafte Bindungslage; das Gate ist EIN Pruefargument vor dem
  Start, keine Dauerkontrolle.
- GATE_BEREIT != BETRIEB: BEREIT ist eine Vorbedingung, KEIN
  Startbefehl; reale Freischaltung bleibt Betreiber-autorisiert
  je Aktion (FREIGABE != BERECHTIGUNG bleibt unberuehrt).
- KEINE_MASSNAHMEN: das Gate loescht, beendet und aendert NICHTS
  (ISOLATE_NOT_DESTROY).
- UNIX-Sockets bleiben PROTOKOLL_NICHT_BEWERTET (ehrlich ausgewiesen).

REUSE: bewertet NUR das Berichtschema v91.dienst_inventar.v1;
kein zweiter Socket-Parser, keine zweite Policy-Engine
(NO_DUPLICATE_SYSTEMS).
"""
from __future__ import annotations

import argparse
import datetime
import json
import sys

try:
    from dienst_inventar import (  # noqa: E402
        PROZESS_UNKNOWN,
        UNGUELTIG,
        PROTOKOLL_NICHT_BEWERTET,
    )
except ImportError:  # pragma: no cover - Paketkontext (controller.federation_readiness_gate)
    from controller.dienst_inventar import (
        PROZESS_UNKNOWN,
        UNGUELTIG,
        PROTOKOLL_NICHT_BEWERTET,
    )

SCHEMA = "v91.dienst_inventar.v1"
GATE_SCHEMA = "v91.federation_readiness_gate.v1"


class FederationReadinessError(Exception):
    """Eingabe- oder Schema-Fehler (fail-closed)."""


def bewerte_readiness(bericht: dict, foederations_port: int) -> dict:
    """Bewertet EINEN Dienst-Inventar-Bericht. GATE != MESSUNG."""
    if not isinstance(bericht, dict):
        raise FederationReadinessError("EINGABE_KEIN_BERICHT")
    if bericht.get("schema") != SCHEMA:
        raise FederationReadinessError("SCHEMA_UNBEKANNT")
    if not isinstance(foederations_port, int) or isinstance(foederations_port, bool):
        raise FederationReadinessError("PORT_UNGUELTIG")
    if not 0 <= foederations_port <= 65535:
        raise FederationReadinessError("PORT_UNGUELTIG")

    blockierungen = []
    hinweise = []

    if bericht.get("status") != "ERHOBEN":
        blockierungen.append("NICHT_ERHOBEN")

    if int(bericht.get("anzahl_ungueltige_zeilen", 0) or 0) > 0:
        blockierungen.append(UNGUELTIG)

    foederations_extern_gefunden = False
    for eintrag in bericht.get("eintraege", []) or []:
        if eintrag.get("bindung") != "EXTERN":
            continue
        port = eintrag.get("port")
        if port == foederations_port:
            foederations_extern_gefunden = True
            if PROZESS_UNKNOWN in (eintrag.get("befunde") or []):
                blockierungen.append("PROZESS_UNKNOWN_AM_FOEDERATIONSPORT")
        else:
            blockierungen.append(
                "UNERWARTETE_EXTERN_BINDUNG:%s" % port
            )

    if not foederations_extern_gefunden and "NICHT_ERHOBEN" not in blockierungen:
        blockierungen.append("FOEDERATIONSPORT_NICHT_EXTERN_GEBUNDEN")

    if int(bericht.get("anzahl_unix_zeilen_nicht_bewertet", 0) or 0) > 0:
        hinweise.append(PROTOKOLL_NICHT_BEWERTET)

    bereit = not blockierungen
    return {
        "schema": GATE_SCHEMA,
        "status": "BEREIT" if bereit else "NICHT_BEREIT",
        "foederations_port": foederations_port,
        "blockierungen": sorted(set(blockierungen)),
        "hinweise": sorted(set(hinweise)),
        "grenzen": [
            "GATE != MESSUNG",
            "SNAPSHOT != UEBERWACHUNG",
            "GATE_BEREIT != BETRIEB",
            "KEINE_MASSNAHMEN_ISOLATE_NOT_DESTROY",
        ],
    }



def bewerte_preflight_readiness(bericht: dict, foederations_port: int) -> dict:
    """Preflight vor dem Socket-Bind: Zielport darf noch NICHT offen sein.

    Anders als bewerte_readiness() prueft diese Variante den Zustand
    VOR dem Start des UDP-Listeners. Sie blockiert jeden unerwarteten
    externen Port, ungueltige/fehlende Snapshots und unbekannte Prozesse
    am Zielport. Das Fehlen des Zielports ist hier erwartbar, weil der
    Listener erst NACH erfolgreichem Preflight gebunden wird.

    PREFLIGHT != POST_BIND_VERIFY: Nach dem Bind muss der Betreiber
    einen neuen ss-Snapshot erfassen und separat pruefen.
    """
    if not isinstance(bericht, dict):
        raise FederationReadinessError("EINGABE_KEIN_BERICHT")
    if bericht.get("schema") != SCHEMA:
        raise FederationReadinessError("SCHEMA_UNBEKANNT")
    if not isinstance(foederations_port, int) or isinstance(foederations_port, bool):
        raise FederationReadinessError("PORT_UNGUELTIG")
    if not 1 <= foederations_port <= 65535:
        raise FederationReadinessError("PORT_UNGUELTIG")

    blockierungen = []
    hinweise = []
    if bericht.get("status") != "ERHOBEN":
        blockierungen.append("NICHT_ERHOBEN")

    zeitstempel = bericht.get("zeitstempel")
    try:
        gemessen = datetime.datetime.fromisoformat(
            zeitstempel.replace("Z", "+00:00"))
        jetzt = datetime.datetime.now(datetime.timezone.utc)
        alter = (jetzt - gemessen).total_seconds()
        if gemessen.tzinfo is None or alter < -5 or alter > 60:
            blockierungen.append("SNAPSHOT_VERALTET_ODER_UNGUELTIG")
    except (AttributeError, TypeError, ValueError):
        blockierungen.append("SNAPSHOT_VERALTET_ODER_UNGUELTIG")

    try:
        ungueltige = int(bericht.get("anzahl_ungueltige_zeilen", 0) or 0)
        unix_zeilen = int(bericht.get("anzahl_unix_zeilen_nicht_bewertet", 0) or 0)
    except (TypeError, ValueError):
        raise FederationReadinessError("MESSFEHLER_ZAEHLER_UNGUELTIG")
    if ungueltige < 0 or unix_zeilen < 0:
        raise FederationReadinessError("MESSFEHLER_ZAEHLER_UNGUELTIG")
    if ungueltige:
        blockierungen.append(UNGUELTIG)

    eintraege = bericht.get("eintraege")
    if not isinstance(eintraege, list):
        raise FederationReadinessError("EINTRAEGE_UNGUELTIG")
    for eintrag in eintraege:
        if not isinstance(eintrag, dict):
            raise FederationReadinessError("EINTRAG_UNGUELTIG")
        if eintrag.get("bindung") != "EXTERN":
            continue
        port = eintrag.get("port")
        if type(port) is not int or not 1 <= port <= 65535:
            blockierungen.append("EXTERNER_PORT_UNBEKANNT")
            continue
        if port != foederations_port:
            blockierungen.append("UNERWARTETE_EXTERN_BINDUNG:%s" % port)
        else:
            blockierungen.append("FOEDERATIONSPORT_BEREITS_BELEGT")
            if PROZESS_UNKNOWN in (eintrag.get("befunde") or []):
                blockierungen.append("PROZESS_UNKNOWN_AM_FOEDERATIONSPORT")

    if unix_zeilen:
        hinweise.append(PROTOKOLL_NICHT_BEWERTET)
    bereit = not blockierungen
    return {
        "schema": GATE_SCHEMA,
        "status": "BEREIT" if bereit else "NICHT_BEREIT",
        "phase": "PREFLIGHT_VOR_BIND",
        "foederations_port": foederations_port,
        "blockierungen": sorted(set(blockierungen)),
        "hinweise": sorted(set(hinweise)),
        "grenzen": [
            "PREFLIGHT != POST_BIND_VERIFY",
            "SNAPSHOT != UEBERWACHUNG",
            "GATE_BEREIT != BETRIEB",
            "KEINE_MASSNAHMEN_ISOLATE_NOT_DESTROY",
        ],
    }


def _main(argv=None) -> int:
    parser = argparse.ArgumentParser(
        description="Fail-Closed-Gate: Dienst-Inventar-Bericht -> Federation-Readiness"
    )
    parser.add_argument("--bericht-datei", required=True)
    parser.add_argument("--foederations-port", type=int, required=True)
    args = parser.parse_args(argv)
    try:
        with open(args.bericht_datei, "r", encoding="utf-8") as handle:
            bericht = json.load(handle)
    except (OSError, json.JSONDecodeError) as fehler:
        print("EINGABEFEHLER: %s" % fehler)
        return 2
    try:
        ergebnis = bewerte_readiness(bericht, args.foederations_port)
    except FederationReadinessError as fehler:
        print("EINGABEFEHLER: %s" % fehler)
        return 2
    print(json.dumps(ergebnis, sort_keys=True))
    return 0 if ergebnis["status"] == "BEREIT" else 1


if __name__ == "__main__":
    sys.exit(_main())
