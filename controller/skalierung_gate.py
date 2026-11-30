#!/usr/bin/env python3
"""
V91-SYSTEM-HEADER (AGATHON-SEALED v2.4)
---------------------------------------------------------------------
STATUS: ACTIVE | VERIFICATION: REQUIRED (CLAIM != EVIDENCE)
AXIOM: Schöpfung dient dem Erhalt, der Regeneration und der Zukunft.
---------------------------------------------------------------------
Skalierungs-Gate (Stufe E des Verbund-Stufenplans, Kanon:
docs/V91-BASIC-NEEDS-PEACE-RESOURCE-STEWARDSHIP-ANHANG.md Abschnitt
"Stufe E - kontrollierte Skalierung: nur nach reproduzierbaren
Tests, Sicherheitsreview, Wiederherstellungsuebung und
nachgewiesenem Nettonutzen").

Dieses Modul ist ein ANTRAGS-VALIDATOR, KEIN Vollzug: es prueft,
ob ein Stufe-E-Antrag (JSON) alle vier Kanon-Voraussetzungen
BELEGT vorweist. Es skaliert NICHTS, startet nichts, installiert
nichts und greift auf keine fremden Systeme zu (GATE != VOLLZUG,
ENTSCHEIDUNG != AUSFUEHRUNG).

Disziplin (fail-closed):
- JEDER Nachweis braucht quelle, datum (ISO, nicht zukuenftig)
  und artefakt; fehlende oder leere Felder sind BEFUND, nicht
  Rueckfall auf gueltig (CLAIM != EVIDENCE, UNKNOWN != PASS).
- SICHERHEITSREVIEW braucht einen Pruefer, der NICHT der
  Antragsteller ist (KEINE SELBSTFREIGABE; Modell darf den
  eigenen Antrag nicht als unabhaengig geprueft markieren,
  Prinzip #492 Punkt 7).
- STRUKTUR != MESSUNG: das Gate prueft nur die strukturelle
  Beleg-Pflicht, es misst keinen Nettonutzen selbst und
  bewertet die QUALITAET der Belege nicht (BEFUND != BEWEIS).
- BEREIT ist KEINE Berechtigung: FREIGABE != BERECHTIGUNG,
  der Vollzug bleibt Betreiber-Aktion je Einzelfall.
"""
from __future__ import annotations

import argparse
import json
import sys
from datetime import date, datetime, timezone
from typing import Any, Dict, List, Optional

VERSION = "v91.skalierung_gate.v1"
SCHEMA = "v91.skalierung_antrag.v1"

KANON_VERWEIS = (
    "docs/V91-BASIC-NEEDS-PEACE-RESOURCE-STEWARDSHIP-ANHANG.md"
)

VORAUSSETZUNGEN: tuple = (
    "WIEDERHOLBARE_TESTS",
    "SICHERHEITSREVIEW",
    "WIEDERHERSTELLUNGSUEBUNG",
    "NETTONUTZEN",
)

STATUS_BELEGT = "BELEGT"
STATUS_UNKNOWN = "UNKNOWN"

BEREIT = "BEREIT"
NICHT_BEREIT = "NICHT_BEREIT"

EXIT_BEREIT = 0
EXIT_NICHT_BEREIT = 1
EXIT_FEHLER = 2

_NACHWEIS_FELDER = ("quelle", "datum", "artefakt")


class SkalierungGateError(ValueError):
    """Fail-closed Fehler des Skalierungs-Gates."""


def _text(wert: Any, pfad: str, fehler: List[str]) -> str:
    if not isinstance(wert, str) or not wert.strip():
        fehler.append("UNGUELTIG: " + pfad)
        return ""
    return wert.strip()


def _datum(wert: Any, pfad: str, fehler: List[str]) -> Optional[date]:
    if not isinstance(wert, str):
        fehler.append("UNGUELTIG: " + pfad)
        return None
    try:
        tag = date.fromisoformat(wert)
    except ValueError:
        fehler.append("UNGUELTIG: " + pfad)
        return None
    if tag > datetime.now(timezone.utc).date():
        fehler.append("ZUKUENFTIG: " + pfad)
        return None
    return tag


def _pruefe_nachweis(eintrag: Any, pfad: str, fehler: List[str]) -> Dict[str, Any]:
    if eintrag is None:
        # FEHLENDE Voraussetzung ist ein BEFUND (UNKNOWN blockt),
        # kein Messfehler (LUECKE != FEHLMESSUNG).
        return {"status": STATUS_UNKNOWN}
    if not isinstance(eintrag, dict):
        fehler.append("UNGUELTIG: " + pfad)
        return {"status": STATUS_UNKNOWN}
    status = eintrag.get("status")
    if status not in (STATUS_BELEGT, STATUS_UNKNOWN):
        fehler.append("STATUS_UNGUELTIG: " + pfad)
        return {"status": STATUS_UNKNOWN}
    if status != STATUS_BELEGT:
        return {"status": STATUS_UNKNOWN}
    nachweis: Dict[str, str] = {}
    for feld in _NACHWEIS_FELDER:
        nachweis[feld] = _text(eintrag.get(feld), pfad + "." + feld, fehler)
    _datum(eintrag.get("datum"), pfad + ".datum", fehler)
    if fehler:
        return {"status": STATUS_UNKNOWN}
    return {"status": STATUS_BELEGT, "nachweis": nachweis}


def pruefe_antrag(antrag: Any) -> Dict[str, Any]:
    """Einen Stufe-E-Antrag pruefen; BEREIT nur bei 4/4 BELEGT."""
    fehler: List[str] = []
    if not isinstance(antrag, dict):
        raise SkalierungGateError("ANTRAG_KEIN_OBJEKT")
    if antrag.get("schema") != SCHEMA:
        raise SkalierungGateError("SCHEMA_FALSCH: " + repr(antrag.get("schema")))
    antragsteller = _text(antrag.get("antragsteller"), "antragsteller", fehler)
    vorhaben = _text(antrag.get("vorhaben"), "vorhaben", fehler)

    voraussetzungen: Dict[str, Dict[str, Any]] = {}
    for name in VORAUSSETZUNGEN:
        befund = _pruefe_nachweis(antrag.get(name), name, fehler)
        voraussetzungen[name] = befund
        if name == "SICHERHEITSREVIEW" and befund["status"] == STATUS_BELEGT:
            pruefer = (antrag.get("SICHERHEITSREVIEW", {}) or {}).get("pruefer", "")
            if not isinstance(pruefer, str) or not pruefer.strip():
                fehler.append("SICHERHEITSREVIEW.pruefer UNGUELTIG")
                voraussetzungen[name] = {"status": STATUS_UNKNOWN}
            elif antragsteller and pruefer.strip() == antragsteller:
                # SELBSTFREIGABE ist ein BEFUND (blockt), kein
                # Messfehler: der Antrag bleibt auswertbar.
                voraussetzungen[name] = {
                    "status": STATUS_UNKNOWN,
                    "befund": "SELBSTFREIGABE: " + pruefer.strip(),
                }

    if fehler:
        raise SkalierungGateError("; ".join(fehler))

    fehlend = sorted(
        name for name, befund in voraussetzungen.items()
        if befund["status"] != STATUS_BELEGT
    )
    return {
        "version": VERSION,
        "schema": SCHEMA,
        "antragsteller": antragsteller,
        "vorhaben": vorhaben,
        "voraussetzungen": voraussetzungen,
        "verdikt": BEREIT if not fehlend else NICHT_BEREIT,
        "fehlende_belege": fehlend,
        "kanon_verweis": KANON_VERWEIS,
        "grenzen": [
            "GATE != VOLLZUG; BEREIT ist KEINE Berechtigung",
            "FREIGABE != BERECHTIGUNG; Vollzug bleibt Betreiber-Aktion",
            "STRUKTUR != MESSUNG; Beleg-Qualitaet wird nicht bewertet",
        ],
    }


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(
        description="Stufe-E-Skalierungs-Gate (Antrags-Validator, "
                    "fail-closed, KEIN Vollzug)")
    parser.add_argument("antrag", nargs="?",
                        help="Pfad zur Antrags-JSON (Schema "
                             + SCHEMA + ")")
    parser.add_argument("--json", action="store_true",
                        help="JSON-Ausgabe des Befunds")
    parser.add_argument("--self-check", action="store_true",
                        help="synthetischer Selbsttest (KEINE Datenfiktion)")
    args = parser.parse_args(argv)

    if args.self_check:
        probe = {
            "schema": SCHEMA, "antragsteller": "test", "vorhaben": "test",
        }
        for name in VORAUSSETZUNGEN:
            probe[name] = {
                "status": STATUS_UNKNOWN,
            }
        befund = pruefe_antrag(probe)
        assert befund["verdikt"] == NICHT_BEREIT
        assert len(befund["fehlende_belege"]) == len(VORAUSSETZUNGEN)
        print("SELF-CHECK OK " + VERSION)
        return EXIT_NICHT_BEREIT

    if not args.antrag:
        print("INPUT_ERROR: Antrags-Pfad fehlt", file=sys.stderr)
        return EXIT_FEHLER
    try:
        with open(args.antrag, "r", encoding="utf-8") as handle:
            roh = handle.read()
        antrag = json.loads(roh)
    except OSError:
        print("INPUT_ERROR: Lesefehler " + args.antrag, file=sys.stderr)
        return EXIT_FEHLER
    except json.JSONDecodeError as fehler:
        print("INPUT_ERROR: kein JSON (" + str(fehler) + ")",
              file=sys.stderr)
        return EXIT_FEHLER
    try:
        befund = pruefe_antrag(antrag)
    except SkalierungGateError as fehler:
        print("ANTRAG_UNGUELTIG: " + str(fehler), file=sys.stderr)
        return EXIT_FEHLER

    if args.json:
        print(json.dumps(befund, indent=2, sort_keys=True))
    else:
        print("Verdikt: " + befund["verdikt"])
        for name in befund["fehlende_belege"]:
            print("  FEHLT: " + name)
        for regel in befund["grenzen"]:
            print("  GRENZE: " + regel)
    return (EXIT_BEREIT if befund["verdikt"] == BEREIT
            else EXIT_NICHT_BEREIT)


if __name__ == "__main__":
    sys.exit(main())
