#!/usr/bin/env python3
"""
V91-SYSTEM-HEADER (AGATHON-SEALED v2.4)
---------------------------------------------------------------------
STATUS: ACTIVE | VERIFICATION: REQUIRED (CLAIM != EVIDENCE)
AXIOM: Schöpfung dient dem Erhalt, der Regeneration und der Zukunft.
---------------------------------------------------------------------
Verbund-Stufen-Audit (Verbund-Vertrag #590, ANHANG Abschnitt 10;
Auftrag: "Jede Stufe ist separat zu implementieren und zu
verifizieren. Nicht implementierte Stufen bleiben sichtbar offen.").

Dieses Modul PRUEFT den Stufenplan A-E gegen den echten Bestand:
Es mappt jede Stufe auf ihre Evidenz-Bausteine (Modul + zugehoerige
Testdatei), zaehlt AST-basiert die Test-Funktionen und faellt je
Stufe ein ehrliches Verdikt:

- BELEGT            : alle Evidenz-Bausteine vorhanden, je > 0
                     Test-Funktionen, keine bekannte Luecke.
- TEILWEISE_BELEGT  : Evidenz vorhanden, aber Luecken bleiben offen
                     (fehlende Bausteine oder dokumentierte Luecke).
- NICHT_GEFUNDEN    : kein einziger Evidenz-Baustein im gescannten
                     Pfad. NICHT_GEFUNDEN != NICHT_EXISTIERT.
- EXTERN_BELEGT     : kein interner Baustein im Core-Baum, aber eine
                     geladene, schema-validierte Quer-Repo-Evidenz
                     (docs/V91-VERBUND-EXTERN-EVIDENZ.json).
                     EXTERN_BELEGT != INTERN_VERIFIZIERT: der Audit
                     zaehlt KEINE fremden Baeume nach, er nimmt die
                     review-pinneden Angaben als ANGABE auf; jede
                     Angabe nennt Repo, Modul, Testdatei, Referenz,
                     Stand-SHA und Pruefdatum (CLAIM != EVIDENCE bleibt
                     beim Pruefenden, LLM-PRUEFUNG != UNABHAENGIGE-PRUEFUNG).

Disziplin (fail-closed):
- AUDIT != LAUFZEIT: Der Audit sagt NICHTS darueber aus, ob eine
  Stufe IRGENDWO laeuft; er prueft nur Bestand + Tests am Pfad.
  BESTAND != BETRIEB, SCRIPTED != RUNNING.
- NICHT_GEFUNDEN != NICHT_EXISTIERT: ausserhalb des gescannten
  Pfads (andere Repos, private Instanzen) bleibt alles UNKNOWN.
- KEIN Netz, KEIN Daemon, KEINE Schreiboperation, KEIN Merge:
  dieses Modul entscheidet nichts und vollstreckt nichts.
- LUECKEN BLEIBEN OFFEN: dokumentierte Luecken werden NICHT als
  erledigt dargestellt (STATUS_OFFEN ist ein gueltiges Ergebnis).

Ehrliche Grenzen:
- Der Stufenplan-Kanon liegt allein in
  docs/V91-BASIC-NEEDS-PEACE-RESOURCE-STEWARDSHIP-ANHANG.md;
  dieses Modul PRAEFERT keine eigenen Stufen-Definitionen nach
  (KANON != CODE), es verweist nur.
- Die Evidenz-Map ist ein Stand und altert mit jedem Commit
  (Messtand = Lookup-Zeitpunkt des Aufrufers).
"""
from __future__ import annotations

import argparse
import ast
import json
import os
import sys
from typing import Any, Dict, List, Mapping, Optional, Tuple

VERSION = "v91.verbund_stufen_audit.v4"

EXTERN_EVIDENZ_DATEI = "docs/V91-VERBUND-EXTERN-EVIDENZ.json"
EXTERN_EVIDENZ_SCHEMA = "v91.verbund_extern_evidenz.v1"
EXTERN_ERLAUBTE_STUFEN = frozenset({"A", "B", "C", "D", "E"})

KANON_VERWEIS = "docs/V91-BASIC-NEEDS-PEACE-RESOURCE-STEWARDSHIP-ANHANG.md"

# Stufe -> (Kurzbeschreibung, Evidenz-Bausteine [(Modul, Testdatei)],
#           bekannte Luecken)
STUFEN: Tuple[Tuple[str, str, Tuple[Tuple[str, str], ...], Tuple[str, ...]], ...] = (
    (
        "A",
        "lokaler aktiver Zyklus",
        (
            ("controller/verbund_arbeitszyklus.py",
             "tests/test_verbund_arbeitszyklus.py"),
        ),
        (),
    ),
    (
        "B",
        "freiwillige Peer-Koordination",
        (
            ("controller/peer_directory.py", "tests/test_peer_directory.py"),
            ("controller/signed_manifest.py", "tests/test_signed_manifest.py"),
            ("controller/capability_intake.py", "tests/test_capability_intake.py"),
            ("controller/peer_sync.py", "tests/test_peer_sync.py"),
            ("controller/verbund_peer_eingang.py",
             "tests/test_verbund_peer_eingang.py"),
            # Ehrlichkeitsfix (Richtung 2, Vorbild Stufe E): der
            # Ein-Knoten-Foederations-Drill (#762, Betreiber-Freigabe
            # 05.12.2026 'ein Rechner reicht') ist ECHTER Bestand auf
            # main inklusive Tests: zwei als PROZESSE getrennte Knoten
            # auf EINEM Rechner mit Replay-, Manipulations- und
            # Neustart-Nachweis. Ihn NICHT zu zaehlen waere Unter-
            # treibung des Bestands (CLAIM != EVIDENCE gilt in beide
            # Richtungen: keine Phantom-Evidenz, keine ignorierte
            # Evidenz).
            ("controller/ein_knoten_foederations_drill.py",
             "tests/test_ein_knoten_foederations_drill.py"),
        ),
        (
            # Der Drill belegt PROZESS-Trennung auf EINEM Rechner; die
            # echte RECHNER-Trennung bleibt Laufzeit-Arbeit (#103).
            "Prozess-Trennung auf EINEM Rechner durch Ein-Knoten-Drill "
            "#762 belegt; PROZESS_TRENNUNG != RECHNER_TRENNUNG, echte "
            "zwei-Rechner-Wirkung bleibt Laufzeit-Arbeit (Kriterium 1 "
            "von #592, Issue #103)",
            "abgelaufene Identitaet und Widerruf bleiben im Drill "
            "NICHT GEPRUEFT (Kriterium 1 von #592)",
        ),
    ),
    (
        "C",
        "autorisierte Fernsteuerung",
        (),
        (
            "kein interner Core-Adapter (Rollenvertrag #592: Laufzeit-"
            "Steuerung liegt im Agathon-Block, NICHT im Core)",
            "echter Echtlauf gegen eine reale Komponente bleibt "
            "Operator-Arbeit (SCRIPTED != INSTALLED)",
        ),
    ),
    (
        "D",
        "Wirkungssteuerung",
        (
            # Ehrlichkeitsfix: controller/messmatrix.py existierte nie; die
            # reale Implementierung ist v91_impact_metrics/metrics.py
            # (Phantom-Evidenz misst nichts, CLAIM != EVIDENCE).
            ("v91_impact_metrics/metrics.py", "tests/test_messmatrix.py"),
            ("controller/impact.py", "tests/test_impact.py"),
            ("controller/autarky_metrics.py", "tests/test_autarky_metrics.py"),
            ("controller/baseline_register.py", "tests/test_baseline_register.py"),
        ),
        (
            "Baseline-Register je Kennzahl vorhanden (baseline_register), "
            "flaechendeckende echte Baselines brauchen Messdaten",
            "reale Weltwirkung NICHT GEPRUEFT (Messdaten #101/#103 fehlen)",
        ),
    ),
    (
        "E",
        "kontrollierte Skalierung",
        (
            # Ehrlichkeitsfix (Richtung 2): reale Evidenz zaehlen statt
            # untertreiben. controller/skalierung_gate.py ist der
            # Core-seitige Antrags-Validator fuer alle vier Kanon-
            # Voraussetzungen (reproduzierbare Tests, Sicherheitsreview,
            # Wiederherstellungsuebung, Nettonutzen); es existiert auf
            # main inklusive Tests. Ein NICHT_GEFUNDEN waere hier eine
            # Untertribung des Bestands (CLAIM != EVIDENCE gilt in beide
            # Richtungen: keine Phantom-Evidenz, keine Ignorierte-Evidenz).
            ("controller/skalierung_gate.py", "tests/test_skalierung_gate.py"),
        ),
        (
            "Gate ist ANTRAGS-VALIDATOR, kein Vollzug (GATE != VOLLZUG, "
            "BEREIT != BERECHTIGUNG)",
            "kein echter Skalierungs-Echtlauf belegt (SCRIPTED != RUNNING; "
            "Wiederherstellungsuebung und Nettonutzen bleiben Operator-/"
            "Laufzeit-Arbeit)",
        ),
    ),
)


class VerbundStufenAuditError(Exception):
    """Fail-closed Fehler des Stufen-Audits."""


def _zaehle_test_funktionen(pfad: str) -> int:
    """AST-basiert: Anzahl der test_*-Funktionen einer Testdatei.

    Syntaxfehler sind MESSFEHLER (fail-closed), kein Sturz ins
    Ungefunde: sie werfen, statt 0 zu behaupten.
    """
    with open(pfad, "r", encoding="utf-8") as handle:
        baum = ast.parse(handle.read(), filename=pfad)
    anzahl = 0
    for knoten in ast.walk(baum):
        if isinstance(knoten, ast.FunctionDef) and knoten.name.startswith("test_"):
            anzahl += 1
    return anzahl


def _pruefe_baustein(wurzel: str, modul: str, testdatei: str) -> Dict[str, Any]:
    modul_pfad = os.path.join(wurzel, modul)
    test_pfad = os.path.join(wurzel, testdatei)
    befund: Dict[str, Any] = {
        "modul": modul,
        "testdatei": testdatei,
        "modul_vorhanden": os.path.isfile(modul_pfad),
        "testdatei_vorhanden": os.path.isfile(test_pfad),
        "test_funktionen": 0,
    }
    if befund["testdatei_vorhanden"]:
        befund["test_funktionen"] = _zaehle_test_funktionen(test_pfad)
    return befund


_EXTERN_PFLICHTFELDER = frozenset({
    "stufe", "repo", "modul", "testdatei", "referenz",
    "stand_sha", "geprueft_am", "geprueft_durch",
})


def _pruefe_extern_eintrag(eintrag: Any, index: int) -> Dict[str, Any]:
    """EINEN externen Evidenz-Eintrag schema-pruefen (fail-closed)."""
    if not isinstance(eintrag, dict):
        raise VerbundStufenAuditError(
            "EXTERN_EINTRAG_KEIN_OBJEKT: index " + str(index))
    fehlend = sorted(_EXTERN_PFLICHTFELDER - set(eintrag))
    if fehlend:
        raise VerbundStufenAuditError(
            "EXTERN_EINTRAG_FEHLFELD: index " + str(index)
            + " fehlt " + ",".join(fehlend))
    for feld in _EXTERN_PFLICHTFELDER:
        wert = eintrag[feld]
        if not isinstance(wert, str) or not wert.strip():
            raise VerbundStufenAuditError(
                "EXTERN_EINTRAG_UNGUELTIG: index " + str(index)
                + " Feld " + feld)
    if eintrag["stufe"] not in EXTERN_ERLAUBTE_STUFEN:
        raise VerbundStufenAuditError(
            "EXTERN_EINTRAG_STUFE_UNBEKANNT: " + eintrag["stufe"])
    return {
        "stufe": eintrag["stufe"],
        "repo": eintrag["repo"],
        "modul": eintrag["modul"],
        "testdatei": eintrag["testdatei"],
        "referenz": eintrag["referenz"],
        "stand_sha": eintrag["stand_sha"],
        "geprueft_am": eintrag["geprueft_am"],
        "geprueft_durch": eintrag["geprueft_durch"],
        "nachweis_qualitaet": "ANGABE_DES_PRUEFENDEN (NICHT nachgerechnet)",
    }


def lade_extern_evidenz(wurzel: str, pfad: Optional[str] = None) -> Dict[str, List[Dict[str, Any]]]:
    """Externe Quer-Repo-Evidenz laden (oder {} wenn Datei fehlt).

    Eine VORHANDENE, aber ungueltige Datei ist ein MESSFEHLER
    (fail-closed), KEIN Rueckfall auf 'keine Evidenz'.
    """
    voller_pfad = os.path.join(wurzel, pfad or EXTERN_EVIDENZ_DATEI)
    if not os.path.isfile(voller_pfad):
        return {}
    with open(voller_pfad, "r", encoding="utf-8") as handle:
        roh = handle.read()
    try:
        daten = json.loads(roh)
    except json.JSONDecodeError as fehler:
        raise VerbundStufenAuditError(
            "EXTERN_EVIDENZ_KEIN_JSON: " + str(fehler)) from fehler
    if not isinstance(daten, dict) or daten.get("schema") != EXTERN_EVIDENZ_SCHEMA:
        raise VerbundStufenAuditError("EXTERN_EVIDENZ_SCHEMA_FALSCH")
    eintraege = daten.get("evidenz")
    if not isinstance(eintraege, list):
        raise VerbundStufenAuditError("EXTERN_EVIDENZ_KEINE_LISTE")
    pro_stufe: Dict[str, List[Dict[str, Any]]] = {}
    for index, eintrag in enumerate(eintraege):
        geprueft = _pruefe_extern_eintrag(eintrag, index)
        pro_stufe.setdefault(geprueft["stufe"], []).append(geprueft)
    return pro_stufe


def audit_stufe(wurzel: str, stufe: str, beschreibung: str,
                bausteine: Tuple[Tuple[str, str], ...],
                luecken: Tuple[str, ...],
                extern: Optional[List[Dict[str, Any]]] = None
                ) -> Dict[str, Any]:
    """Ein ehrliches Verdikt fuer EINE Stufe."""
    if not os.path.isdir(wurzel):
        raise VerbundStufenAuditError("WURZEL_KEIN_VERZEICHNIS: " + wurzel)
    befunde = [
        _pruefe_baustein(wurzel, modul, testdatei)
        for modul, testdatei in bausteine
    ]
    extern = list(extern or [])
    if not bausteine:
        verdikt = "EXTERN_BELEGT" if extern else "NICHT_GEFUNDEN"
    elif all(
        b["modul_vorhanden"] and b["testdatei_vorhanden"] and b["test_funktionen"] > 0
        for b in befunde
    ):
        verdikt = "TEILWEISE_BELEGT" if luecken else "BELEGT"
    elif any(b["modul_vorhanden"] or b["testdatei_vorhanden"] for b in befunde):
        verdikt = "TEILWEISE_BELEGT"
    else:
        verdikt = "NICHT_GEFUNDEN"
    return {
        "stufe": stufe,
        "beschreibung": beschreibung,
        "verdikt": verdikt,
        "evidenz": befunde,
        "extern_evidenz": extern,
        "offene_luecken": list(luecken),
        "verweis_kanon": KANON_VERWEIS,
    }


def audit(wurzel: str, extern_pfad: Optional[str] = None,
          ohne_extern: bool = False) -> Dict[str, Any]:
    """Gesamt-Audit aller Stufen A-E, sichtbar offen statt behauptet."""
    extern_nach_stufe = ({} if ohne_extern
                         else lade_extern_evidenz(wurzel, extern_pfad))
    stufen = [
        audit_stufe(wurzel, stufe, beschreibung, bausteine, luecken,
                    extern_nach_stufe.get(stufe))
        for stufe, beschreibung, bausteine, luecken in STUFEN
    ]
    return {
        "version": VERSION,
        "wurzel": os.path.abspath(wurzel),
        "extern_evidenz_dat": (None if ohne_extern
                               else os.path.join(wurzel, extern_pfad
                                                 or EXTERN_EVIDENZ_DATEI)),
        "stufen": stufen,
        "regeln": [
            "AUDIT != LAUFZEIT",
            "BESTAND != BETRIEB",
            "NICHT_GEFUNDEN != NICHT_EXISTIERT",
            "SCRIPTED != RUNNING",
        ],
    }


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(
        description="Verbund-Stufen-Audit A-E (ehrlich, fail-closed)")
    parser.add_argument("--path", default=".", help="Wurzelverzeichnis")
    parser.add_argument("--json", action="store_true", help="JSON-Ausgabe")
    parser.add_argument("--self-check", action="store_true",
                        help="synthetischer Selbsttest")
    parser.add_argument("--extern-evidenz", default=None,
                        help="Pfad zur externen Evidenz-JSON "
                             "(Default: " + EXTERN_EVIDENZ_DATEI
                             + ", wenn vorhanden)")
    parser.add_argument("--ohne-extern", action="store_true",
                        help="reine interne Bestandspruefung ohne "
                             "Quer-Repo-Evidenz")
    args = parser.parse_args(argv)

    if args.self_check:
        ergebnis = audit(args.path)
        assert all(s["verdikt"] in
                   ("BELEGT", "TEILWEISE_BELEGT", "NICHT_GEFUNDEN",
                    "EXTERN_BELEGT")
                   for s in ergebnis["stufen"])
        print("SELF-CHECK OK " + VERSION)
        return 0

    ergebnis = audit(args.path, args.extern_evidenz, args.ohne_extern)
    if args.json:
        print(json.dumps(ergebnis, indent=2, sort_keys=True))
    else:
        for stufe in ergebnis["stufen"]:
            print(f"Stufe {stufe['stufe']} ({stufe['beschreibung']}): "
                  f"{stufe['verdikt']}")
            for extern_e in stufe["extern_evidenz"]:
                print(f"  EXTERN: {extern_e['repo']} "
                      f"{extern_e['modul']} ({extern_e['referenz']})")
            for luecke in stufe["offene_luecken"]:
                print(f"  OFFEN: {luecke}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
