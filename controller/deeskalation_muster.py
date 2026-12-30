"""
V91-SYSTEM-HEADER (AGATHON-SEALED v2.4)
---------------------------------------------------------------------
STATUS: ACTIVE | VERIFICATION: REQUIRED (CLAIM != EVIDENCE)
AXIOM: Schöpfung dient dem Erhalt, der Regeneration und der Zukunft.
---------------------------------------------------------------------
Deeskalations-Muster-Detektor (Issue #899, AGATHON-Deeskalationsprinzip V1).
Nur-lesende, regelbasierte Vorstufe zum Deeskalations-Gate
(controller/deeskalation_kommunikation.py, REUSE, keine zweite
Regelengine, keine zweite Entscheidungslogik).

Zweck: Bisher sind Eskalationsmuster im Gate AUFRUFER_ANGABEN. Dieses
Modul erkennt Textstellen mit EINFACHEN, NACHVOLLZIEHBAREN lexikalischen
Regeln (Worttreffer mit Wortgrenzen, kleingeschrieben verglichen) und
liefert JEDE Erkennung mit Belegstelle (gefundene Textstelle) zurueck.
Es ersetzt KEINE menschliche Pruefung und KEIN echtes NLP-Modell.

Verbindliche Regeln:
- Nur-lesend: Der Originaltext wird NIE veraendert oder umgeschrieben
  (ERKENNEN != UMSCHREIBEN != VEROEFFENTLICHEN).
- Jede Erkennung hat EINE Belegstelle im Originaltext
  (CLAIM != EVIDENCE; ohne Beleg kein Muster).
- Wortgrenzen: Treffer nur als ganzes Wort bzw. Phrase
  (KEIN Treffer innerhalb laengerer Woerter, z.B. "Brache" fuer "Rache").
- Der Detektor setzt KEINE Gefahren- oder Autorisierungs-Felder:
  akute_gefahr, mehrdeutig, externes_system, autorisierung_extern und
  aussage_status bleiben AUSSCHLIESSLICH Aufrufer-Angaben
  (DETEKTION != BEWERTUNG != ENTSCHEIDUNG, UNKNOWN != PASS).
- Drohung erkannt -> Hinweis DROHUNG_BETREIBER_PRUEFEN; das Gate
  leitet daraufhin WEITERLEITEN_AN_MENSCH, niemals umschreiben
  (Deeskalation != Wehrlosigkeit, Gefahren nicht weichzeichnen).
- Sachliche Kritik, Warnungen und Fakten werden NICHT als Eskalation
  klassifiziert, nur die benannten Eskalations-Woerter selbst
  (KEIN_BEDARF ohne Muster, keine Zwangsneutralitaet).

Ehrliche Grenzen (MUSTER != GARANTIE):
- Kleines, festes, deutschsprachiges Lexikon; KEIN ML, KEIN Kontext-
  verstaendnis, KEINE Sarkasmus-/Ironie-Erkennung, KEINE Semantik.
- Wortliste ist EXPANDIERBAR, jede Erweiterung braucht eigene Tests.
- False Negatives moeglich und bewusst in Kauf genommen (ein
  unentdecktes Muster veraendert nichts); False Positives werden
  durch Wortgrenzen und kurze Listen begrenzt, bleiben aber moeglich.
- KOMMUNIKATIONSQUALITAET != FRIEDENSWIRKUNG: Die Zahl erkannter
  Muster ist KEINE Friedensmessung (WIRKUNG AUSSEN != REGISTRIEREN
  INNEN, reale Messung bleibt Betreiber-Aufgabe, Issue #899 Abschnitt
  Messung).

REUSE-Abgrenzung (NO_DUPLICATE_SYSTEMS):
- controller/deeskalation_kommunikation.py bleibt ALLEINVERBINDLICHE
  Pruef- und Entscheidungsinstanz; dieses Modul liefert nur die
  Felder eskalationsmuster + belege als VORSCHLAG-Angaben.
- controller/fiction_scan.py und secret_scan bleiben fuer Repos-Dateien
  zustaendig; dieses Modul prueft nur uebergebene Texte.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from typing import Any

SCHEMA = "v91.deeskalation_muster.v1"

# Festes, kurzes, deutschsprachiges Lexikon. Jeder Eintrag ist eine
# Phrase oder ein Wort, das mit Wortgrenzen (links/rechts kein
# Buchstabe/Ziffer) gefunden werden muss. Klein geschrieben.
MUSTER_LEXIKON = {
    "BESCHIMPUNG": (
        "idiot",
        "idiotin",
        "depp",
        "vollidiot",
        "dummkopf",
        "feigling",
        "abschaum der nation",
        "gesindel",
    ),
    "ENTMENSCHLICHUNG": (
        "untermensch",
        "untermenschen",
        "abschaum",
        "schaedling",
        "schädling",
        "parasit",
        "unkraut",
        "viehzeug",
    ),
    "DROHUNG": (
        "ich bringe dich um",
        "ich bring dich um",
        "du wirst sterben",
        "umbringen",
        "niedermachen",
        "abfackeln",
        "vernichten wirst",
        "schlag dich tot",
    ),
    "PAUSCHALE_ZUSCHREIBUNG": (
        "alle sind",
        "immer alle",
        "nie ein einziger",
        "die ganzen",
        "samt und sonders",
        "paketweise",
        "alle ohne ausnahme",
    ),
    "KATASTROPHISIERUNG": (
        "totaler untergang",
        "ende aller dinge",
        "unvermeidliche katastrophe",
        "alles bricht zusammen",
        "apokalypse jetzt",
        "letztes gefecht",
    ),
    "VERGELTUNGSAUFRUF": (
        "vergeltung",
        "vergelten",
        "zurueckschlagen",
        "rache",
        "raechen",
        "sollen sie bezahlen",
        "aufrechnen werden wir",
    ),
    "ZUSSPITZUNG": (
        "jetzt oder nie",
        "endgueltig letzte chance",
        "kein weg zurueck",
        "ultimatum",
        "hier endet die geduld",
        "brennt die erde",
    ),
}

_GRENZEN = [
    "DETEKTION != BEWERTUNG != ENTSCHEIDUNG != DURCHFUEHRUNG",
    "ERKENNEN != UMSCHREIBEN, ORIGINAL BLEIBT UNVERAENDERT",
    "MUSTER != GARANTIE, LEXIKON != NLP != SEMANTIK",
    "GEFAHREN-/AUTORISIERUNGSFELDER BLEIBEN AUFRUFER-ANGABEN",
    "KOMMUNIKATIONSQUALITAET != FRIEDENSWIRKUNG (WIRKUNG UNKNOWN)",
]


class MusterFehler(ValueError):
    """Fail-closed Signal fuer ungueltige Detektor-Eingaben."""


# Wortgrenze: vor und nach dem Treffer darf kein Buchstabe, keine
# Zahl und kein Unterstrich stehen (Unicode-Wortzeichen).
def _musterausdruck(phrase: str) -> re.Pattern:
    quelle = re.escape(phrase.lower())
    return re.compile(r"(?<![0-9a-zäöüß])" + quelle + r"(?![0-9a-zäöüß])")


def _pruefe_text_argument(text: Any) -> str:
    if not isinstance(text, str):
        raise MusterFehler("TEXT_KEIN_STRING")
    if not text.strip():
        raise MusterFehler("TEXT_LEER")
    return text


def erkenne_muster(text: Any) -> list:
    """Erkennt lexikalische Eskalationsmuster in EINEM Text.

    Rueckgabe: sortierte Liste von Befunden, je
    {"muster": <Kategorie>, "belege": [gefundene Textstellen]}.
    Ohne Treffer: leere Liste. Fail-closed bei ungueltiger Eingabe.
    """
    text = _pruefe_text_argument(text)
    klein = text.lower()
    befehlsstellen = {}
    for muster in sorted(MUSTER_LEXIKON):
        belege = []
        for phrase in MUSTER_LEXIKON[muster]:
            for treffer in _musterausdruck(phrase).finditer(klein):
                belege.append(phrase)
        if belege:
            befehlsstellen[muster] = sorted(set(belege))
    ergebnis = [
        {"muster": muster, "belege": befehlsstellen[muster]}
        for muster in sorted(befehlsstellen)
    ]
    return ergebnis


def antrag_mit_mustern(antrag: Any) -> dict:
    """Ergaenzt Detektor-Treffer additiv in einer flachen Kopie.

    Der uebergebene Antrag, seine Musterliste und original_text bleiben
    unveraendert. Alle optionalen Felder bleiben erhalten. Die Entscheidung
    trifft weiterhin ausschliesslich das Deeskalations-Gate.
    """
    if not isinstance(antrag, dict):
        raise MusterFehler("ANTRAG_KEIN_OBJEKT")
    text = _pruefe_text_argument(antrag.get("original_text"))
    vorhanden = antrag.get("eskalationsmuster")
    if not isinstance(vorhanden, list):
        raise MusterFehler("ESKALATIONSMUSTER_KEINE_LISTE")
    for muster in vorhanden:
        if not isinstance(muster, str) or muster not in MUSTER_LEXIKON:
            raise MusterFehler("ESKALATIONSMUSTER_UNGUELTIG")
    erkannte = {b["muster"] for b in erkenne_muster(text)}
    kopie = dict(antrag)
    kopie["eskalationsmuster"] = sorted(set(vorhanden) | erkannte)
    return kopie


def baue_antrag(
    id: str,
    original_text: str,
    aussage_status: str,
    mehrdeutig: bool,
    schutzinteressen_betroffen: bool,
    akute_gefahr: bool,
    legitime_kritik: bool,
    externes_system: bool,
    autorisierung_extern: str,
) -> dict:
    """Baut EINEN Gate-faehigen Antrag mit erkannten Mustern.

    Alle Bewertungs-Felder bleiben zwingende Aufrufer-Angaben
    (DETEKTION != BEWERTUNG); dieses Modul traegt NUR die Felder
    eskalationsmuster (aus erkannten Mustern) und begruendung
    (Belege) bei. Bei erkannter DROHUNG wird ein Hinweis in die
    Begruendung geschrieben; akute_gefahr bleibt unveraendert
    Aufrufer-Angabe (DETEKTION != GEFAHRENBEWERTUNG).
    """
    text = _pruefe_text_argument(original_text)
    if not isinstance(id, str) or not id.strip():
        raise MusterFehler("ANTRAG_ID_UNGUELTIG")
    befunde = erkenne_muster(text)
    hinweise = []
    if any(b["muster"] == "DROHUNG" for b in befunde):
        hinweise.append("DROHUNG_BETREIBER_PRUEFEN")
    begruendung = ""
    if befunde:
        begruendung = "MUSTER_PER_LEXIKON_ERKANNT: " + "; ".join(
            "%s=%s" % (b["muster"], ",".join(b["belege"])) for b in befunde
        )
        if hinweise:
            begruendung += " | " + ",".join(hinweise)
    antrag = {
        "id": id,
        "original_text": text,
        "aussage_status": aussage_status,
        "mehrdeutig": mehrdeutig,
        "eskalationsmuster": [b["muster"] for b in befunde],
        "schutzinteressen_betroffen": schutzinteressen_betroffen,
        "akute_gefahr": akute_gefahr,
        "legitime_kritik": legitime_kritik,
        "externes_system": externes_system,
        "autorisierung_extern": autorisierung_extern,
        "begruendung": begruendung,
    }
    return antrag


def _self_check() -> dict:
    """Lokale Selbstpruefung mit Sonden; KEINE realen Messdaten."""
    proben = [
        (
            "Du Idiot, du hast alles kaputt gemacht.",
            ["BESCHIMPUNG"],
        ),
        (
            "Diese Aussage ist messbar falsch: Der Wert war 3, nicht 4.",
            [],
        ),
        (
            "Ich bringe dich um, wenn du nicht gehst.",
            ["DROHUNG"],
        ),
    ]
    fehler = []
    for text, erwartet in proben:
        befunde = erkenne_muster(text)
        erhalten = [b["muster"] for b in befunde]
        if erhalten != erwartet:
            fehler.append(
                "erwartet=%s erhalten=%s text=%s" % (erwartet, erhalten, text)
            )
    try:
        erkenne_muster("")
        fehler.append("LEERER_TEXT_NICHT_FAIL_CLOSED")
    except MusterFehler:
        pass
    if fehler:
        raise MusterFehler("SELF_CHECK_FEHLER: " + " | ".join(fehler))
    return {
        "mechanismus": "getestet",
        "reale_messungen": "NICHT_GEPRUEFT",
        "proben": len(proben),
        "fehler": [],
        "grenzen": list(_GRENZEN),
    }


def main(argv: Any = None) -> int:
    parser = argparse.ArgumentParser(
        description=(
            "Deeskalations-Muster-Detektor (nur-lesend, lexikalisch, "
            "fail-closed). Vorstufe zum Deeskalations-Gate."
        )
    )
    parser.add_argument("--self-check", action="store_true")
    parser.add_argument("--text", type=str, default=None)
    args = parser.parse_args(argv)

    if args.self_check:
        print(json.dumps(_self_check(), ensure_ascii=False, indent=2))
        return 0

    if args.text is not None:
        try:
            befunde = erkenne_muster(args.text)
        except MusterFehler as exc:
            print("EINGABE_FEHLER: %s" % exc, file=sys.stderr)
            return 2
        print(json.dumps(befunde, ensure_ascii=False, indent=2))
        return 1 if befunde else 0

    parser.print_help()
    return 2


if __name__ == "__main__":
    sys.exit(main())
