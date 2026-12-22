"""
V91-SYSTEM-HEADER (AGATHON-SEALED v2.4)
---------------------------------------------------------------------
STATUS: ACTIVE | VERIFICATION: REQUIRED (CLAIM != EVIDENCE)
AXIOM: Schöpfung dient dem Erhalt, der Regeneration und der Zukunft.
---------------------------------------------------------------------
Evidenz-Integritaets-Record (Issue #276, Faehigkeit 3:
Evidence and integrity). Nur-lesendes Pruef- und Klassifikations-
modul fuer Beleg-Eintraege. Jeder Eintrag benoetigt die Pflichtfelder
quelle, zeitstempel (timezone-aware), umfang, konfidenz [0,1],
reproduzierbare_evidenz (methode + locator), pruefer, entscheidung,
ergebnis. Fehlt EIN Feld oder ist es nicht BELEGT -> UNKNOWN,
NIEMALS ein stiller Default (UNKNOWN != PASS, KEINE_IMPUTATION).

Status-Klassen (Issue #276 Faehigkeit 3, wortgetreu):
- VERIFIZIERT (VERIFIED): alle Pflichtfelder belegt, reproduzierbare
  Evidenz vorhanden, UNABHAENGIGE Pruefung (pruefer != quelle),
  konfidenz endlich und > 0. REPRODUZIERBAR != WAHR: auch ein
  verifizierter Eintrag belegt nur den Beleg, nicht die Wirkung
  (WIRKUNG AUSSEN != REGISTRIEREN INNEN).
- BEOBACHTET (OBSERVED): Beobachtung mit Quelle und locator, aber
  ohne unabhaengige Pruefung (pruefer fehlt oder ist die Quelle
  selbst). BEOBACHTET != VERIFIZIERT.
- BEHAUPTET (CLAIM): nur Quellen-Aussage ohne reproduzierbare
  Evidenz (methode oder locator fehlt).
- UNBEKANNT (UNKNOWN): Pflichtfeld fehlt/leer, Zeitstempel nicht
  timezone-aware, konfidenz nicht endlich in [0,1]. UNKNOWN ist
  NIE PASS.
- STRITTIG (DISPUTED): zwei Eintraege mit gleicher quelle+locator,
  aber unterschiedlichem ergebnis; kein automatisches Urteil,
  menschliche Klaerung Pflicht (due process).

KEIN handgesetztes PASS: ein Eingabefeld 'status' wird IGNORIERT
und abgelehnt; die Klassifikation entsteht NUR aus der eigenen
Messung der Felder (CLAIM != EVIDENCE).

REUSE-Abgrenzung (NO_DUPLICATE_SYSTEMS):
- controller/evidenz_collector.py bleibt ALLEINVERBINDLICH fuer die
  Integritaetspruefung von DATEI-ARTEFAKTEN (SHA-256, commit_sha).
- controller/evidence_report.py bleibt das ALLEINVERBINDLICHE
  Berichtsformat (wirk_id); dieses Modul klassifiziert nur einzelne
  Beleg-Eintraege und erzeugt keine zweite Wahrheit.
- controller/oeffentliche_vermerke.py bleibt das oeffentliche
  Register (Mitwirk-Punkte); dieses Modul fuehrt kein Register.
- controller/kalibrierungs_evidenz_gate.py prueft Mess-Kalibrierungen;
  hier geht es um beliebige Beleg-Eintraege mit 5-Stufen-Klasse.

Grenzen: nur-lesend, kein Netz, kein Daemon, keine Ausfuehrung
von Aenderungen (AUTORISIERUNG != DURCHFUEHRUNG); DISPUTED und
UNKNOWN geben dem Gate KEINE Freigabe (fail-closed).
"""
from __future__ import annotations

import argparse
import json
import sys
from typing import Any, Dict, List, Optional, Tuple

SCHEMA = "v91.evidenz_integritaet_record.v1"

STATUS_BEHAUPTET = "BEHAUPTET"
STATUS_BEOBACHTET = "BEOBACHTET"
STATUS_VERIFIZIERT = "VERIFIZIERT"
STATUS_UNBEKANNT = "UNBEKANNT"
STATUS_STRITTIG = "STRITTIG"

STUFEN = (STATUS_BEHAUPTET, STATUS_BEOBACHTET, STATUS_VERIFIZIERT,
          STATUS_UNBEKANNT, STATUS_STRITTIG)

PFLICHTFELDER = ("quelle", "zeitstempel", "umfang", "konfidenz",
                 "reproduzierbare_evidenz", "pruefer", "entscheidung",
                 "ergebnis")


class EvidenzFehler(ValueError):
    """Eingabe ist kein gueltiger Beleg-Eintrag (Strukturfehler)."""


def _belegt(value: Any) -> bool:
    """Ein Feld gilt nur als BELEGT, wenn es ein nicht-leerer
    endlicher Wert ist (LEER != BELEGT, KEINE_IMPUTATION)."""
    if value is None:
        return False
    if isinstance(value, str):
        return len(value.strip()) > 0
    if isinstance(value, (int, float)):
        return value == value and value not in (float("inf"), float("-inf"))
    if isinstance(value, dict):
        return len(value) > 0
    if isinstance(value, (list, tuple)):
        return len(value) > 0
    return True


def _zeitstempel_ok(zeitstempel: Any) -> bool:
    """Zeitstempel muss ISO-8601 MIT Zeitzonen-Offset sein
    (naive Zeitstempel = NICHT zuordenbar = UNKNOWN)."""
    if not isinstance(zeitstempel, str) or not _belegt(zeitstempel):
        return False
    if zeitstempel.endswith("Z") or _belegt(zeitstempel):
        import datetime as _dt
        text = zeitstempel[:-1] + "+00:00" if zeitstempel.endswith("Z") else zeitstempel
        try:
            parsed = _dt.datetime.fromisoformat(text)
        except ValueError:
            return False
        return parsed.tzinfo is not None
    return False


def _konfidenz_ok(konfidenz: Any) -> bool:
    """Konfidenz endlich und in [0,1] (Domain fail-closed,
    KEIN Clampen, NaN/inf = NICHT_GEPRUEFT)."""
    if isinstance(konfidenz, bool) or not isinstance(konfidenz, (int, float)):
        return False
    wert = float(konfidenz)
    if wert != wert or wert in (float("inf"), float("-inf")):
        return False
    return 0.0 <= wert <= 1.0


def _evidenz_reproduzierbar(evidenz: Any) -> Tuple[bool, bool]:
    """Liefert (hat_locator, hat_methode_und_locator).
    reproduzierbare_evidenz ist nur dann BELEGT, wenn es ein dict
    mit nicht-leerer methode UND nicht-leerem locator ist
    (REPRODUZIERBARKEIT > BEHAUPTUNG)."""
    if not isinstance(evidenz, dict):
        return False, False
    hat_locator = _belegt(evidenz.get("locator"))
    voll = hat_locator and _belegt(evidenz.get("methode"))
    return hat_locator, voll


def klassifiziere(eintrag: Any) -> Dict[str, Any]:
    """Klassifiziert EINEN Beleg-Eintrag in die 5-Stufen-Klasse.
    Nur-lesend; fuehrt nichts aus; nimmt kein Statusfeld aus der
    Eingabe entgegen (KEIN handgesetztes PASS)."""
    if not isinstance(eintrag, dict):
        raise EvidenzFehler("Eintrag muss ein Objekt sein")
    if "status" in eintrag:
        raise EvidenzFehler(
            "Eingabefeld 'status' ist unzulaessig: Klassifikation "
            "entsteht nur aus der eigenen Messung (KEIN handgesetztes PASS)")
    grund: Optional[str] = None
    fehlend = [f for f in PFLICHTFELDER if not _belegt(eintrag.get(f))]
    if fehlend:
        grund = "Pflichtfeld fehlt/leer: " + ", ".join(fehlend)
    elif not _zeitstempel_ok(eintrag.get("zeitstempel")):
        grund = "zeitstempel nicht timezone-aware ISO-8601"
    elif not _konfidenz_ok(eintrag.get("konfidenz")):
        grund = "konfidenz nicht endlich in [0,1]"
    quelle = eintrag.get("quelle", "")
    pruefer = eintrag.get("pruefer", "")
    _, evidenz_voll = _evidenz_reproduzierbar(
        eintrag.get("reproduzierbare_evidenz"))
    if grund is not None:
        return {"schema": SCHEMA, "status": STATUS_UNBEKANNT,
                "grund": grund, "quelle": quelle}
    if not evidenz_voll:
        return {"schema": SCHEMA, "status": STATUS_BEHAUPTET,
                "grund": "keine reproduzierbare Evidenz (methode+locator)",
                "quelle": quelle}
    if not _belegt(pruefer) or str(pruefer).strip() == str(quelle).strip():
        return {"schema": SCHEMA, "status": STATUS_BEOBACHTET,
                "grund": "keine unabhaengige Pruefung "
                         "(pruefer fehlt oder == quelle)",
                "quelle": quelle}
    return {"schema": SCHEMA, "status": STATUS_VERIFIZIERT,
            "grund": "alle Pflichtfelder belegt, Evidenz reproduzierbar, "
                     "Pruefung unabhaengig",
            "quelle": quelle,
            "grenze": "REPRODUZIERBAR != WAHR: Beleg geprueft, "
                      "Wirkung bleibt eigene Messung"}


def klassifiziere_mit_disput(eintraege: List[Any]) -> List[Dict[str, Any]]:
    """Klassifiziert mehrere Eintraege; gleiche quelle+locator mit
    unterschiedlichem ergebnis werden STRITTIG (kein automatisches
    Urteil, due process bleibt menschlich)."""
    if not isinstance(eintraege, list):
        raise EvidenzFehler("Eintraege muessen eine Liste sein")
    ergebnisse = [klassifiziere(e) for e in eintraege]
    schluessel: Dict[str, List[int]] = {}
    for idx, eintrag in enumerate(eintraege):
        if not isinstance(eintrag, dict):
            continue
        evidenz = eintrag.get("reproduzierbare_evidenz")
        locator = None
        if isinstance(evidenz, dict):
            locator = evidenz.get("locator")
        schluessel_text = json.dumps(
            [str(eintrag.get("quelle", "")), str(locator)],
            sort_keys=True, ensure_ascii=True)
        schluessel.setdefault(schluessel_text, []).append(idx)
    for _, indizes in schluessel.items():
        werte = set()
        for i in indizes:
            ergebnis = eintraege[i].get("ergebnis")
            werte.add(json.dumps(ergebnis, sort_keys=True, ensure_ascii=True))
        if len(werte) > 1:
            for i in indizes:
                ergebnisse[i] = dict(ergebnisse[i])
                ergebnisse[i]["status"] = STATUS_STRITTIG
                ergebnisse[i]["grund"] = (
                    "widerstreitende ergebnisse bei gleicher quelle+locator; "
                    "menschliche Klaerung Pflicht")
    return ergebnisse


def gate_pass(ergebnis: Dict[str, Any]) -> bool:
    """Gate-Entscheidung: NUR VERIFIZIERT ist pass-faehig
    (UNKNOWN != PASS, DISPUTED != PASS, CLAIM != PASS,
    BEOBACHTET != PASS; fail-closed)."""
    return isinstance(ergebnis, dict) and ergebnis.get("status") == STATUS_VERIFIZIERT


def _self_check() -> int:
    """Struktur-Selbstpruefung (KEINE Datenfiktion): prueft nur
    Regeln des Moduls anhand synthetischer Fixtures; belegt KEINE
    reale Messung (reale_wirkung bleibt NICHT_GEPRUEFT)."""
    basis = {
        "quelle": "quelle-a", "zeitstempel": "2026-12-22T06:00:00+00:00",
        "umfang": "eine Messung", "konfidenz": 0.9,
        "reproduzierbare_evidenz": {"methode": "nachmessen",
                                    "locator": "ledger://seq/48"},
        "pruefer": "pruefer-b", "entscheidung": "aufnahme",
        "ergebnis": "0.404"}
    falle = [
        (klassifiziere(dict(basis)), STATUS_VERIFIZIERT),
        (klassifiziere({**basis, "pruefer": "quelle-a"}), STATUS_BEOBACHTET),
        (klassifiziere({**basis, "reproduzierbare_evidenz": {"locator": "x"}}),
         STATUS_BEHAUPTET),
        (klassifiziere({**basis, "zeitstempel": "2026-12-22T06:00:00"}),
         STATUS_UNBEKANNT),
        (klassifiziere({**basis, "konfidenz": None}), STATUS_UNBEKANNT),
    ]
    for ergebnis, erwartet in falle:
        if ergebnis["status"] != erwartet:
            print(json.dumps({"self_check": "FEHLER", "erwartet": erwartet,
                              "erhalten": ergebnis}))
            return 1
    if gate_pass({"status": STATUS_UNBEKANNT}) or not gate_pass(
            {"status": STATUS_VERIFIZIERT}):
        print(json.dumps({"self_check": "FEHLER", "grund": "gate fail-closed"}))
        return 1
    print(json.dumps({
        "self_check": "PASS", "mechanismus": "getestet",
        "reale_wirkung": "NICHT_GEPRUEFT",
        "schema": SCHEMA, "stufen": list(STUFEN)}))
    return 0


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(
        description="Evidenz-Integritaets-Record (Issue #276 Faehigkeit 3),"
                    " nur-lesend, fail-closed")
    parser.add_argument("--self-check", action="store_true",
                        help="Struktur-Selbstpruefung ohne Datenfiktion")
    parser.add_argument("--record", metavar="JSON",
                        help="einzelner Beleg-Eintrag als JSON")
    parser.add_argument("--records", metavar="JSON",
                        help="Liste von Beleg-Eintraegen als JSON")
    args = parser.parse_args(argv)
    if args.self_check:
        return _self_check()
    if args.record and args.records:
        print("--record und --records schliessen sich aus")
        return 2
    if args.record:
        try:
            eintrag = json.loads(args.record)
        except json.JSONDecodeError as exc:
            print("ungueltiges JSON: " + str(exc))
            return 2
        try:
            ergebnis = klassifiziere(eintrag)
        except EvidenzFehler as exc:
            print("Eintrag ungueltig: " + str(exc))
            return 1
        print(json.dumps(ergebnis, sort_keys=True, ensure_ascii=True))
        return 0 if gate_pass(ergebnis) else 3
    if args.records:
        try:
            eintraege = json.loads(args.records)
        except json.JSONDecodeError as exc:
            print("ungueltiges JSON: " + str(exc))
            return 2
        try:
            ergebnisse = klassifiziere_mit_disput(eintraege)
        except EvidenzFehler as exc:
            print("Eintraege ungueltig: " + str(exc))
            return 1
        print(json.dumps(ergebnisse, sort_keys=True, ensure_ascii=True))
        return 0 if all(gate_pass(e) for e in ergebnisse) else 3
    parser.print_help()
    return 2


if __name__ == "__main__":
    sys.exit(main())
