#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# V91-SYSTEM-HEADER (AGATHON-SEALED v2.4)
# STATUS: ACTIVE | VERIFICATION: REQUIRED (CLAIM != EVIDENCE)
# AXIOM: Schöpfung dient dem Erhalt, der Regeneration und der Zukunft.
# V91 / MAX-BEST - Einfluss-Transparenz-Gate (Issue #276, Faehigkeit 4)
# Geloebnis (PR #126): Nachweis vor Behauptung. Mehr Nutzen. Weniger Schaden.
#
# Nur-lesendes Pruef-Gate fuer Einfluss-Transparenz-Records (v91.influence-record.v1).
# Der Datenvertrag schemas/influence-transparency-record.schema.json ist KANON und
# alleinverbindlich fuer die Struktur (KEIN zweites Schema, NO_DUPLICATE_SYSTEMS).
# Dieses Modul prueft NUR die zusaetzlichen Faehigkeit-4-Sicherheitsinvarianten,
# die das Schema nicht ausdrueckt:
#   I1  DISPUTED verlangt mindestens einen Gegenbeleg (counter_evidence_references).
#   I2  Datums-Konsistenz: activity_date_end >= activity_date_start;
#       evidence.retrieved_at >= published_at; recorded_at_utc >= published_at.
#   I3  Straftat-/Korruptions-/Betrugs-AUSSAGEN in summary nur mit Beweislage:
#       status CORROBORATED, >= 2 Belege, >= 1 Primarbeleg UND >= 1 Beleg mit
#       source_type court_record ODER regulator_record. KEINE Korruptions-Inferenz
#       aus Assoziation oder politischer Position (Issue #276 Kernregel).
#   I4  Subjekt ist Organisationsebene (entity_type ist im Schema org-only);
#       personelle Schluessel ablehnen (PRIVATSPHAERE, KEIN_PERSONEN_PROFIL).
#   I5  Kein status-Hochstufung durch dieses Gate: DOCUMENTED != CORROBORATED,
#       SCHEMA_KONFORM != WAHRHEIT. UNKNOWN bleibt UNKNOWN.
# Konstanten:
#   GATE_NICHT_BESTANDEN = Eingabe verstoesst gegen eine Invariante -> Exit 1.
#   GATE_UNBEKANNT = Eingabe unlesbar/kein JSON -> Exit 2 (UNKNOWN != PASS).
# REUSE: Schema bleibt Kanon; evidenz_integritaet_record.py bleibt fuer die
# allgemeine 5-Stufen-Beleg-Klassifikation alleinverbindlich; dieses Gate ist
# nur der Faehigkeit-4-Filter davor. GATE != ENTSCHEIDUNG; ANNOTATION != REGISTRIERUNG.

import json
import sys
from datetime import datetime

SCHEMA_VERSION = "v91.influence-record.v1"
SCHEMA_KANON_PFAD = "schemas/influence-transparency-record.schema.json"

ENTITY_TYPES_ORG = {
    "company", "public_body", "trade_association",
    "nonprofit", "contractor", "other_organization",
}

# I3: Schlussbegriffe, die eine strafrechtliche oder Korruptions-BEHauptung markieren.
SCHLUSSBEGRIFFE = (
    "korrupt", "korruption", "betrug", "strafbar", "rechtswidrig",
    "illegal", "kriminell", "corrupt", "corruption", "fraud",
    "criminal", "illegal",
)

PRIMAER_GERICHT_REGULIERUNG = ("court_record", "regulator_record")

FEHLER_PRUEFUNG_UNBEKANNT = "PRUEFUNG_UNBEKANNT"
FEHLER_FORMAT = "FORMAT"
FEHLER_SCHEMA_VERSION = "SCHEMA_VERSION"
FEHLER_SUBJEKT = "SUBJEKT"
FEHLER_DATUM_AKTIVITAET = "DATUM_AKTIVITAET"
FEHLER_DATUM_BELEG = "DATUM_BELEG"
FEHLER_DATUM_AUFZEICHNUNG = "DATUM_AUFZEICHNUNG"
FEHLER_DISPUTED_OHNE_GEGENBELEG = "DISPUTED_OHNE_GEGENBELEG"
FEHLER_SCHLUSS_OHNE_BEWEISLAGE = "SCHLUSS_OHNE_BEWEISLAGE"
FEHLER_FELD = "FELD"


class GateFehler(Exception):
    """Fail-closed Signal: Invariante verletzt oder Eingabe unlesbar."""

    def __init__(self, code, detail):
        Exception.__init__(self, "%s: %s" % (code, detail))
        self.code = code
        self.detail = detail


def _parse_zeitpunkt(text, feldname):
    if not isinstance(text, str) or not text:
        raise GateFehler(FEHLER_FELD, "Zeitpunkt fehlt: %s" % feldname)
    try:
        return datetime.fromisoformat(text.replace("Z", "+00:00"))
    except ValueError:
        raise GateFehler(FEHLER_FORMAT, "Zeitpunkt unlesbar: %s = %r" % (feldname, text))


def _parse_datum(text, feldname):
    if not isinstance(text, str) or not text:
        raise GateFehler(FEHLER_FELD, "Datum fehlt: %s" % feldname)
    try:
        return datetime.strptime(text[:10], "%Y-%m-%d")
    except ValueError:
        raise GateFehler(FEHLER_FORMAT, "Datum unlesbar: %s = %r" % (feldname, text))


def pruefe_record(record):
    """Prueft EINEN Record gegen die Faehigkeit-4-Invarianten I1-I5.

    Rueckgabe: dict mit record_id, status, invarianten (Liste der geprueften
    IDs). Wirft GateFehler bei Verstoss (fail-closed, KEINE Heilung).
    """
    if not isinstance(record, dict):
        raise GateFehler(FEHLER_FORMAT, "Record ist kein JSON-Objekt")
    version = record.get("schema_version")
    if version != SCHEMA_VERSION:
        raise GateFehler(FEHLER_SCHEMA_VERSION, "erwartet %r, erhalten %r" % (SCHEMA_VERSION, version))
    record_id = record.get("record_id")
    if not isinstance(record_id, str) or not record_id:
        raise GateFehler(FEHLER_FELD, "record_id fehlt")

    # I4: Organisationsebene erzwingen (KEIN_PERSONEN_PROFIL).
    subject = record.get("subject")
    if not isinstance(subject, dict):
        raise GateFehler(FEHLER_FELD, "subject fehlt")
    entity_type = subject.get("entity_type")
    if entity_type not in ENTITY_TYPES_ORG:
        raise GateFehler(FEHLER_SUBJEKT, "entity_type %r ist keine Organisationsebene" % (entity_type,))

    activity = record.get("activity")
    if not isinstance(activity, dict):
        raise GateFehler(FEHLER_FELD, "activity fehlt")
    decision = record.get("decision_context")
    if not isinstance(decision, dict):
        raise GateFehler(FEHLER_FELD, "decision_context fehlt")
    evidence = record.get("evidence")
    if not isinstance(evidence, list) or not evidence:
        raise GateFehler(FEHLER_FELD, "evidence fehlt oder leer")
    assessment = record.get("assessment")
    if not isinstance(assessment, dict):
        raise GateFehler(FEHLER_FELD, "assessment fehlt")
    status = assessment.get("status")
    if status not in ("DOCUMENTED", "CORROBORATED", "DISPUTED", "UNKNOWN"):
        raise GateFehler(FEHLER_FELD, "assessment.status ungueltig: %r" % (status,))
    summary = assessment.get("summary")
    if not isinstance(summary, str) or not summary:
        raise GateFehler(FEHLER_FELD, "assessment.summary fehlt")

    # I2: Datums-Konsistenz.
    start = activity.get("activity_date_start")
    ende = activity.get("activity_date_end")
    if start is not None and ende is not None:
        if _parse_datum(ende, "activity_date_end") < _parse_datum(start, "activity_date_start"):
            raise GateFehler(FEHLER_DATUM_AKTIVITAET, "activity_date_end < activity_date_start")
    recorded_at = _parse_zeitpunkt(record.get("recorded_at_utc"), "recorded_at_utc")
    for i, beleg in enumerate(evidence):
        if not isinstance(beleg, dict):
            raise GateFehler(FEHLER_FELD, "evidence[%d] ist kein Objekt" % i)
        veroeffentlicht = _parse_zeitpunkt(beleg.get("published_at"), "evidence[%d].published_at" % i)
        geholt = _parse_zeitpunkt(beleg.get("retrieved_at"), "evidence[%d].retrieved_at" % i)
        if geholt < veroeffentlicht:
            raise GateFehler(FEHLER_DATUM_BELEG, "evidence[%d].retrieved_at < published_at" % i)
        if recorded_at < veroeffentlicht:
            raise GateFehler(FEHLER_DATUM_AUFZEICHNUNG, "recorded_at_utc < evidence[%d].published_at" % i)

    # I1: DISPUTED verlangt Gegenbelege.
    if status == "DISPUTED":
        gegenbelege = assessment.get("counter_evidence_references")
        if not isinstance(gegenbelege, list) or not gegenbelege:
            raise GateFehler(FEHLER_DISPUTED_OHNE_GEGENBELEG,
                             "DISPUTED ohne counter_evidence_references")

    # I3: Straftat-/Korruptions-Schluss nur mit Beweislage.
    summary_l = summary.lower()
    if any(begriff in summary_l for begriff in SCHLUSSBEGRIFFE):
        if status != "CORROBORATED":
            raise GateFehler(FEHLER_SCHLUSS_OHNE_BEWEISLAGE,
                             "Schlussbegriff im summary, aber status %r != CORROBORATED" % status)
        primaer = [b for b in evidence if isinstance(b, dict) and b.get("source_class") == "primary"]
        gericht_regulierung = [b for b in evidence if isinstance(b, dict) and b.get("source_type") in PRIMAER_GERICHT_REGULIERUNG]
        if len(evidence) < 2 or not primaer or not gericht_regulierung:
            raise GateFehler(FEHLER_SCHLUSS_OHNE_BEWEISLAGE,
                             "Schlussbegriff verlangt >=2 Belege, >=1 Primarbeleg und >=1 court/regulator-Beleg")

    # I5: Kein Hochstufen; Status bleibt Eingabe-Eigentum des Assessments.
    return {
        "record_id": record_id,
        "status": status,
        "invarianten": ["I1", "I2", "I3", "I4", "I5"],
        "grenzen": "GATE != ENTSCHEIDUNG; SCHEMA_KONFORM != WAHRHEIT; KEIN_REGISTER",
    }


def pruefe_datei(pfad):
    """Liest und prueft eine JSON-Datei mit EINEM Record. Exit 0/1/2."""
    try:
        with open(pfad, "r", encoding="utf-8") as f:
            roh = f.read()
    except OSError as e:
        print(json.dumps({"fehler": FEHLER_PRUEFUNG_UNBEKANNT, "detail": str(e)}))
        return 2
    try:
        record = json.loads(roh)
    except ValueError as e:
        print(json.dumps({"fehler": FEHLER_FORMAT, "detail": str(e)}))
        return 2
    try:
        ergebnis = pruefe_record(record)
    except GateFehler as e:
        print(json.dumps({"fehler": e.code, "detail": e.detail}))
        return 1
    print(json.dumps({"ergebnis": "BESTANDEN", "record": ergebnis}, sort_keys=True))
    return 0


def self_check():
    """Fester Selbsttest gegen eingebettete Sonden (KEINE Netz-Abhaengigkeit)."""
    basis = {
        "schema_version": SCHEMA_VERSION,
        "record_id": "selfcheck-001",
        "recorded_at_utc": "2026-12-23T06:00:00Z",
        "jurisdiction": "DE",
        "subject": {"entity_type": "company", "name": "Beispiel AG"},
        "activity": {"category": "lobbying_contact", "description": "Dokumentierter Kontakt"},
        "decision_context": {"process_name": "Beispielverfahren"},
        "evidence": [{
            "publisher": "Beispielregister", "title": "Eintrag",
            "source_class": "primary", "source_type": "official_register",
            "url": "https://example.org/eintrag",
            "published_at": "2026-12-01T00:00:00Z",
            "retrieved_at": "2026-12-02T00:00:00Z",
            "evidence_role": "supports_description",
        }],
        "assessment": {
            "status": "DOCUMENTED", "summary": "Registereintrag dokumentiert",
            "limitations": ["KEIN_WAKE_WIRKUNGS_NACHWEIS"],
        },
    }
    try:
        ergebnis = pruefe_record(basis)
    except GateFehler as e:
        print("SELF_CHECK FAIL: %s: %s" % (e.code, e.detail))
        return 1
    if ergebnis["status"] != "DOCUMENTED":
        print("SELF_CHECK FAIL: I5 verletzt (status veraendert)")
        return 1
    # Negativsonde I1: DISPUTED ohne Gegenbeleg.
    probe = json.loads(json.dumps(basis))
    probe["assessment"]["status"] = "DISPUTED"
    try:
        pruefe_record(probe)
        print("SELF_CHECK FAIL: DISPUTED ohne Gegenbeleg nicht erkannt")
        return 1
    except GateFehler as e:
        if e.code != FEHLER_DISPUTED_OHNE_GEGENBELEG:
            print("SELF_CHECK FAIL: falscher Code %s" % e.code)
            return 1
    # Negativsonde I3: Korruptions-Schluss ohne Beweislage.
    probe = json.loads(json.dumps(basis))
    probe["assessment"]["summary"] = "Nachweislich Korruption im Verfahren"
    try:
        pruefe_record(probe)
        print("SELF_CHECK FAIL: Korruptionsschluss ohne Beweislage nicht erkannt")
        return 1
    except GateFehler as e:
        if e.code != FEHLER_SCHLUSS_OHNE_BEWEISLAGE:
            print("SELF_CHECK FAIL: falscher Code %s" % e.code)
            return 1
    print("SELF_CHECK PASS: {\"mechanismus\":\"geprueft\",\"reale_daten\":\"NICHT_GEPRUEFT\"}")
    return 0


def main(argv):
    if len(argv) == 2 and argv[1] == "--self-check":
        return self_check()
    if len(argv) == 3 and argv[1] == "--record-datei":
        return pruefe_datei(argv[2])
    print("Verwendung: einfluss_transparenz_gate.py --self-check | --record-datei <datei.json>")
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv))
