#!/usr/bin/env python3
"""
V91-SYSTEM-HEADER (AGATHON-SEALED v2.4)
---------------------------------------------------------------------
STATUS: ACTIVE | VERIFICATION: REQUIRED (CLAIM != EVIDENCE)
AXIOM: Schöpfung dient dem Erhalt, der Regeneration und der Zukunft.
---------------------------------------------------------------------
File-Count-Guard: ehrlicher Datei-Bestandsschutz fuer einen Pfad
(Fremdbericht-Kern V190 "File-Count 1540/1024", am Bestand
nachgemessen als LUECKE; keine 1:1-Uebernahme des Fantom-Status).
Zaehlt Dateien deterministisch, vergleicht mit Warngrenze und
Hartgrenze und meldet OK / WARNUNG / LIMIT_UEBERSCHRITTEN.

Vertrag (fail-closed):
- Zaehlung ist reine Verzeichnisstatistik: KEIN Netz, KEIN
  Subprocess, KEINE Veraenderung von Dateien (WACHEN != AENDERN).
- Schwellen sind Aufrufer-Parameter mit dokumentierten Defaults;
  ungueltige Werte (<= 0, warn > max) sind FEHLER, kein stiller
  Fallback (FAIL-CLOSED wie impact.py/PR #523-Disziplin).
- WARNUNG != FEHLER: die Warnung ist Frueherkennung, kein
  Eingriff und kein Loeschen (ISOLATE_NOT_DESTROY); was zu tun
  ist, entscheidet der Betreiber (ARCHIV != ENTROEPPELUNG).
- GUARD != GELTUNG: ein gruer Lauf beweist keine Grenz-Einhaltung
  durch Dritte (REGEL_EXISTENZ != REGEL_EINHALTUNG,
  docs/V91-VERTRAUENSGRUNDSATZ.md #702).
- Ausgeschlossene Verzeichnisse (.git, __pycache__, node_modules)
  sind aufruferkonfigurierbar; VORGEFUNDENE Ausschluesse werden im
  Ergebnis ausgewiesen (kein verstecktes Zaehlen).

Exitcodes: 0 OK, 1 WARNUNG, 2 LIMIT_UEBERSCHRITTEN, 3 FEHLER
(ungueltige Argumente). --self-check nutzt NUR tempfile
(DAUERREGEL: Tests/Selbsttests nie ausserhalb eigenem Erzeugnis).
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import tempfile
from pathlib import Path
from typing import Any

STANDARD_EXKLUSIONEN = frozenset({".git", "__pycache__", "node_modules"})
DEFAULT_WARN = 800
DEFAULT_MAX = 1024


class FileCountGuardError(ValueError):
    """Ungueltige Parameter: fail-closed, kein stiller Fallback."""


def _pruefe_schwellen(warn: int, maximum: int) -> None:
    if not isinstance(warn, int) or isinstance(warn, bool) or warn <= 0:
        raise FileCountGuardError("warn_schwelle muss int > 0 sein")
    if not isinstance(maximum, int) or isinstance(maximum, bool) or maximum <= 0:
        raise FileCountGuardError("max_schwelle muss int > 0 sein")
    if warn > maximum:
        raise FileCountGuardError("warn_schwelle darf max_schwelle nicht ueberschreiten")


def zaehle_dateien(
    pfad: Path,
    exklusionen: frozenset[str] | None = None,
) -> tuple[int, list[str]]:
    """Zaehlt Dateien unterhalb von pfad (nur Dateien, keine Symlink-Follows).

    Gibt (anzahl, sortierte_vorgefundene_ausschluss_namen) zurueck.
    raise FileCountGuardError bei fehlendem Pfad oder Datei als Ziel
    (FAIL-CLOSED, UNKNOWN != PASS).
    """
    if not isinstance(pfad, Path):
        raise FileCountGuardError("pfad muss pathlib.Path sein")
    if not pfad.is_dir():
        raise FileCountGuardError(f"pfad ist kein Verzeichnis: {pfad}")
    ausschluss = STANDARD_EXKLUSIONEN if exklusionen is None else frozenset(exklusionen)
    anzahl = 0
    vorgefundene_ausschluesse: set[str] = set()
    for _wurzel, verzeichnisse, dateien in os.walk(pfad, followlinks=False):
        # Verzeichnisse IN PLACE filtern (os.walk-Standard-Idiom):
        # ausgeschlossene Namen werden dokumentiert, nicht betreten.
        vorgefundene_ausschluesse.update(v for v in verzeichnisse if v in ausschluss)
        verzeichnisse[:] = [v for v in verzeichnisse if v not in ausschluss]
        anzahl += len(dateien)
    return anzahl, sorted(vorgefundene_ausschluesse)


def bewerte(anzahl: int, warn: int, maximum: int) -> str:
    """Statustext: OK | WARNUNG | LIMIT_UEBERSCHRITTEN (reine Funktion)."""
    _pruefe_schwellen(warn, maximum)
    if anzahl < 0:
        raise FileCountGuardError("anzahl darf nicht negativ sein")
    if anzahl > maximum:
        return "LIMIT_UEBERSCHRITTEN"
    if anzahl > warn:
        return "WARNUNG"
    return "OK"


def guard(pfad: Path, warn: int = DEFAULT_WARN, maximum: int = DEFAULT_MAX,
          exklusionen: frozenset[str] | None = None) -> dict[str, Any]:
    """Voller Guard-Lauf: Zaehlung + Bewertung, Ergebnis als dict."""
    _pruefe_schwellen(warn, maximum)
    anzahl, ausgeschlossen = zaehle_dateien(pfad, exklusionen)
    status = bewerte(anzahl, warn, maximum)
    return {
        "mechanismus": "file_count_guard.v1",
        "pfad": str(pfad),
        "datei_anzahl": anzahl,
        "warn_schwelle": warn,
        "max_schwelle": maximum,
        "status": status,
        "vorgefundene_ausschluesse": ausgeschlossen,
        "hinweis": "GUARD != GELTUNG; WARNUNG != EINGRIFF",
    }


def _self_check() -> int:
    """Deterministischer Selbsttest NUR in tempfile (kein Repo-Zugriff)."""
    with tempfile.TemporaryDirectory() as tmp:
        basis = Path(tmp)
        for i in range(3):
            (basis / ("f" + str(i) + ".txt")).write_text("x", encoding="utf-8")
        (basis / ".git").mkdir()
        (basis / ".git" / "config").write_text("x", encoding="utf-8")
        ergebnis = guard(basis, warn=2, maximum=4)
        if ergebnis["datei_anzahl"] != 3 or ergebnis["status"] != "WARNUNG":
            print(json.dumps({"self_check": "FEHLER", "ergebnis": ergebnis}))
            return 1
        print(json.dumps({
            "self_check": "PASS",
            "mechanismus": "getestet",
            "repo_bestand": "NICHT_GEPRUEFT",
        }))
        return 0


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="File-Count-Guard: ehrliche Datei-Bestandssicherung (WACHEN != AENDERN)"
    )
    parser.add_argument("--pfad", default=".", help="zu pruefender Pfad (Default: aktuelles Verzeichnis)")
    parser.add_argument("--warn-schwelle", type=int, default=DEFAULT_WARN)
    parser.add_argument("--max-schwelle", type=int, default=DEFAULT_MAX)
    parser.add_argument("--json-out", help="optional: Ergebnis als JSON in Datei schreiben")
    parser.add_argument("--self-check", action="store_true",
                        help="deterministischer Selbsttest mit tempfile-Fixture")
    args = parser.parse_args(argv)

    if args.self_check:
        return _self_check()

    try:
        ergebnis = guard(Path(args.pfad), args.warn_schwelle, args.max_schwelle)
    except FileCountGuardError as fehler:
        print(json.dumps({"status": "FEHLER", "meldung": str(fehler)}))
        return 3

    ausgabe = json.dumps(ergebnis)
    print(ausgabe)
    if args.json_out:
        ziel = Path(args.json_out)
        ziel.write_text(ausgabe, encoding="utf-8")
    if ergebnis["status"] == "OK":
        return 0
    if ergebnis["status"] == "WARNUNG":
        return 1
    return 2


if __name__ == "__main__":
    sys.exit(main())
