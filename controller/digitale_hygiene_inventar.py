"""
V91-SYSTEM-HEADER (AGATHON-SEALED v2.4)
---------------------------------------------------------------------
STATUS: ACTIVE | VERIFICATION: REQUIRED (CLAIM != EVIDENCE)
AXIOM: Schöpfung dient dem Erhalt, der Regeneration und der Zukunft.
---------------------------------------------------------------------
Digitale-Hygiene-Inventar (Issue #276, Faehigkeit 1: Per-Node
autonomes Review). Nur-lesende Inventar-Bewertung: Strukturdaten
aus AUFRUFER_ANGABEN werden formal klassifiziert. KEIN Scan, KEIN
Netz-Runtime, KEINE Abschaltung, KEINE Deinstallation.

REUSE-Abgrenzung (NO_DUPLICATE_SYSTEMS):
- controller/observer.py bleibt der Pfad fuer lokale
  Queue-/Audit-Beobachtung; dieses Modul bewertet KEINE Laufzeit.
- controller/legacy_radar.py / controller/impact.py bleiben die
  Pfade fuer Energie-/Impact-Messreihen; dieses Modul misst nichts.
- controller/strukturdaten_register.py bleibt ALLEINVERBINDLICH
  fuer Strukturdaten-Saetze mit Zahl/Quelle/Datum; dieses Modul
  erzeugt KEINE Strukturdaten-Saetze, sondern bewertet
  AUFRUFER_ANGABEN einer Bestandsliste.

Verbindliche Regeln:
- CLAIM != EVIDENCE: Inventarangaben sind AUFRUFER_ANGABEN; ohne
  belegte Evidenz bleibt der Status NICHT_GEPRUEFT.
- UNKNOWN != PASS: fehlende Felder bleiben NICHT_GEPRUEFT,
  niemals 0 und niemals ein stiller Default (KEINE_IMPUTATION).
- KLASSIFIKATION != EINGRIFF: die Lebenszyklus-Einordnung ist eine
  Entscheidungshilfe; jede Aenderung (replace/isolate/retire)
  bleibt Betreiber-autorisiert, mit Migrationsplan und Rollback
  (Issue #276: niemals blind Notfall-/Barrierefreiheits-/
  Gesundheitsfunktionen deaktivieren).
- INVENTAR != GESCANNTE REALITAET: ob die Bestandsliste das
  echte System vollstaendig abbildet, ist NICHT_GEPRUEFT.
- KEIN weltweiter Griff: Bewertung gilt pro Node/Bestandsliste,
  keine Fernwirkung auf fremde Systeme.
"""
from __future__ import annotations

import argparse
import json
import pathlib
import sys
from typing import Any

KATEGORIEN = frozenset(
    {
        "SOFTWARE",
        "FIRMWARE",
        "PROTOKOLL",
        "DIENST",
        "IDENTITAET",
        "PRIVILEG",
        "SCHLUESSEL",
        "DATENFLUSS",
        "SPEICHER",
        "ABHAENGIGKEIT",
        "ENERGIE",
        "WARTUNG",
    }
)

EVIDENZ_STATUSSE = frozenset({"BELEGT", "UNBELEGT", "NICHT_GEPRUEFT"})

LIFECYCLE_STATUSSE = frozenset(
    {"SUPPORTED", "REPLACE", "ISOLATE", "RETIRE", "NICHT_GEPRUEFT"}
)

# Felder, die laut Issue #276 Faehigkeit 1 je Position zu erfassen sind.
PFLICHTFELDER = frozenset({"id", "kategorie", "evidenz_status"})

# Felder, die nur mit BELEGT-Angaben in eine Klassifikation einfliessen
# duerfen (sonst NICHT_GEPRUEFT).
BEWERTUNGSFELDER = frozenset(
    {
        "end_of_life_datum",
        "wartungslast",
        "abhaengigkeiten_aktiv",
        "notfall_oder_gesundheit",
        "migration_verfuegbar",
        "rollback_verfuegbar",
    }
)


class InventarFehler(ValueError):
    """Fail-closed Signal fuer ungueltige Inventar-Eingaben."""


def _validate_eintrag(eintrag: Any, index: int) -> dict:
    """Validiert EINEN Inventar-Eintrag fail-closed."""
    if not isinstance(eintrag, dict):
        raise InventarFehler("EINTRAG_KEIN_OBJEKT index=%d" % index)
    fehlt = [f for f in sorted(PFLICHTFELDER) if f not in eintrag]
    if fehlt:
        raise InventarFehler("PFLICHTFELDER_FEHLEN index=%d felder=%s" % (index, ",".join(fehlt)))
    if not isinstance(eintrag["id"], str) or not eintrag["id"].strip():
        raise InventarFehler("ID_UNGUELTIG index=%d" % index)
    if eintrag["kategorie"] not in KATEGORIEN:
        raise InventarFehler(
            "KATEGORIE_UNBEKANNT index=%d kategorie=%s" % (index, eintrag["kategorie"])
        )
    if eintrag["evidenz_status"] not in EVIDENZ_STATUSSE:
        raise InventarFehler(
            "EVIDENZ_UNGUELTIG index=%d evidenz=%s" % (index, eintrag["evidenz_status"])
        )
    for feld in sorted(set(eintrag) - PFLICHTFELDER):
        if feld not in BEWERTUNGSFELDER:
            raise InventarFehler("UNBEKANNTES_FELD index=%d feld=%s" % (index, feld))
    return eintrag


def _bewerte_eintrag(eintrag: dict) -> dict:
    """Einordnung EINES Eintrags. NICHT_GEPRUEFT statt Defaults."""
    fehlend = [f for f in sorted(BEWERTUNGSFELDER) if f not in eintrag]
    bewertung = {
        "id": eintrag["id"],
        "kategorie": eintrag["kategorie"],
        "evidenz_status": eintrag["evidenz_status"],
        "bewertungsfelder_vorhanden": sorted(set(BEWERTUNGSFELDER) - set(fehlend)),
        "lebenszyklus": "NICHT_GEPRUEFT",
        "begruendung": "UNVOLLSTAENDIGE_ANGABEN",
    }
    if fehlend or eintrag["evidenz_status"] != "BELEGT":
        # Fail-closed: unvollstaendige oder unbelegte Angaben klassifizieren
        # wir NICHT, wir melden nur die Luecke (UNKNOWN != PASS).
        return bewertung

    if eintrag.get("notfall_oder_gesundheit") is True:
        # Schutzregel Issue #276: Notfall-/Barrierefreiheits-/Gesundheitsfunktionen
        # werden NIE als RETIRE klassifiziert, egal was folgt.
        if not (eintrag.get("migration_verfuegbar") and eintrag.get("rollback_verfuegbar")):
            bewertung["lebenszyklus"] = "SUPPORTED"
            bewertung["begruendung"] = (
                "NOTFALL_ODER_GESUNDHEIT_GESCHUETZT_MIGRATION_ROLLBACK_FEHLT"
            )
            return bewertung
        bewertung["lebenszyklus"] = "SUPPORTED"
        bewertung["begruendung"] = (
            "NOTFALL_ODER_GESUNDHEIT_GESCHUETZT_MIGRATION_ROLLBACK_VERFUEGBAR"
        )
        return bewertung

    if eintrag.get("end_of_life_datum") is True:
        if not eintrag.get("migration_verfuegbar"):
            bewertung["lebenszyklus"] = "NICHT_GEPRUEFT"
            bewertung["begruendung"] = "EOL_OHNE_MIGRATIONSPLAN"
            return bewertung
        if not eintrag.get("rollback_verfuegbar"):
            bewertung["lebenszyklus"] = "NICHT_GEPRUEFT"
            bewertung["begruendung"] = "EOL_OHNE_ROLLBACK"
            return bewertung
        bewertung["lebenszyklus"] = "REPLACE"
        bewertung["begruendung"] = "EOL_MIT_MIGRATION_UND_ROLLBACK"
        return bewertung

    if eintrag.get("wartungslast") == "HOCH" and eintrag.get("abhaengigkeiten_aktiv") is False:
        bewertung["lebenszyklus"] = "RETIRE"
        bewertung["begruendung"] = "HOHE_WARTUNGSLAST_KEINE_AKTIVEN_ABHAENGIGKEITEN"
        return bewertung

    bewertung["lebenszyklus"] = "SUPPORTED"
    bewertung["begruendung"] = "KEINE_EOL_MELDUNG_ANGABEN_BELEGT"
    return bewertung


def bewerte_inventar(eintraege: Any) -> dict:
    """Bewertet eine Bestandsliste. Nur-lesend, fail-closed."""
    if not isinstance(eintraege, list):
        raise InventarFehler("INVENTAR_KEINE_LISTE")
    if not eintraege:
        raise InventarFehler("INVENTAR_LEER")
    validiert = [_validate_eintrag(e, i) for i, e in enumerate(eintraege)]
    bewertungen = [_bewerte_eintrag(e) for e in validiert]
    zaehler = {s: 0 for s in sorted(LIFECYCLE_STATUSSE)}
    for b in bewertungen:
        zaehler[b["lebenszyklus"]] += 1
    return {
        "schema": "v91.digitale_hygiene_inventar.v1",
        "n_eintraege": len(bewertungen),
        "lebenszyklus_zaehler": zaehler,
        "bewertungen": bewertungen,
        "grenzen": [
            "KLASSIFIKATION != EINGRIFF: keine Aenderung, keine Abschaltung",
            "INVENTAR != GESCANNTE_REALITAET: Vollstaendigkeit NICHT_GEPRUEFT",
            "AUFRUFER_ANGABEN != EIGENE_MESSUNG",
        ],
    }


def _self_check() -> dict:
    """Mini-Fixture: Mechanismus geprueft, reale Bestandsliste NICHT_GEPRUEFT."""
    demo = bewerte_inventar(
        [
            {
                "id": "demo-1",
                "kategorie": "SOFTWARE",
                "evidenz_status": "BELEGT",
                "end_of_life_datum": True,
                "wartungslast": "NIEDRIG",
                "abhaengigkeiten_aktiv": True,
                "notfall_oder_gesundheit": False,
                "migration_verfuegbar": True,
                "rollback_verfuegbar": True,
            },
            {
                "id": "demo-2",
                "kategorie": "DIENST",
                "evidenz_status": "UNBELEGT",
            },
        ]
    )
    ok = (
        demo["lebenszyklus_zaehler"]["REPLACE"] == 1
        and demo["lebenszyklus_zaehler"]["NICHT_GEPRUEFT"] == 1
    )
    return {
        "mechanismus": "getestet" if ok else "FEHLER",
        "reale_bestandsliste": "NICHT_GEPRUEFT",
    }


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(
        description="Digitale-Hygiene-Inventar (Issue #276, nur-lesend)"
    )
    parser.add_argument("--inventory", help="Pfad zu Inventar-JSON (Liste von Eintraegen)")
    parser.add_argument("--self-check", action="store_true")
    args = parser.parse_args(argv)

    if args.self_check:
        ergebnis = _self_check()
        print(json.dumps(ergebnis, sort_keys=True, separators=(",", ":"), ensure_ascii=True))
        return 0 if ergebnis["mechanismus"] == "getestet" else 2

    if not args.inventory:
        print("FEHLER: --inventory ODER --self-check angeben", file=sys.stderr)
        return 1
    try:
        roh = json.loads(pathlib.Path(args.inventory).read_text(encoding="utf-8"))
        ergebnis = bewerte_inventar(roh)
    except InventarFehler as fehler:
        print("FEHLER: %s" % fehler, file=sys.stderr)
        return 2
    print(json.dumps(ergebnis, sort_keys=True, separators=(",", ":"), ensure_ascii=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
