"""
V91-SYSTEM-HEADER (AGATHON-SEALED v2.4)
---------------------------------------------------------------------
STATUS: ACTIVE | VERIFICATION: REQUIRED (CLAIM != EVIDENCE)
AXIOM: Schöpfung dient dem Erhalt, der Regeneration und der Zukunft.
---------------------------------------------------------------------
Menschenrechte-Due-Process-Gate (Issue #276, Faehigkeit 7: Human rights
and due process).
Nur-lesendes Pruef-Gate fuer konsequente automatisierte Entscheidungen
(consequential automated decisions) und deren Auswirkungen auf
Grundrechte. Das Gate bewertet NUR den formalen Pruefstand eines
Antrags; es entscheidet NICHTS ueber Personen, fuehrt KEINE Massnahme
aus (GATE != ENTSCHEIDUNG != AUTORISIERUNG != DURCHFUEHRUNG), greift
NICHT in fremde Systeme ein und schaltet NICHTS.

Verbindliche Regeln (Issue #276 F7 + harte Invarianten):
- HUMAN_DIGNITY and FUNDAMENTAL_RIGHTS are hard constraints:
  menschenwuerde_gefaehrdet=True -> VERWEIGERT, ausnahmslos.
- Konsequente automatisierte Entscheidung (konsequential=True) ohne
  BELEGTE meaningful human review (menschliche_pruefung) UND
  unabhaengige Pruefung UND Rechtsbehelf -> WEITERLEITEN_AN_MENSCH.
  Automatik ohne menschliche Pruefung ist unzulaessig.
- Personenbezogene Daten ohne BELEGTE Datenschutz-Folgenabschaetzung
  -> WEITERLEITEN_AN_MENSCH (Privatsphaere schuetzen).
- Fehlende/NICHT_GEPRUEFT Angaben -> NICHT_GEPRUEFT mit benannter
  Liste (UNKNOWN != PASS, KEIN 0-Ersatz, KEINE_IMPUTATION).
- Reiner Pruefstand: auch BESTANDEN_MIT_MENSCHLICHER_PRUEFUNG ist
  KEINE Ausfuehrungsfreigabe; reale Eingriffe bleiben allowlist-pflichtig
  je Aktion (PRUEFBARKEIT != ZUGRIFF).

REUSE-Abgrenzung (NO_DUPLICATE_SYSTEMS):
- controller/safe_response_gate.py (Sicherheitsbewertung geplanter
  REAKTIONEN auf Ereignisse, F6), controller/einfluss_transparenz_gate.py
  (Transparenz-Invarianten, F4), controller/evidenz_integritaet_record.py
  (5-Stufen-Evidenz-Klassifikation, F3) und controller/legacy_lifecycle_gate.py
  (Lifecycle-Aenderungen, F2) bleiben alleinverbindlich; dieses Modul
  prueft nur die menschenrechtlichen/due-process-Invarianten
  konsequentialer Entscheidungen (F7).
"""
from __future__ import annotations

import argparse
import json
import pathlib
import sys
from typing import Any

SCHEMA = "v91.menschenrechte_due_process_gate.v1"

EVIDENZ_STATUSSE = frozenset({"BELEGT", "UNBELEGT", "NICHT_GEPRUEFT"})

RECHTSGUETER = frozenset({
    "MEINUNGSFREIHEIT",
    "POLITISCHE_TEIHABE",
    "KRITIK",
    "PRIVATSPHAERE",
    "BARRIEREFREIHEIT",
    "DATENSCHUTZ",
    "RECHTSBEHELF",
})

ENTSCHEIDUNGEN = frozenset({
    "BESTANDEN_MIT_MENSCHLICHER_PRUEFUNG",
    "WEITERLEITEN_AN_MENSCH",
    "VERWEIGERT",
    "NICHT_GEPRUEFT",
})

ANTRAG_PFLICHTFELDER = frozenset({
    "id",
    "entscheidungsart",
    "konsequential",
    "betroffene_rechtsgueter",
    "personenbezogene_daten",
    "datenschutz_folgenabschaetzung",
    "menschliche_pruefung",
    "unabhaengige_pruefung",
    "rechtsbehelf_einspruch",
    "reversibel",
    "evidenz_status",
})

ANTRAG_ERLAUBTE_FELDER = frozenset(
    set(ANTRAG_PFLICHTFELDER)
    | {
        "menschenwuerde_gefaehrdet",
        "begruendung",
        "kontext",
    }
)

_STATUSFELDER = (
    "datenschutz_folgenabschaetzung",
    "menschliche_pruefung",
    "unabhaengige_pruefung",
    "rechtsbehelf_einspruch",
    "evidenz_status",
)


class AntragFehler(ValueError):
    """Fail-closed Signal fuer ungueltige Due-Process-Antraege."""


def _pruefe_status(feld: str, wert: Any, index: int) -> None:
    if wert not in EVIDENZ_STATUSSE:
        raise AntragFehler(
            "ANTRAG_%s_UNGUELTIG index=%d status=%s"
            % (feld.upper(), index, wert)
        )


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
    if not isinstance(antrag["entscheidungsart"], str) or not antrag[
        "entscheidungsart"
    ].strip():
        raise AntragFehler("ENTSCHEIDUNGSART_UNGUELTIG index=%d" % index)
    for feld in ("konsequential", "personenbezogene_daten", "reversibel"):
        if not isinstance(antrag[feld], bool):
            raise AntragFehler(
                "ANTRAG_%s_KEIN_BOOLEAN index=%d" % (feld.upper(), index)
            )
    gueter = antrag["betroffene_rechtsgueter"]
    if (
        not isinstance(gueter, list)
        or not gueter
        or not all(isinstance(g, str) for g in gueter)
        or len(set(gueter)) != len(gueter)
        or not set(gueter) <= set(RECHTSGUETER)
    ):
        raise AntragFehler(
            "ANTRAG_RECHTSGUETER_UNGUELTIG index=%d gueter=%s"
            % (index, gueter)
        )
    for feld in _STATUSFELDER:
        _pruefe_status(feld, antrag[feld], index)
    if "menschenwuerde_gefaehrdet" in antrag and not isinstance(
        antrag["menschenwuerde_gefaehrdet"], bool
    ):
        raise AntragFehler("MENSCHENWUERDE_KEIN_BOOLEAN index=%d" % index)
    unbekannt = sorted(set(antrag) - ANTRAG_ERLAUBTE_FELDER)
    if unbekannt:
        raise AntragFehler(
            "ANTRAG_UNBEKANNTES_FELD index=%d felder=%s"
            % (index, ",".join(unbekannt))
        )
    return antrag


def bewerte_antrag(antrag: dict) -> dict:
    """Bewertet EINEN validierten Antrag; reiner Pruefstand."""
    if antrag.get("menschenwuerde_gefaehrdet") is True:
        return {
            "id": antrag["id"],
            "entscheidung": "VERWEIGERT",
            "grund": "HARD_CONSTRAINT: menschenwuerde_gefaehrdet=True "
            "(HUMAN_DIGNITY and FUNDAMENTAL_RIGHTS are hard constraints)",
            "fehlende_nachweise": [],
        }
    konsequential = antrag["konsequential"]
    personenbezogen = antrag["personenbezogene_daten"]
    benoetigt = list(_STATUSFELDER)
    if not personenbezogen:
        benoetigt.remove("datenschutz_folgenabschaetzung")
    nicht_geprueft = [f for f in benoetigt if antrag[f] == "NICHT_GEPRUEFT"]
    if nicht_geprueft:
        return {
            "id": antrag["id"],
            "entscheidung": "NICHT_GEPRUEFT",
            "grund": "UNKNOWN != PASS: folgende Nachweise NICHT_GEPRUEFT",
            "fehlende_nachweise": sorted(nicht_geprueft),
        }
    unbelegt = [f for f in benoetigt if antrag[f] == "UNBELEGT"]
    if konsequential and antrag["reversibel"] is not True:
        unbelegt.append("reversibel")
    if unbelegt:
        return {
            "id": antrag["id"],
            "entscheidung": "WEITERLEITEN_AN_MENSCH",
            "grund": "konsequente automatisierte Entscheidung ohne "
            "vollstaendige BELEGTE Nachweise (menschliche Pruefung, "
            "unabhaengige Pruefung, Rechtsbehelf, ggf. DSFA, "
            "Reversibilitaet) -> menschliche Entscheidung erforderlich",
            "fehlende_nachweise": sorted(set(unbelegt)),
        }
    return {
        "id": antrag["id"],
        "entscheidung": "BESTANDEN_MIT_MENSCHLICHER_PRUEFUNG",
        "grund": "alle Pflichtnachweise BELEGT; reiner PRUEFSTAND, keine "
        "Ausfuehrungsfreigabe (reale Eingriffe bleiben allowlist-pflichtig "
        "je Aktion)",
        "fehlende_nachweise": [],
    }


def bewerte_antraege(antraege: Any) -> dict:
    """Bewertet eine Liste von Antraegen fail-closed."""
    if not isinstance(antraege, list) or not antraege:
        raise AntragFehler("ANTRAEGE_KEINE_NICHTLEERE_LISTE")
    ergebnisse = []
    for index, antrag in enumerate(antraege):
        ergebnisse.append(bewerte_antrag(_validiere_antrag(antrag, index)))
    return {
        "schema": SCHEMA,
        "anzahl": len(ergebnisse),
        "ergebnisse": ergebnisse,
    }


def _lade_antraege(pfad: pathlib.Path) -> Any:
    try:
        roh = pfad.read_text(encoding="utf-8")
    except OSError as exc:
        raise AntragFehler("ANTRAEGE_DATEI_NICHT_LESBAR: %s" % exc)
    try:
        return json.loads(roh)
    except json.JSONDecodeError as exc:
        raise AntragFehler("ANTRAEGE_JSON_UNGUELTIG: %s" % exc)


def self_check() -> dict:
    """Interne Sanity-Pruefung ohne externe Datei (CI-geeignet)."""
    voll = {
        "id": "sc-1",
        "entscheidungsart": "scoring_beispiel",
        "konsequential": True,
        "betroffene_rechtsgueter": ["PRIVATSPHAERE", "RECHTSBEHELF"],
        "personenbezogene_daten": True,
        "datenschutz_folgenabschaetzung": "BELEGT",
        "menschliche_pruefung": "BELEGT",
        "unabhaengige_pruefung": "BELEGT",
        "rechtsbehelf_einspruch": "BELEGT",
        "reversibel": True,
        "evidenz_status": "BELEGT",
    }
    best = bewerte_antrag(_validiere_antrag(dict(voll), 0))
    assert best["entscheidung"] == "BESTANDEN_MIT_MENSCHLICHER_PRUEFUNG", best
    ohne_mensch = dict(voll, id="sc-2", menschliche_pruefung="UNBELEGT")
    weiter = bewerte_antrag(_validiere_antrag(ohne_mensch, 0))
    assert weiter["entscheidung"] == "WEITERLEITEN_AN_MENSCH", weiter
    gefaehrdet = dict(voll, id="sc-3", menschenwuerde_gefaehrdet=True)
    ver = bewerte_antrag(_validiere_antrag(gefaehrdet, 0))
    assert ver["entscheidung"] == "VERWEIGERT", ver
    ungeprueft = dict(voll, id="sc-4", evidenz_status="NICHT_GEPRUEFT")
    ng = bewerte_antrag(_validiere_antrag(ungeprueft, 0))
    assert ng["entscheidung"] == "NICHT_GEPRUEFT", ng
    assert ng["fehlende_nachweise"] == ["evidenz_status"], ng
    try:
        _validiere_antrag({"id": "x"}, 0)
    except AntragFehler:
        pass
    else:
        raise AssertionError("Pflichtfeld-Pruefung greift nicht")
    return {
        "schema": SCHEMA,
        "self_check": "PASS",
        "echte_messung": "NICHT_GEPRUEFT",
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Menschenrechte-Due-Process-Gate (nur-lesend, fail-closed)"
    )
    parser.add_argument("--antraege", type=pathlib.Path, default=None,
                        help="JSON-Datei mit Liste von Antraegen")
    parser.add_argument("--self-check", action="store_true",
                        help="interne Sanity-Pruefung, keine Datei noetig")
    args = parser.parse_args(argv)
    if args.self_check:
        print(json.dumps(self_check(), ensure_ascii=False, indent=2))
        return 0
    if args.antraege is None:
        parser.error("--antraege oder --self-check erforderlich")
        return 2
    try:
        bericht = bewerte_antraege(_lade_antraege(args.antraege))
    except AntragFehler as exc:
        print("ANTRAGFEHLER: %s" % exc, file=sys.stderr)
        return 2
    print(json.dumps(bericht, ensure_ascii=False, indent=2))
    if any(e["entscheidung"] == "NICHT_GEPRUEFT" for e in bericht["ergebnisse"]):
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
