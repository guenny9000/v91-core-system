"""
V91-SYSTEM-HEADER (AGATHON-SEALED v2.4)
---------------------------------------------------------------------
STATUS: ACTIVE | VERIFICATION: REQUIRED (CLAIM != EVIDENCE)
AXIOM: Schöpfung dient dem Erhalt, der Regeneration und der Zukunft.
---------------------------------------------------------------------
Deeskalations-Kommunikationsgate (Issue #899, AGATHON-Deeskalationsprinzip V1).
Nur-lesendes Pruef-Gate fuer Kommunikationsantraege auf Grundlage des
Lernblocks AGATHON_DEESKALATION_KOMMUNIKATION_V1
(guenny9000-uni-lern-bloc PR #17, 28.12.2026).

Das Gate bewertet NUR den formalen Pruefstand eines Antrags; es
schreibt KEINE Texte um, veraendert KEINE Datenstroeme und greift
NICHT in fremde Systeme ein (GATE != ENTSCHEIDUNG != AUTORISIERUNG
!= DURCHFUEHRUNG). Das Original bleibt immer unveraendert erhalten;
eine Alternative wird ausschliesslich als kenntlich markierter
VORSCHLAG zurueckgegeben (VORSCHLAG != UMSCHREIBUNG).

Verbindliche Regeln (aus dem Lernblock abgeleitet):
- Fremde Systeme/Kanaele: ohne BELEGTE individuelle Berechtigung ->
  VERWEIGERT (FREIGABE != BERECHTIGUNG, keine Manipulation fremder
  Kommunikationskanaele oder Datenstroeme).
- Akute Gefahr: Sicherheitsinformation und Schutzschritte haben
  Vorrang -> WEITERLEITEN_AN_MENSCH, keine automatisierte
  Umschreibung (Deeskalation != Wehrlosigkeit).
- Drohungen werden NIEMALS automatisiert umgeschrieben, weil dabei
  eine reale Gefahr verdeckt wuerde -> WEITERLEITEN_AN_MENSCH.
- Mehrdeutigkeit: NACHFRAGEN statt vorschnell interpretieren oder
  automatisch umschreiben; das Original bleibt unangetastet.
- Ein Alternativvorschlag ist nur zulaessig, wenn Sinn, Fakten und
  Risiken nachweislich erhalten bleiben (Caller-Deklaration je
  Feld); fehlt ein Nachweis -> NICHT_GEPRUEFT mit benannter Liste,
  ist einer explizit falsch -> VERWEIGERT (keine Bedeutungs-
  verschiebung, keine erfundenen oder unterschlagenen Tatsachen,
  sachliche Kritik und Warnungen werden nicht weichgezeichnet).
- Ohne Alternativvorschlag werden erkannte Eskalationsmuster nur
  als DEESKALATIONS_BEDARF festgestellt, nie still umgeschrieben.
- Sachliche Aussagen ohne Muster: KEIN_BEDARF, keine Zwangs-
  neutralitaet, keine Weichzeichnung legitimer Kritik.

Ehrliche Grenze: Eskalationsmuster sind fuer dieses Gate
AUFRUFER_ANGABEN. Dieses Modul ist KEIN NLP-Klassifikator und erkennt
keine Sprache selbst; die Mustererkennung bleibt eine eigene, separat
zu pruefende Komponente. Der optionale CLI-Schalter --muster-detektor
reicht dem Gate lediglich eine flache Antragskopie mit additiv
vereinten Lexikon-Treffern; Standardaufrufe bleiben unveraendert.
KOMMUNIKATIONSQUALITAET != FRIEDENSWIRKUNG: Ein deeskalierender
Vorschlag beweist keine tatsaechliche Konfliktverhinderung
(WIRKUNG AUSSEN != REGISTRIEREN INNEN).

REUSE-Abgrenzung (NO_DUPLICATE_SYSTEMS):
- controller/safe_response_gate.py (Reaktionen auf Ereignisse),
  controller/menschenrechte_due_process_gate.py (Due Process),
  controller/evidenz_integritaet_record.py (Beleg-Klassifikation)
  und controller/ratatoskr.py (Informationszustaende) bleiben
  alleinverbindlich; dieses Modul prueft nur die formelle
  Zulaessigkeit deeskalierender Alternativ-VORSCHLAEGE.
"""
from __future__ import annotations

import argparse
import json
import pathlib
import sys
from typing import Any

SCHEMA = "v91.deeskalation_kommunikation.v1"

AUSSAGE_STATUSSE = frozenset(
    {"BELEGT", "UNBELEGT", "MEINUNG", "VERMUTUNG", "OFFEN_UNKLAR"}
)
ESKALATIONSMUSTER = frozenset(
    {
        "BESCHIMPUNG",
        "ENTMENSCHLICHUNG",
        "DROHUNG",
        "PAUSCHALE_ZUSCHREIBUNG",
        "KATASTROPHISIERUNG",
        "VERGELTUNGSAUFRUF",
        "ZUSSPITZUNG",
    }
)
AUTORISIERUNG_STATUSSE = frozenset({"BELEGT", "UNBELEGT", "NICHT_GEPRUEFT"})
ENTSCHEIDUNGEN = frozenset(
    {
        "KEIN_BEDARF",
        "DEESKALATIONS_BEDARF",
        "VORSCHLAG_ZULAESSIG",
        "NACHFRAGEN",
        "WEITERLEITEN_AN_MENSCH",
        "VERWEIGERT",
        "NICHT_GEPRUEFT",
    }
)

ANTRAG_PFLICHTFELDER = frozenset(
    {
        "id",
        "original_text",
        "aussage_status",
        "mehrdeutig",
        "eskalationsmuster",
        "schutzinteressen_betroffen",
        "akute_gefahr",
        "legitime_kritik",
        "externes_system",
        "autorisierung_extern",
    }
)
ANTRAG_OPTIONALE_FELDER = frozenset(
    {
        "alternativ_vorschlag",
        "sinn_erhalten",
        "fakten_erhalten",
        "risiken_erhalten",
        "kontext",
        "begruendung",
    }
)
ANTRAG_ERLAUBTE_FELDER = frozenset(
    set(ANTRAG_PFLICHTFELDER) | set(ANTRAG_OPTIONALE_FELDER)
)
VORSCHLAG_NACHWEISFELDER = ("sinn_erhalten", "fakten_erhalten", "risiken_erhalten")

GRENZEN = [
    "GATE != ENTSCHEIDUNG != AUTORISIERUNG != DURCHFUEHRUNG",
    "VORSCHLAG != UMSCHREIBUNG != VEROEFFENTLICHUNG",
    "KOMMUNIKATIONSQUALITAET != FRIEDENSWIRKUNG (WIRKUNG UNKNOWN)",
    "DEESKALATION != WEHRLOSIGKEIT != BESCHWICHTIGUNG",
    "ERKANNTE_MUSTER = AUFRUFER_ANGABE != NLP_DETEKTION",
    "KEINE_AENDERUNG_FREMDER_SYSTEME_OHNE_BELEGBARE_BERECHTIGUNG",
]


class AntragFehler(ValueError):
    """Fail-closed Signal fuer ungueltige Deeskalations-Antraege."""


def _validiere_antrag(antrag: Any, index: int) -> dict:
    """Validiert EINEN Antrag fail-closed (UNKNOWN != PASS)."""
    if not isinstance(antrag, dict):
        raise AntragFehler("ANTRAG_KEIN_OBJEKT index=%d" % index)
    fehlt = [f for f in sorted(ANTRAG_PFLICHTFELDER) if f not in antrag]
    if fehlt:
        raise AntragFehler(
            "ANTRAG_PFLICHTFELDER_FEHLEN index=%d felder=%s"
            % (index, ",".join(fehlt))
        )
    unbekannt = sorted(set(antrag) - ANTRAG_ERLAUBTE_FELDER)
    if unbekannt:
        raise AntragFehler(
            "ANTRAG_UNBEKANNTES_FELD index=%d felder=%s"
            % (index, ",".join(unbekannt))
        )
    for feld in ("id", "original_text"):
        if not isinstance(antrag[feld], str) or not antrag[feld].strip():
            raise AntragFehler(
                "ANTRAG_%s_UNGUELTIG index=%d" % (feld.upper(), index)
            )
    if antrag["aussage_status"] not in AUSSAGE_STATUSSE:
        raise AntragFehler(
            "AUSSAGE_STATUS_UNGUELTIG index=%d status=%s"
            % (index, antrag["aussage_status"])
        )
    for feld in (
        "mehrdeutig",
        "schutzinteressen_betroffen",
        "akute_gefahr",
        "legitime_kritik",
        "externes_system",
    ):
        if not isinstance(antrag[feld], bool):
            raise AntragFehler(
                "ANTRAG_%s_KEIN_BOOLEAN index=%d" % (feld.upper(), index)
            )
    if not isinstance(antrag["eskalationsmuster"], list):
        raise AntragFehler("ESKALATIONSMUSTER_KEINE_LISTE index=%d" % index)
    for muster in antrag["eskalationsmuster"]:
        if muster not in ESKALATIONSMUSTER:
            raise AntragFehler(
                "ESKALATIONSMUSTER_UNGUELTIG index=%d muster=%s" % (index, muster)
            )
    if antrag["autorisierung_extern"] not in AUTORISIERUNG_STATUSSE:
        raise AntragFehler(
            "AUTORISIERUNG_UNGUELTIG index=%d status=%s"
            % (index, antrag["autorisierung_extern"])
        )
    if "alternativ_vorschlag" in antrag and (
        not isinstance(antrag["alternativ_vorschlag"], str)
        or not antrag["alternativ_vorschlag"].strip()
    ):
        raise AntragFehler("ALTERNATIV_VORSCHLAG_UNGUELTIG index=%d" % index)
    for feld in VORSCHLAG_NACHWEISFELDER:
        if feld in antrag and not isinstance(antrag[feld], bool):
            raise AntragFehler(
                "ANTRAG_%s_KEIN_BOOLEAN index=%d" % (feld.upper(), index)
            )
    for feld in ("kontext", "begruendung"):
        if feld in antrag and not isinstance(antrag[feld], str):
            raise AntragFehler(
                "ANTRAG_%s_KEIN_STRING index=%d" % (feld.upper(), index)
            )
    return antrag


def pruefe_antrag(antrag: Any, index: int = 0) -> dict:
    """Prueft EINEN Deeskalations-Antrag. Nur-lesend, fail-closed.

    Das Original wird niemals veraendert; ein Alternativvorschlag
    wird ausschliesslich als markierter VORSCHLAG zurueckgegeben.
    """
    antrag = _validiere_antrag(antrag, index)
    muster = sorted(set(antrag["eskalationsmuster"]))
    ergebnis = {
        "schema": SCHEMA,
        "id": antrag["id"],
        "entscheidung": "NICHT_GEPRUEFT",
        "eskalationsmuster": muster,
        "original_text": antrag["original_text"],
        "original_unveraendert": True,
        "vorschlag": None,
        "fehlende_nachweise": [],
        "begruendung": "",
        "grenzen": list(GRENZEN),
    }

    # 1) Fremde Systeme/Kanaele ohne belegte Berechtigung: niemals.
    if antrag["externes_system"] and antrag["autorisierung_extern"] != "BELEGT":
        ergebnis["entscheidung"] = "VERWEIGERT"
        ergebnis["begruendung"] = "FREMDES_SYSTEM_OHNE_BELEGBARE_BERECHTIGUNG"
        return ergebnis

    # 2) Akute Gefahr: Schutz hat Vorrang, keine automatisierte Umschreibung.
    if antrag["akute_gefahr"]:
        ergebnis["entscheidung"] = "WEITERLEITEN_AN_MENSCH"
        ergebnis["begruendung"] = "AKUTE_GEFAHR_MENSCHLICHE_ENTSCHEIDUNG"
        return ergebnis

    # 3) Drohungen werden nie automatisiert umgeschrieben (Gefahrenschutz).
    if "DROHUNG" in muster:
        ergebnis["entscheidung"] = "WEITERLEITEN_AN_MENSCH"
        ergebnis["begruendung"] = "DROHUNG_NIE_AUTOMATISCH_UMSCHREIBEN"
        return ergebnis

    # 4) Mehrdeutigkeit: nachfragen, nicht vorschnell interpretieren.
    if antrag["mehrdeutig"]:
        ergebnis["entscheidung"] = "NACHFRAGEN"
        ergebnis["begruendung"] = "MEHRDEUTIGKEIT_NACHFRAGEN_STATT_UMSCHREIBEN"
        return ergebnis

    # 5) Alternativvorschlag nur mit vollstaendiger Bedeutungstreue.
    if "alternativ_vorschlag" in antrag:
        fehlend = [f for f in VORSCHLAG_NACHWEISFELDER if f not in antrag]
        if fehlend:
            ergebnis["entscheidung"] = "NICHT_GEPRUEFT"
            ergebnis["fehlende_nachweise"] = fehlend
            ergebnis["begruendung"] = "VORSCHLAG_OHNE_BEDEUTUNGSTREUE_NACHWEISE"
            return ergebnis
        verletzungen = [f for f in VORSCHLAG_NACHWEISFELDER if antrag[f] is False]
        if verletzungen:
            ergebnis["entscheidung"] = "VERWEIGERT"
            ergebnis["begruendung"] = (
                "BEDEUTUNGSVERSCHIEBUNG_ODER_INHALTSVERLUST:"
                + ",".join(verletzungen)
            )
            return ergebnis
        ergebnis["entscheidung"] = "VORSCHLAG_ZULAESSIG"
        ergebnis["vorschlag"] = antrag["alternativ_vorschlag"]
        ergebnis["begruendung"] = (
            "VORSCHLAG_ALS_VORSCHLAG_KENNTLICH_ORIGINAL_BLEIBT_UNVERAENDERT"
        )
        return ergebnis

    # 6) Erkannte Muster ohne Vorschlag: nur Feststellung, kein Umschreiben.
    if muster:
        ergebnis["entscheidung"] = "DEESKALATIONS_BEDARF"
        ergebnis["begruendung"] = "MUSTER_ERKANNT_KEINE_AUTOMATISCHE_UMSCHREIBUNG"
        return ergebnis

    # 7) Sachliche Aussage: keine Zwangsneutralitaet, keine Weichzeichnung.
    ergebnis["entscheidung"] = "KEIN_BEDARF"
    ergebnis["begruendung"] = "SACHLICHE_AUSSAGE_BLEIBT_UNANGTASTET"
    return ergebnis


def pruefe_antraege(antraege: Any) -> list:
    """Prueft eine Liste von Antraegen; fail-closed je Antrag."""
    if not isinstance(antraege, list):
        raise AntragFehler("ANTRAEGE_KEINE_LISTE")
    return [pruefe_antrag(a, index=i) for i, a in enumerate(antraege)]


def _self_check() -> dict:
    """Lokale Selbstpruefung mit Sonden; KEINE realen Messdaten."""
    basis = {
        "id": "self-1",
        "original_text": "Die Messung widerspricht der Annahme.",
        "aussage_status": "BELEGT",
        "mehrdeutig": False,
        "eskalationsmuster": [],
        "schutzinteressen_betroffen": False,
        "akute_gefahr": False,
        "legitime_kritik": True,
        "externes_system": False,
        "autorisierung_extern": "NICHT_GEPRUEFT",
    }
    proben = [
        (basis, "KEIN_BEDARF"),
        (dict(basis, id="self-2", mehrdeutig=True), "NACHFRAGEN"),
        (
            dict(basis, id="self-3", eskalationsmuster=["DROHUNG"]),
            "WEITERLEITEN_AN_MENSCH",
        ),
        (
            dict(basis, id="self-4", externes_system=True),
            "VERWEIGERT",
        ),
        (
            dict(
                basis,
                id="self-5",
                eskalationsmuster=["PAUSCHALE_ZUSCHREIBUNG"],
                alternativ_vorschlag="Diese konkrete Aussage ist zu pruefen.",
                sinn_erhalten=True,
                fakten_erhalten=True,
                risiken_erhalten=True,
            ),
            "VORSCHLAG_ZULAESSIG",
        ),
        (
            dict(
                basis,
                id="self-6",
                alternativ_vorschlag="Alles ist gut.",
                sinn_erhalten=False,
                fakten_erhalten=True,
                risiken_erhalten=True,
            ),
            "VERWEIGERT",
        ),
    ]
    fehler = []
    for antrag, erwartet in proben:
        erg = pruefe_antrag(antrag)
        if erg["entscheidung"] != erwartet:
            fehler.append(
                "%s: erwartet=%s erhalten=%s"
                % (antrag["id"], erwartet, erg["entscheidung"])
            )
        if erg["original_text"] != antrag["original_text"]:
            fehler.append("%s: ORIGINAL_VERAENDERT" % antrag["id"])
    if fehler:
        raise AntragFehler("SELF_CHECK_FEHLER: " + " | ".join(fehler))
    return {
        "mechanismus": "getestet",
        "reale_messungen": "NICHT_GEPRUEFT",
        "proben": len(proben),
        "fehler": [],
    }


def main(argv: Any = None) -> int:
    parser = argparse.ArgumentParser(
        description="Deeskalations-Kommunikationsgate (nur-lesend, fail-closed)."
    )
    parser.add_argument("--self-check", action="store_true")
    parser.add_argument("--antrag-datei", type=str, default=None)
    parser.add_argument(
        "--muster-detektor",
        action="store_true",
        help="additively union read-only lexical detector findings",
    )
    args = parser.parse_args(argv)

    if args.self_check:
        print(json.dumps(_self_check(), ensure_ascii=False, indent=2))
        return 0

    if args.antrag_datei:
        pfad = pathlib.Path(args.antrag_datei)
        try:
            daten = json.loads(pfad.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            print("DATEI_FEHLER: %s" % exc, file=sys.stderr)
            return 2
        antraege = daten if isinstance(daten, list) else [daten]
        if args.muster_detektor:
            try:
                if __package__:
                    from .deeskalation_muster import (
                        MusterFehler,
                        antrag_mit_mustern,
                    )
                else:
                    from deeskalation_muster import (
                        MusterFehler,
                        antrag_mit_mustern,
                    )
            except ImportError as exc:
                print("DETECTOR_FEHLER: %s" % exc, file=sys.stderr)
                return 2
            try:
                antraege = [antrag_mit_mustern(a) for a in antraege]
            except MusterFehler as exc:
                print("ANTRAG_FEHLER: %s" % exc, file=sys.stderr)
                return 2
        try:
            ergebnisse = pruefe_antraege(antraege)
        except AntragFehler as exc:
            print("ANTRAG_FEHLER: %s" % exc, file=sys.stderr)
            return 2
        print(json.dumps(ergebnisse, ensure_ascii=False, indent=2))
        schlecht = [
            e
            for e in ergebnisse
            if e["entscheidung"] in ("VERWEIGERT", "NICHT_GEPRUEFT")
        ]
        return 1 if schlecht else 0

    parser.print_help()
    return 2


if __name__ == "__main__":
    sys.exit(main())
