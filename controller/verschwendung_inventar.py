"""
V91-SYSTEM-HEADER (AGATHON-SEALED v2.4)
---------------------------------------------------------------------
STATUS: ACTIVE | VERIFICATION: REQUIRED (CLAIM != EVIDENCE)
AXIOM: Schöpfung dient dem Erhalt, der Regeneration und der Zukunft.
---------------------------------------------------------------------
Verschwendungs-Inventar (Issue #276, Faehigkeit 5: Waste
reduction). Nur-lesende Kandidaten-Erkennung: Duplikat-Systeme,
ungenutzte Dienste, unnötige Datenrückhaltung, vermeidbare
Abonnements, ineffiziente Ressourcennutzung und obsolete
Schnittstellen aus AUFRUFER_ANGABEN. KEIN Scan, KEIN Netz-Runtime,
KEINE Abschaltung, KEINE Deinstallation, KEIN Loeschen.

REUSE-Abgrenzung (NO_DUPLICATE_SYSTEMS):
- controller/digitale_hygiene_inventar.py bleibt ALLEINVERBINDLICH
  fuer die Lebenszyklus-Klassifikation (Faehigkeit 1); dieses Modul
  erzeugt KEINE Lebenszyklus-Verdicts, nur Verschwendungs-Kandidaten.
- controller/legacy_lifecycle_gate.py bleibt das Gate fuer JEDE
  REPLACE/ISOLATE/RETIRE-Aenderung (Faehigkeit 2); ein Kandidat aus
  diesem Modul ersetzt KEIN Gate-Verfahren.
- controller/file_count_guard.py bleibt Frueherkennung fuer
  Repository-Struktur; dieses Modul bewertet KEINE Repos-Dateien.
- controller/legacy_radar.py / controller/impact.py /
  controller/observer.py bleiben die Pfade fuer echte Messreihen;
  dieses Modul misst NICHTS selbst.

Verbindliche Regeln:
- CLAIM != EVIDENCE: Inventarangaben sind AUFRUFER_ANGABEN; ohne
  belegte Evidenz bleibt der Status NICHT_GEPRUEFT.
- UNKNOWN != PASS: fehlende Felder bleiben NICHT_GEPRUEFT,
  niemals 0 und niemals ein stiller Default (KEINE_IMPUTATION).
- KANDIDAT != ENTFERNUNG: die Ausgabe ist eine Kandidatenliste;
  jede Entfernung bleibt Betreiber-autorisiert NACH
  legacy_lifecycle_gate (Issue #276: lifecycle cost und service
  impact messen VOR Entfernung).
- MESSUNG_VOR_ENTFERNUNG: ein Kandidat ist nur dann VOLLSTAENDIG,
  wenn Nutzung, Lebenszyklus-Kosten UND Dienstauswirkung belegt sind.
- Notfall-/Barrierefreiheits-/Gesundheitsfunktionen sind NIE
  Kandidaten (Schutzregel Issue #276), in Tests verriegelt.
- KEIN weltweiter Griff: Bewertung gilt pro Node/Bestandsliste,
  keine Fernwirkung auf fremde Systeme.
"""
from __future__ import annotations

import argparse
import json
import sys
from typing import Any

KATEGORIEN = frozenset(
    {
        "DUPLIKAT_SYSTEM",
        "UNGENUTZTER_DIENST",
        "DATENRUECKHALT",
        "ABO",
        "INEFFIZIENTE_RESSOURCEN",
        "VERALTETE_SCHNITTSTELLE",
    }
)

EVIDENZ_STATUSSE = frozenset({"BELEGT", "UNBELEGT", "NICHT_GEPRUEFT"})

# Kandidaten-Feld: nur VOLLSTAENDIG oder NICHT_GEPRUEFT, kein PASS.
KANDIDAT_STATUSSE = frozenset({"VOLLSTAENDIG", "NICHT_GEPRUEFT"})

PFLICHTFELDER = frozenset({"id", "kategorie", "evidenz_status"})

# Felder, die nur mit BELEGT-Angaben in die Kandidaten-Pruefung fliessen.
BEWERTUNGSFELDER = frozenset(
    {
        "nutzung_letzte_90_tage_belegt",  # bool: Messung vorhanden
        "nutzung_letzte_90_tage",  # int >= 0: gemessene Nutzungsvorfaelle
        "lebenszyklus_kosten_belegt",  # bool: Kostenmessung vorhanden
        "dienstauswirkung_belegt",  # bool: Impact-Messung vorhanden
        "ersatz_oder_konsolidierung_verfuegbar",  # bool
        "rollback_verfuegbar",  # bool
        "notfall_oder_gesundheit",  # bool, Schutzregel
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
        raise InventarFehler(
            "PFLICHTFELDER_FEHLEN index=%d felder=%s" % (index, ",".join(fehlt))
        )
    if not isinstance(eintrag["id"], str) or not eintrag["id"].strip():
        raise InventarFehler("ID_UNGUELTIG index=%d" % index)
    if eintrag["kategorie"] not in KATEGORIEN:
        raise InventarFehler(
            "KATEGORIE_UNBEKANNT index=%d kategorie=%s"
            % (index, eintrag["kategorie"])
        )
    if eintrag["evidenz_status"] not in EVIDENZ_STATUSSE:
        raise InventarFehler(
            "EVIDENZ_UNGUELTIG index=%d evidenz=%s"
            % (index, eintrag["evidenz_status"])
        )
    for feld in sorted(set(eintrag) - PFLICHTFELDER):
        if feld not in BEWERTUNGSFELDER:
            raise InventarFehler(
                "UNBEKANNTES_FELD index=%d feld=%s" % (index, feld)
            )
    return eintrag


def _bewerte_eintrag(eintrag: dict) -> dict:
    """Kandidaten-Pruefung EINES Eintrags. NICHT_GEPRUEFT statt Defaults."""
    fehlend = [f for f in sorted(BEWERTUNGSFELDER) if f not in eintrag]
    bewertung = {
        "id": eintrag["id"],
        "kategorie": eintrag["kategorie"],
        "evidenz_status": eintrag["evidenz_status"],
        "bewertungsfelder_vorhanden": sorted(set(BEWERTUNGSFELDER) - set(fehlend)),
        "verschwendung_kandidat": "NICHT_GEPRUEFT",
        "begruendung": "UNVOLLSTAENDIGE_ANGABEN",
    }
    if fehlend or eintrag["evidenz_status"] != "BELEGT":
        # Fail-closed: unvollstaendige oder unbelegte Angaben ergeben
        # KEINEN Kandidaten, nur die gemeldete Luecke (UNKNOWN != PASS).
        return bewertung

    if eintrag.get("notfall_oder_gesundheit") is True:
        # Schutzregel Issue #276: Notfall-/Barrierefreiheits-/
        # Gesundheitsfunktionen sind NIE Verschwendungs-Kandidaten.
        bewertung["begruendung"] = "NOTFALL_ODER_GESUNDHEIT_GESCHUETZT"
        return bewertung

    messungen_vollstaendig = (
        eintrag.get("nutzung_letzte_90_tage_belegt") is True
        and eintrag.get("lebenszyklus_kosten_belegt") is True
        and eintrag.get("dienstauswirkung_belegt") is True
    )
    if not messungen_vollstaendig:
        # Issue #276 Faehigkeit 5: lifecycle cost und service impact
        # messen VOR Entfernung - ungemessen bleibt NICHT_GEPRUEFT.
        bewertung["begruendung"] = "MESSUNG_VOR_ENTFERNUNG_FEHLT"
        return bewertung

    nutzung = eintrag.get("nutzung_letzte_90_tage")
    if not isinstance(nutzung, int) or isinstance(nutzung, bool) or nutzung < 0:
        bewertung["begruendung"] = "NUTZUNGSMESSUNG_UNGUELTIG"
        return bewertung

    if nutzung > 0:
        bewertung["begruendung"] = "NUTZUNG_VORHANDEN_KEIN_KANDIDAT"
        return bewertung

    if not (
        eintrag.get("ersatz_oder_konsolidierung_verfuegbar") is True
        and eintrag.get("rollback_verfuegbar") is True
    ):
        bewertung["begruendung"] = "KEIN_ERSATZ_ODER_ROLLBACK"
        return bewertung

    bewertung["verschwendung_kandidat"] = "VOLLSTAENDIG"
    bewertung["begruendung"] = (
        "NUTZUNG_NULL_MESSUNGEN_BELEGT_ERSATZ_ROLLBACK_VERFUEGBAR"
    )
    return bewertung


def bewerte_inventar(eintraege: Any) -> dict:
    """Bewertet eine Bestandsliste. Nur-lesend, fail-closed."""
    if not isinstance(eintraege, list):
        raise InventarFehler("INVENTAR_KEINE_LISTE")
    if not eintraege:
        raise InventarFehler("INVENTAR_LEER")
    validiert = [_validate_eintrag(e, i) for i, e in enumerate(eintraege)]
    bewertungen = [_bewerte_eintrag(e) for e in validiert]
    zaehler = {s: 0 for s in sorted(KANDIDAT_STATUSSE)}
    for b in bewertungen:
        zaehler[b["verschwendung_kandidat"]] += 1
    return {
        "schema": "v91.verschwendung_inventar.v1",
        "n_eintraege": len(bewertungen),
        "kandidaten_zaehler": zaehler,
        "bewertungen": bewertungen,
        "grenzen": [
            "KANDIDAT != ENTFERNUNG: keine Aenderung, keine Abschaltung",
            "MESSUNG_VOR_ENTFERNUNG: ungemessen bleibt NICHT_GEPRUEFT",
            "INVENTAR != GESCANNTE_REALITAET: Vollstaendigkeit NICHT_GEPRUEFT",
            "AUFRUFER_ANGABEN != EIGENE_MESSUNG",
        ],
    }


def _self_check() -> dict:
    """Mini-Fixture: Mechanismus geprueft, reale Bestandsliste NICHT_GEPRUEFT."""
    demo = bewerte_inventar(
        [
            {
                "id": "demo-abo-1",
                "kategorie": "ABO",
                "evidenz_status": "BELEGT",
                "nutzung_letzte_90_tage_belegt": True,
                "nutzung_letzte_90_tage": 0,
                "lebenszyklus_kosten_belegt": True,
                "dienstauswirkung_belegt": True,
                "ersatz_oder_konsolidierung_verfuegbar": True,
                "rollback_verfuegbar": True,
                "notfall_oder_gesundheit": False,
            },
            {
                "id": "demo-dienst-1",
                "kategorie": "UNGENUTZTER_DIENST",
                "evidenz_status": "UNBELEGT",
            },
        ]
    )
    ok = (
        demo["kandidaten_zaehler"]["VOLLSTAENDIG"] == 1
        and demo["kandidaten_zaehler"]["NICHT_GEPRUEFT"] == 1
    )
    return {
        "mechanismus": "getestet" if ok else "FEHLER",
        "reale_bestandsliste": "NICHT_GEPRUEFT",
    }


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(
        description="Verschwendungs-Inventar (Issue #276 Faehigkeit 5, nur-lesend)"
    )
    parser.add_argument(
        "--inventory", help="Pfad zu Inventar-JSON (Liste von Eintraegen)"
    )
    parser.add_argument("--self-check", action="store_true")
    args = parser.parse_args(argv)

    if args.self_check:
        ergebnis = _self_check()
        print(json.dumps(ergebnis, sort_keys=True, separators=(",", ":")))
        return 0 if ergebnis["mechanismus"] == "getestet" else 1

    if not args.inventory:
        parser.error("--inventory oder --self-check erforderlich")
        return 2

    try:
        with open(args.inventory, "r", encoding="utf-8") as f:
            eintraege = json.load(f)
        ergebnis = bewerte_inventar(eintraege)
    except InventarFehler as e:
        print(json.dumps({"fehler": str(e)}, sort_keys=True, separators=(",", ":")))
        return 2
    except (OSError, ValueError) as e:
        print(
            json.dumps(
                {"fehler": "EINGABE_UNGUELTIG", "detail": str(e)},
                sort_keys=True,
                separators=(",", ":"),
            )
        )
        return 2
    print(json.dumps(ergebnis, sort_keys=True, separators=(",", ":")))
    return 0


if __name__ == "__main__":
    sys.exit(main())
