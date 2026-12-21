"""
V91-SYSTEM-HEADER (AGATHON-SEALED v2.4)
---------------------------------------------------------------------
STATUS: ACTIVE | VERIFICATION: REQUIRED (CLAIM != EVIDENCE)
AXIOM: Schöpfung dient dem Erhalt, der Regeneration und der Zukunft.
---------------------------------------------------------------------
Legacy-Lifecycle-Gate (Issue #276, Faehigkeit 2: Legacy lifecycle).
Nur-lesendes Pruef-Gate fuer geplante Lifecycle-Aenderungen
(REPLACE/ISOLATE/RETIRE) an Bestandskomponenten. Das Gate
entscheidet NUR, ob ein Antrag formal GENEHMIGUNGSFAEHIG ist;
es fuehrt KEINE Aenderung aus (AUTORISIERUNG != DURCHFUEHRUNG),
schaltet NICHTS ab, greift NICHT auf fremde Systeme zu.

REUSE-Abgrenzung (NO_DUPLICATE_SYSTEMS):
- controller/digitale_hygiene_inventar.py bleibt ALLEINVERBINDLICH
  fuer die Klassifikation von Bestandslisten (Faehigkeit 1);
  dieses Modul REUSE-NUTZT klassifiziere() und bewerte_inventar()
  und prueft NUR die Aenderungsnachweise des Issues #276.
- controller/governance_gate.py bleibt der Pfad fuer
  Governance-Entscheidungen; dieses Modul ist ein reines
  Formales-Nachweis-Gate ohne Entscheidungskompetenz.

Verbindliche Regeln (Issue #276 Faehigkeit 2, wortgetreu):
- Vor jeder Aenderung erforderlich: owner, dependency map
  (abhaengigkeits_karte), risk assessment (risiko_bewertung),
  migration plan (migrationsplan), rollback, continuity check.
  Fehlt EIN Nachweis oder ist er nicht BELEGT -> NICHT_GEPRUEFT,
  NIEMALS ein stiller Default (UNKNOWN != PASS, KEINE_IMPUTATION).
- Never blindly disable emergency, accessibility, healthcare,
  energy, transport, payment or other critical services:
  notfall_oder_gesundheit BELEGT True -> RETIRE wird VERWEIGERT.
- RETIRE zusaetzlich nur bei BELEGTEN inaktiven Abhaengigkeiten.
- GENEHMIGUNGSFAEHIG != GENEHMIGT != DURCHGEFUEHRT: jede reale
  Aenderung bleibt Betreiber-autorisiert je Aktion (Allowlist).
"""
from __future__ import annotations

import argparse
import json
import pathlib
import sys
from typing import Any

try:
    from .digitale_hygiene_inventar import (
        InventarFehler,
        bewerte_inventar,
    )
except ImportError:  # pragma: no cover - direkter Aufruf als Skript
    from digitale_hygiene_inventar import (  # type: ignore
        InventarFehler,
        bewerte_inventar,
    )

Aktionen = frozenset({"REPLACE", "ISOLATE", "RETIRE"})
EVIDENZ_STATUSSE = frozenset({"BELEGT", "UNBELEGT", "NICHT_GEPRUEFT"})

# Issue #276 Faehigkeit 2: Pflichtnachweise VOR jeder Aenderung.
NACHWEISE = (
    "owner",
    "abhaengigkeits_karte",
    "risiko_bewertung",
    "migrationsplan",
    "rollback_plan",
    "continuity_check",
)

ANTRAG_PFLICHTFELDER = frozenset(
    {"id", "kategorie", "evidenz_status", "notfall_oder_gesundheit", "aktion"}
)
ANTRAG_ERLAUBTE_FELDER = frozenset(
    set(ANTRAG_PFLICHTFELDER)
    | set(NACHWEISE)
    | {"abhaengigkeiten_aktiv", "begruendung"}
)


class AntragFehler(ValueError):
    """Fail-closed Signal fuer ungueltige Lifecycle-Antraege."""


def _validiere_antrag(antrag: Any, index: int) -> dict:
    """Validiert EINEN Antrag fail-closed."""
    if not isinstance(antrag, dict):
        raise AntragFehler("ANTRAG_KEIN_OBJEKT index=%d" % index)
    fehlt = [f for f in sorted(ANTRAG_PFLICHTFELDER) if f not in antrag]
    if fehlt:
        raise AntragFehler(
            "ANTRAG_PFLICHTFELDER_FEHLEN index=%d felder=%s"
            % (index, ",".join(fehlt))
        )
    if not isinstance(antrag["id"], str) or not antrag["id"].strip():
        raise AntragFehler("ANTRAG_ID_UNGUELTIG index=%d" % index)
    if antrag["aktion"] not in Aktionen:
        raise AntragFehler(
            "AKTION_UNGUELTIG index=%d aktion=%s" % (index, antrag["aktion"])
        )
    if antrag["evidenz_status"] not in EVIDENZ_STATUSSE:
        raise AntragFehler(
            "EVIDENZ_UNGUELTIG index=%d evidenz=%s"
            % (index, antrag["evidenz_status"])
        )
    if not isinstance(antrag["notfall_oder_gesundheit"], bool):
        raise AntragFehler("NOTFALL_KEIN_BOOLEAN index=%d" % index)
    unbekannt = sorted(set(antrag) - ANTRAG_ERLAUBTE_FELDER)
    if unbekannt:
        raise AntragFehler(
            "ANTRAG_UNBEKANNTES_FELD index=%d felder=%s"
            % (index, ",".join(unbekannt))
        )
    for nachweis in NACHWEISE:
        if nachweis in antrag:
            n = antrag[nachweis]
            if not isinstance(n, dict):
                raise AntragFehler(
                    "NACHWEIS_KEIN_OBJEKT index=%d nachweis=%s"
                    % (index, nachweis)
                )
            if n.get("evidenz_status") not in EVIDENZ_STATUSSE:
                raise AntragFehler(
                    "NACHWEIS_EVIDENZ_UNGUELTIG index=%d nachweis=%s"
                    % (index, nachweis)
                )
    return antrag


def _fehlende_nachweise(antrag: dict) -> list:
    """Alle Pflichtnachweise, die fehlen oder nicht BELEGT sind."""
    fehlend = []
    for nachweis in NACHWEISE:
        n = antrag.get(nachweis)
        if not isinstance(n, dict) or n.get("evidenz_status") != "BELEGT":
            fehlend.append(nachweis)
    return fehlend


def pruefe_antrag(antrag: Any) -> dict:
    """Prueft EINEN Lifecycle-Antrag. Nur-lesend, fail-closed."""
    antrag = _validiere_antrag(antrag, 0)

    # REUSE Faehigkeit 1: die Bestandsklassifikation muss existieren
    # und konsistent sein (KLASSIFIKATION bleibt beim Inventar-Modul).
    inventar_ergebnis = bewerte_inventar(
        [
            {
                "id": antrag["id"],
                "kategorie": antrag["kategorie"],
                "evidenz_status": antrag["evidenz_status"],
                "notfall_oder_gesundheit": antrag["notfall_oder_gesundheit"],
                "abhaengigkeiten_aktiv": antrag.get("abhaengigkeiten_aktiv"),
            }
        ]
    )
    klassifikation = inventar_ergebnis["bewertungen"][0]["lebenszyklus"]

    ergebnis = {
        "schema": "v91.legacy_lifecycle_gate.v1",
        "id": antrag["id"],
        "aktion": antrag["aktion"],
        "inventar_lebenszyklus": klassifikation,
        "entscheidung": "NICHT_GEPRUEFT",
        "fehlende_nachweise": [],
        "begruendung": "",
        "grenzen": [
            "GENEHMIGUNGSFAEHIG != GENEHMIGT != DURCHGEFUEHRT",
            "ANTRAG != GESCANNTE_REALITAET",
            "AUTORISIERUNG != DURCHFUEHRUNG: reale Aenderung nur Betreiber",
        ],
    }

    # Schutzregel: kritische Dienste werden NIE zur Abschaltung freigegeben.
    if antrag["aktion"] == "RETIRE" and antrag["notfall_oder_gesundheit"] is True:
        ergebnis["entscheidung"] = "VERWEIGERT"
        ergebnis["begruendung"] = (
            "NOTFALL_ODER_GESUNDHEIT_RETIRE_VERWEIGERT"
        )
        return ergebnis

    fehlend = _fehlende_nachweise(antrag)
    if antrag["evidenz_status"] != "BELEGT":
        fehlend = sorted(set(fehlend) | {"evidenz_status"})
    if fehlend:
        ergebnis["fehlende_nachweise"] = fehlend
        ergebnis["begruendung"] = "NACHWEISE_FEHLEN_ODER_UNBELEGT"
        return ergebnis

    if antrag["aktion"] == "RETIRE":
        abh = antrag.get("abhaengigkeiten_aktiv")
        if abh is not False:
            ergebnis["begruendung"] = "RETIRE_NUR_BEI_BELEGT_INAKTIVEN_ABHAENGIGKEITEN"
            ergebnis["fehlende_nachweise"] = ["abhaengigkeiten_aktiv"]
            return ergebnis

    ergebnis["entscheidung"] = "GENEHMIGUNGSFAEHIG"
    ergebnis["begruendung"] = "ALLE_NACHWEISE_BELEGT"
    return ergebnis


def pruefe_antraege(antraege: Any) -> dict:
    """Prueft eine Liste von Lifecycle-Antraegen."""
    if not isinstance(antraege, list):
        raise AntragFehler("ANTRAEGE_KEINE_LISTE")
    if not antraege:
        raise AntragFehler("ANTRAEGE_LEER")
    ergebnisse = []
    for i, a in enumerate(antraege):
        ergebnisse.append(pruefe_antrag(_validiere_antrag(a, i)))
    zaehler = {"GENEHMIGUNGSFAEHIG": 0, "NICHT_GEPRUEFT": 0, "VERWEIGERT": 0}
    for e in ergebnisse:
        zaehler[e["entscheidung"]] += 1
    return {
        "schema": "v91.legacy_lifecycle_gate.v1",
        "n_antraege": len(ergebnisse),
        "entscheidungs_zaehler": zaehler,
        "ergebnisse": ergebnisse,
    }


def _self_check() -> dict:
    """Mini-Fixture: Mechanismus geprueft, reale Antraege NICHT_GEPRUEFT."""
    demo = pruefe_antraege(
        [
            {
                "id": "demo-alt-software",
                "kategorie": "SOFTWARE",
                "evidenz_status": "BELEGT",
                "notfall_oder_gesundheit": False,
                "abhaengigkeiten_aktiv": True,
                "aktion": "ISOLATE",
                "owner": {"evidenz_status": "BELEGT"},
                "abhaengigkeits_karte": {"evidenz_status": "BELEGT"},
                "risiko_bewertung": {"evidenz_status": "BELEGT"},
                "migrationsplan": {"evidenz_status": "BELEGT"},
                "rollback_plan": {"evidenz_status": "BELEGT"},
                "continuity_check": {"evidenz_status": "BELEGT"},
            },
            {
                "id": "demo-notfalldienst",
                "kategorie": "DIENST",
                "evidenz_status": "BELEGT",
                "notfall_oder_gesundheit": True,
                "aktion": "RETIRE",
                "owner": {"evidenz_status": "BELEGT"},
                "abhaengigkeits_karte": {"evidenz_status": "BELEGT"},
                "risiko_bewertung": {"evidenz_status": "BELEGT"},
                "migrationsplan": {"evidenz_status": "BELEGT"},
                "rollback_plan": {"evidenz_status": "BELEGT"},
                "continuity_check": {"evidenz_status": "BELEGT"},
            },
            {
                "id": "demo-unbelegt",
                "kategorie": "PROTOKOLL",
                "evidenz_status": "UNBELEGT",
                "notfall_oder_gesundheit": False,
                "aktion": "REPLACE",
            },
        ]
    )
    z = demo["entscheidungs_zaehler"]
    ok = (
        z["GENEHMIGUNGSFAEHIG"] == 1
        and z["VERWEIGERT"] == 1
        and z["NICHT_GEPRUEFT"] == 1
    )
    return {
        "mechanismus": "getestet" if ok else "FEHLER",
        "reale_antraege": "NICHT_GEPRUEFT",
    }


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(
        description="Legacy-Lifecycle-Gate (Issue #276, nur-lesend)"
    )
    parser.add_argument("--antraege", help="Pfad zu Antrags-JSON (Liste)")
    parser.add_argument("--self-check", action="store_true")
    args = parser.parse_args(argv)

    if args.self_check:
        ergebnis = _self_check()
        print(
            json.dumps(
                ergebnis, sort_keys=True, separators=(",", ":"), ensure_ascii=True
            )
        )
        return 0 if ergebnis["mechanismus"] == "getestet" else 2

    if not args.antraege:
        print("FEHLER: --antraege ODER --self-check angeben", file=sys.stderr)
        return 1
    try:
        roh = json.loads(pathlib.Path(args.antraege).read_text(encoding="utf-8"))
        ergebnis = pruefe_antraege(roh)
    except (AntragFehler, InventarFehler) as fehler:
        print("FEHLER: %s" % fehler, file=sys.stderr)
        return 2
    print(json.dumps(ergebnis, sort_keys=True, separators=(",", ":"), ensure_ascii=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
