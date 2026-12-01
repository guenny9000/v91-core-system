#!/usr/bin/env python3
"""
V91-SYSTEM-HEADER (AGATHON-SEALED v2.4)
---------------------------------------------------------------------
STATUS: ACTIVE | VERIFICATION: REQUIRED (CLAIM != EVIDENCE)
AXIOM: Schöpfung dient dem Erhalt, der Regeneration und der Zukunft.
---------------------------------------------------------------------
Dienst-Inventar je Node (Issue #276, Faehigkeit 1: Bestandsaufnahme
exponierter Dienste und Bindungen). Zweiter Baustein neben
controller/legacy_inventar.py (Dateien) und controller/dependency_audit.py
(Imports); NO_DUPLICATE: kein drittes Inventar-System.

Das Modul parst EINEN vom Aufrufer gelieferten Socket-Snapshot im
Format von `ss -H -ltnup` (Text, injiziert; KEIN Subprocess, kein
Netz, keine Socket-Systemaufrufe im Modulkern). Es bewertet NUR
Bindungsarten: LOOPBACK (127.0.0.0/8, ::1) vs EXTERN (0.0.0.0, ::,
nicht-loopback-Adressen) und fuehrt Befunde, nie stille Freigaben.

Fail-closed-Regeln (UNKNOWN != PASS, CLAIM != EVIDENCE):
- EXTERN != FREIGEGEBEN: Ein extern gebundener Listener ist ein
  BEFUND, KEINE Erlaubnis (DETECTION != AUTHORIZATION).
- PROZESS_UNKNOWN: fehlende Prozessangabe bleibt UNKNOWN, niemals
  ein erfundener Daemon (Fremdberichte mit Phantom-Daemons/Ports
  werden am Bestand nachgemessen, nie uebernommen).
- UNGUELTIGE_ZEILE: unparsebare Zeilen sind MESSFEHLER-Befunde und
  werden gezaehlt, NICHT weggeworfen.
- NICHT_ERHOBEN: ohne gueltige Eingabe gibt es KEIN stilles PASS;
  der Bericht sagt NICHT_ERHOBEN (SNAPSHOT != UEBERWACHUNG).
- UNIX-Sockets und Zeilen mit unbekanntem Adressformat werden als
  PROTOKOLL_NICHT_BEWERTET ehrlich ausgewiesen, nicht pauschal
  als sicher markiert.

Ehrliche Grenzen:
- SNAPSHOT != UEBERWACHUNG: eine Momentaufnahme belegt keine
  dauerhafte Bindungslage.
- PARSED != ALLE_DIENSTE: Dienste ausserhalb des Snapshots (z.B.
  andere Netznamespaces, Docker-Weiterleitungen, Zeitfenster)
  bleiben UNKNOWN; das Modul schliesst sie NICHT aus.
- BEFUND != BEWEIS_FUER_ZUGRIFF: eine externe Bindung ist kein
  Beleg dafuer, dass tatsaechlich zugegriffen wurde.
- KEINE Massnahmen: das Modul loescht, beendet und aendert NICHTS
  (ISOLATE_NOT_DESTROY); jede Eingriffe-Begrenzung bleibt
  Betreiber-autorisiert je Aktion.

REUSE: Adress-/Port-Bewertung folgt dem Loopback-Haertungsprinzip
der Compose-Bindungen 127.0.0.1 (Aurelia-Prisma #258) und dem
ALLOWLIST-Gedanken der Policy-Engine; es wird KEINE zweite
Policy-Engine gebaut.
"""
from __future__ import annotations

import argparse
import datetime
import json
import re
import sys

PROTOKOLLTYPEN = {"tcp", "udp"}
UEBERTRAGENE_ZUSTAENDE = {"LISTEN", "UNCONN", "ESTAB", "SYN-SENT"}
PROZESS_MUSTER = re.compile(r'users:\(\((?:"(?P<name>[^"]+)"|(?P<name2>[^,]+)),pid=(?P<pid>\d+)')
UNGUELTIG = "UNGUELTIGE_ZEILE"
PROTOKOLL_NICHT_BEWERTET = "PROTOKOLL_NICHT_BEWERTET"
PROZESS_UNKNOWN = "PROZESS_UNKNOWN"
EXTERN = "DIENST_EXTERN_BINDUNG"
LOOPBACK = "DIENST_LOOPBACK_BINDUNG"
HINWEIS_PRIVILEGIERT = "HINWEIS_PRIVILEGIERTER_PORT"


class DienstInventarError(Exception):
    """Mess- oder Eingabefehler (fail-closed)."""


def _jetzt(now_provider=None):
    now = now_provider() if now_provider else datetime.datetime.now(datetime.timezone.utc)
    return now.strftime("%Y-%m-%dT%H:%M:%SZ")


def _ist_loopback_host(host: str) -> bool:
    if host == "::1" or host.startswith("127."):
        return True
    return False


def _ist_extern(host: str) -> bool:
    # 0.0.0.0, :: und jede Nicht-Loopback-Adresse gelten als extern
    # erreichbare Bindung (konservative Bewertung, HEURISTIK != URTEIL).
    return not _ist_loopback_host(host)


def _zerlege_adresse(adresse: str):
    """'[::1]:22' -> ('::1', 22); '0.0.0.0:53' -> ('0.0.0.0', 53)."""
    adresse = adresse.strip()
    if adresse.startswith("["):
        end = adresse.find("]")
        if end < 0:
            raise DienstInventarError("ADRESSE_UNGUELTIG")
        host = adresse[1:end]
        rest = adresse[end + 1:]
        if not rest.startswith(":"):
            raise DienstInventarError("ADRESSE_UNGUELTIG")
        port_teil = rest[1:]
    else:
        if adresse.count(":") > 1:
            raise DienstInventarError("ADRESSE_UNGUELTIG")
        host, _, port_teil = adresse.rpartition(":")
        if not host:
            raise DienstInventarError("ADRESSE_UNGUELTIG")
    host = host.split("%")[0]
    try:
        port = int(port_teil)
    except ValueError:
        raise DienstInventarError("ADRESSE_UNGUELTIG") from None
    if not 0 <= port <= 65535:
        raise DienstInventarError("ADRESSE_UNGUELTIG")
    return host, port


def _zerlege_prozess(rest: str):
    fund = PROZESS_MUSTER.search(rest)
    if not fund:
        return None
    return {"name": fund.group("name"), "pid": int(fund.group("pid"))}


def inventarisieren(text: str, protokoll="UNKNOWN", now_provider=None):
    """Parst einen ss-Snapshot (Text) und liefert Bericht (dict).

    protokoll: Angabe des Aufrufers, aus welchem ss-Aufruf die
    Zeilen stammen ('tcp', 'udp', 'unix' oder 'UNKNOWN' bei
    gemischtem Snapshots). Es wird nichts erraten.
    """
    if not isinstance(text, str):
        raise DienstInventarError("EINGABE_KEIN_TEXT")
    eintraege = []
    messfehler = []
    unix_zeilen = 0
    for rohzeile in text.splitlines():
        zeile = rohzeile.strip()
        if not zeile:
            continue
        spalten = zeile.split()
        if spalten[0] not in UEBERTRAGENE_ZUSTAENDE:
            # 'u_str'/'unix'-Zeilen und Unbekanntes ehrlich trennen
            if spalten[0].lower().startswith("u_") or spalten[0].lower() == "unix":
                unix_zeilen += 1
                continue
            messfehler.append(zeile)
            continue
        if len(spalten) < 5:
            messfehler.append(zeile)
            continue
        zustand = spalten[0]
        lokal = spalten[3]
        try:
            host, port = _zerlege_adresse(lokal)
        except DienstInventarError:
            messfehler.append(zeile)
            continue
        prozess = _zerlege_prozess(zeile)
        bindung = "LOOPBACK" if _ist_loopback_host(host) else "EXTERN"
        eintraege.append(
            {
                "zustand": zustand,
                "protokoll": protokoll,
                "lokale_adresse": lokal,
                "host": host,
                "port": port,
                "bindung": bindung,
                "prozess": prozess,
                "befunde": [EXTERN if bindung == "EXTERN" else LOOPBACK],
                "hinweise": (
                    ["HINWEIS_PRIVILEGIERTER_PORT_UNTER_1024"]
                    if port < 1024
                    else []
                ),
            }
        )
        if prozess is None:
            eintraege[-1]["befunde"].append(PROZESS_UNKNOWN)
    return _bericht(eintraege, messfehler, unix_zeilen, protokoll, now_provider)


def _bericht(eintraege, messfehler, unix_zeilen, protokoll, now_provider=None):
    status = "ERHOBEN" if (eintraege or messfehler or unix_zeilen) else "NICHT_ERHOBEN"
    befunde = []
    for e in eintraege:
        befunde.extend(e["befunde"])
    return {
        "schema": "v91.dienst_inventar.v1",
        "zeitstempel": _jetzt(now_provider),
        "status": status,
        "protokoll_angabe": protokoll,
        "anzahl_eintraege": len(eintraege),
        "anzahl_ungueltige_zeilen": len(messfehler),
        "anzahl_unix_zeilen_nicht_bewertet": unix_zeilen,
        "befunde": sorted(set(befunde)),
        "befundzaehler": {
            EXTERN: sum(1 for e in eintraege if e["bindung"] == "EXTERN"),
            LOOPBACK: sum(1 for e in eintraege if e["bindung"] == "LOOPBACK"),
            PROZESS_UNKNOWN: sum(1 for e in eintraege if e["prozess"] is None),
        },
        "eintraege": eintraege,
        "ungueltige_zeilen": messfehler,
        "grenzen": [
            "SNAPSHOT != UEBERWACHUNG",
            "PARSED != ALLE_DIENSTE",
            "EXTERN != FREIGEGEBEN",
            "BEFUND != BEWEIS_FUER_ZUGRIFF",
            "KEINE_MASSNAHMEN_ISOLATE_NOT_DESTROY",
        ],
    }


def _self_check():
    """Kurzsonde ohne Dateien (Dauerregel: nur eigene Erzeugung)."""
    text = (
        "LISTEN 0 128 127.0.0.1:8080 0.0.0.0:* users:((\"testsvc\",pid=1,fd=3))\n"
        "LISTEN 0 128 0.0.0.0:22 0.0.0.0:* users:((\"testsvc\",pid=2,fd=4))\n"
    )
    bericht = inventarisieren(text, protokoll="tcp")
    assert bericht["status"] == "ERHOBEN"
    assert bericht["befundzaehler"][LOOPBACK] == 1
    assert bericht["befundzaehler"][EXTERN] == 1
    leer = inventarisieren("", protokoll="tcp")
    assert leer["status"] == "NICHT_ERHOBEN"
    print("SELF_CHECK_OK")


def main(argv=None):
    parser = argparse.ArgumentParser(description="Dienst-Inventar (Issue #276, Faehigkeit 1)")
    parser.add_argument("--input", help="Pfad zur ss-Snapshot-Datei; ohne Angabe wird stdin gelesen")
    parser.add_argument("--protokoll", default="UNKNOWN", help="tcp/udp/unix/UNKNOWN je ss-Aufruf")
    parser.add_argument("--json", action="store_true", help="JSON-Bericht statt Klartext")
    parser.add_argument("--self-check", action="store_true", help="Kurzsonde und Ende")
    args = parser.parse_args(argv)
    if args.self_check:
        _self_check()
        return 0
    if args.input:
        try:
            with open(args.input, "r", encoding="utf-8") as f:
                text = f.read()
        except OSError as e:
            print("EINGABEFEHLER: %s" % e, file=sys.stderr)
            return 2
    else:
        text = sys.stdin.read()
    try:
        bericht = inventarisieren(text, protokoll=args.protokoll)
    except DienstInventarError as e:
        print("MESSFEHLER: %s" % e, file=sys.stderr)
        return 2
    if args.json:
        print(json.dumps(bericht, ensure_ascii=True, sort_keys=True))
    else:
        print("status=%s eintraege=%d ungueltig=%d unix_nicht_bewertet=%d" % (
            bericht["status"],
            bericht["anzahl_eintraege"],
            bericht["anzahl_ungueltige_zeilen"],
            bericht["anzahl_unix_zeilen_nicht_bewertet"],
        ))
        for b in bericht["befunde"]:
            print("BEFUND: %s" % b)
    if bericht["status"] == "NICHT_ERHOBEN":
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
