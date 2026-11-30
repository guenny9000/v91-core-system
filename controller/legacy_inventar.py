#!/usr/bin/env python3
"""
V91-SYSTEM-HEADER (AGATHON-SEALED v2.4)
---------------------------------------------------------------------
STATUS: ACTIVE | VERIFICATION: REQUIRED (CLAIM != EVIDENCE)
AXIOM: Schöpfung dient dem Erhalt, der Regeneration und der Zukunft.
---------------------------------------------------------------------
Legacy-Inventar je Node (Issue #276, Faehigkeiten 1/2/5, erster
Baustein): schreibgeschuetzte Bestandsaufnahme von Datei-Artefakten
eines Verzeichnisbaums mit Duplikat-Befund ueber SHA-256-Inhalt.
Kein Netz, kein Loeschen, kein Verschieben, kein Isolieren
(ISOLATE_NOT_DESTROY); REUSE: Architektur-Bestandsdaten bleiben in
docs/V91-ARCHITEKTUR-INDEX.md, Auswertung von Einsparwerten bleibt
bei impact.py / net_saving.py (NO_DUPLICATE_SYSTEMS).

Zustaende:
- Befund DUPLIKAT       : identischer Inhalt in >1 Pfad (gemessen).
- Befund NICHT_LESBAR   : Zugriff fehlgeschlagen, wird NICHT still
                          uebersprungen (kein stilles PASS).
- Befund SYMLINK_NICHT_VERFOLGT : Symlink wird ehrlich gemeldet,
                          nicht verfolgt (Standard fail-closed).
- NICHT_GEPRUEFT        : Klassifizierung ohne Owner, Migrationsplan
                          und Rollback. NIE ein 0-Ersatz, UNKNOWN != PASS.

Ehrliche Grenzen:
- INVENTAR != BEWERTUNG != VOLLZUG: das Modul listet Dateien, es
  bewertet keine politischen/fachlichen Strukturen und fuehrt KEINE
  Aenderung aus. reale Eingriffe bleiben Allowlist-pflichtig je
  Aktion.
- BEFUND != BEWEIS; EVIDENZ ist lokal am Node, keine Fremdsysteme.
- KEIN Daemon, KEIN Dauerbetrieb: Aufruf per CLI / OS-Timer.
"""
import argparse
import datetime
import hashlib
import json
import os
import sys

FORMAT_VERSION = "v91.legacy_inventar.v1"

KLASSIFIZIERUNGEN = ("UNTERSTUETZT", "ERSETZEN", "ISOLIEREN", "RUHESTELLEN")
NICHT_GEPRUEFT = "NICHT_GEPRUEFT"

BEFUND_DUPLIKAT = "DUPLIKAT"
BEFUND_NICHT_LESBAR = "NICHT_LESBAR"
BEFUND_SYMLINK = "SYMLINK_NICHT_VERFOLGT"

_EXIT_OK = 0
_EXIT_BEFUNDE = 1
_EXIT_NICHT_PRUEFBAR = 2


class LegacyInventarError(Exception):
    """Ungueltige Eingabe oder nicht pruefbarer Zustand (fail-closed)."""


def _jetzt(now_provider=None):
    provider = now_provider or (lambda: datetime.datetime.now(datetime.timezone.utc))
    moment = provider()
    if moment.tzinfo is None or moment.utcoffset() is None:
        raise LegacyInventarError("NAIVER_ZEITSTEMPEL_VERWORFEN")
    return moment.isoformat()


def _sha256_datei(pfad):
    verdauung = hashlib.sha256()
    with open(pfad, "rb") as handle:
        for block in iter(lambda: handle.read(65536), b""):
            verdauung.update(block)
    return verdauung.hexdigest()


def inventarisieren(root, follow_symlinks=False, now_provider=None):
    """Bestandsaufnahme eines Verzeichnisbaums. Nur Lesen, nie aendern.

    Rueckgabe: dict mit format, root, timestamp, eintraege, befunde,
    duplikat_gruppen. Fehler werden als Befund gefuehrt, nicht als
    Messfehler-Crash und niemals still uebergangen.
    """
    if not root or not isinstance(root, (str, os.PathLike)):
        raise LegacyInventarError("ROOT_FEHLT")
    root = os.fspath(root)
    if not os.path.exists(root):
        raise LegacyInventarError("ROOT_NICHT_VORHANDEN: " + root)
    if not os.path.isdir(root):
        raise LegacyInventarError("ROOT_KEIN_VERZEICHNIS: " + root)
    if follow_symlinks:
        raise LegacyInventarError("SYMLINK_VERFOLGEN_UNTERSTUETZT_NICHT")

    eintraege = []
    befunde = []
    hash_pfade = {}

    for aktuell, verzeichnisse, dateien in os.walk(root, followlinks=False):
        for name in sorted(verzeichnisse + dateien):
            voll = os.path.join(aktuell, name)
            rel = os.path.relpath(voll, root)
            if os.path.islink(voll):
                befunde.append({
                    "befund": BEFUND_SYMLINK,
                    "pfad": rel,
                    "hinweis": "SYMLINK_VERFOLGEN_UNTERSTUETZT_NICHT",
                })
                continue
            try:
                if not os.path.isfile(voll):
                    continue
                groesse = os.path.getsize(voll)
                inhalt = _sha256_datei(voll)
                geaendert = os.path.getmtime(voll)
            except OSError as fehler:
                befunde.append({
                    "befund": BEFUND_NICHT_LESBAR,
                    "pfad": rel,
                    "fehler": str(fehler),
                })
                continue
            eintrag = {
                "pfad": rel,
                "bytes": groesse,
                "sha256": inhalt,
                "mtime_utc": int(geaendert),
            }
            eintraege.append(eintrag)
            hash_pfade.setdefault(inhalt, []).append(rel)

    duplikat_gruppen = []
    for inhalt, pfade in sorted(hash_pfade.items()):
        if len(pfade) < 2:
            continue
        befunde.append({
            "befund": BEFUND_DUPLIKAT,
            "pfade": sorted(pfade),
            "sha256": inhalt,
        })
        duplikat_gruppen.append({
            "sha256": inhalt,
            "pfade": sorted(pfade),
            "anzahl": len(pfade),
            "redundante_bytes": None,
        })
    for gruppe in duplikat_gruppen:
        satz = next(e for e in eintraege if e["pfad"] == gruppe["pfade"][0])
        gruppe["redundante_bytes"] = satz["bytes"] * (gruppe["anzahl"] - 1)

    return {
        "format": FORMAT_VERSION,
        "root": root,
        "timestamp": _jetzt(now_provider),
        "eintraege": eintraege,
        "befunde": befunde,
        "duplikat_gruppen": duplikat_gruppen,
    }


def klassifizieren(klassifizierung, owner=None, migrationsplan=None,
                   rollback=None, reviewer=None, now_provider=None):
    """Lebenszyklus-Entscheid je Komponente (Issue #276 Faehigkeit 2).

    Ohne owner, migrationsplan, rollback und reviewer bleibt der
    Zustand NICHT_GEPRUEFT mit benannten Luecken. UNKNOWN != PASS,
    NIE ein stiller PAS-Status, NIE ein 0-Ersatz.
    """
    if klassifizierung not in KLASSIFIZIERUNGEN:
        raise LegacyInventarError(
            "KLASSIFIZIERUNG_UNGUELTIG: " + repr(klassifizierung))
    luecken = []
    for feld, wert in (("owner", owner), ("migrationsplan", migrationsplan),
                       ("rollback", rollback), ("reviewer", reviewer)):
        if not wert or not str(wert).strip():
            luecken.append(feld)
    ergebnis = {
        "format": FORMAT_VERSION,
        "timestamp": _jetzt(now_provider),
        "klassifizierung": klassifizierung,
        "status": NICHT_GEPRUEFT if luecken else klassifizierung,
        "luecken": luecken,
    }
    if luecken:
        return ergebnis
    ergebnis.update({
        "owner": owner,
        "migrationsplan": migrationsplan,
        "rollback": rollback,
        "reviewer": reviewer,
    })
    return ergebnis


def _self_check():
    import tempfile
    with tempfile.TemporaryDirectory() as tmp:
        with open(os.path.join(tmp, "a.txt"), "wb") as handle:
            handle.write(b"inhalt-a")
        with open(os.path.join(tmp, "b.txt"), "wb") as handle:
            handle.write(b"inhalt-a")
        bericht = inventarisieren(tmp)
        ok = (
            bericht["format"] == FORMAT_VERSION
            and len(bericht["eintraege"]) == 2
            and len(bericht["duplikat_gruppen"]) == 1
            and all(e["sha256"] for e in bericht["eintraege"])
        )
        if not ok:
            raise LegacyInventarError("SELF_CHECK_FEHLGESCHLAGEN")
        ergebnis = klassifizieren("ERSETZEN")
        if ergebnis["status"] != NICHT_GEPRUEFT or len(ergebnis["luecken"]) != 4:
            raise LegacyInventarError("SELF_CHECK_KLASSIFIZIERUNG_FEHLGESCHLAGEN")
    return True


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="Legacy-Inventar je Node (Issue #276): nur Lesen, "
                    "keine Aenderung, ISOLATE_NOT_DESTROY.")
    parser.add_argument("--root", help="Wurzelverzeichnis des Bestands")
    parser.add_argument("--json", action="store_true", help="JSON-Ausgabe")
    parser.add_argument("--self-check", action="store_true",
                        help="Kurzpruefung am frischen Temp-Bestand")
    args = parser.parse_args(argv)

    if args.self_check:
        _self_check()
        print("SELF-CHECK OK: " + FORMAT_VERSION + " | reale_node_bestaende=NICHT_GEPRUEFT")
        return _EXIT_OK

    if not args.root:
        print("ROOT_FEHLT", file=sys.stderr)
        return _EXIT_NICHT_PRUEFBAR
    try:
        bericht = inventarisieren(args.root)
    except LegacyInventarError as fehler:
        print("NICHT_PRUEFBAR: " + str(fehler), file=sys.stderr)
        return _EXIT_NICHT_PRUEFBAR

    if args.json:
        print(json.dumps(bericht, ensure_ascii=True, sort_keys=True))
    else:
        print("EINTRAEGE: " + str(len(bericht["eintraege"])))
        print("BEFUNDE: " + str(len(bericht["befunde"])))
        print("DUPLIKAT_GRUPPEN: " + str(len(bericht["duplikat_gruppen"])))
        print("STATUS: NICHT_GEPRUEFT_KLASSIFIZIERUNG")
    print("GRENZEN: INVENTAR != BEWERTUNG != VOLLZUG; KEIN loeschen/isolieren")
    return _EXIT_BEFUNDE if bericht["befunde"] else _EXIT_OK


if __name__ == "__main__":
    sys.exit(main())
