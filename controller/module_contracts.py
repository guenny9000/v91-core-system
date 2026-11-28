"""
V91-SYSTEM-HEADER (AGATHON-SEALED v2.4)
---------------------------------------------------------------------
STATUS: ACTIVE | VERIFICATION: REQUIRED (CLAIM != EVIDENCE)
AXIOM: Schöpfung dient dem Erhalt, der Regeneration und der Zukunft.
---------------------------------------------------------------------
Modulvertraege (Issue #526): pruefbare, schlanke Nachweisbloecke fuer
die drei Betreiber-Module Energie, Digital/Betrieb und Ressourcen &
Kreislauf. KEINE zweite universelle Status-, Ledger- oder UAS-
Schnittstelle: Status-Taxonomie ist REUSE aus controller/
evidence_report.py (VALID_STATUSES + NICHT VERFUEGBAR), Vertrags-
felder mappen auf controller/uas_record.py 113.0.0 (origin,
authorization, risk_level, rollback, creation_and_life_protection),
Verlagerungs-Denkregel entspringt controller/rebound_verlagerung.py.

Vertrag (fail-closed):
- Einheitlicher Nachweisblock: module_id, ziel, systemgrenze,
  messung (groesse, einheit, definition, zeitraum), quelle
  (referenz, zeitstempel, methode, rohdaten, unsicherheit, grenzen),
  status, autorisierung (GETRENNT von Bewertung: Angabe erteilt
  keine Rechte), baseline, ergebnis, nebenwirkungen (verlagerung),
  rollback (NOT_AVAILABLE erlaubt), naechste_pruefung (schritt,
  rolle, datum).
- BELEGT ohne Evidenz-Referenz wird VERWEIGERT (CLAIM != EVIDENCE,
  konsistent zu evidence_report); UNKNOWN bleibt UNKNOWN.
- Energie: eta = E_nutz / E_gesamt wird NACHGEWIESEN, nicht
  geglaubt; E_gesamt <= 0 fail-closed; Vergleiche nur bei
  identischer Systemgrenze (GLEICHE GRENZE != GEGEBEN).
- Digital: Fehlerquote verlangt einen Nenner (Quote ohne Nenner
  ist keine Quote); Verfuegbarkeit verlangt ein Zeitfenster;
  Betriebsbehauptungen (DAUERBETRIEB/WORM/PRODUKTIV) verlangen
  Laufzeit-Evidenz (HASH != MANIPULATIONSSCHUTZ, TEST != BETRIEB).
- Kreislauf: Wiederverwendungsquote in [0, 1]; Ausschuss >= 0;
  Einsparungsbehauptungen verlangen eine Verlagerungspruefung
  (KEINE EINSPARUNG AUS EINER TEILGRENZE; Rebound-Denken REUSE aus
  rebound_verlagerung.py, ohne zweite Implementierung).
- Datum-Regel: naechste_pruefung.datum in der Vergangenheit ist ein
  BEFUND (ueberfaellig), kein stiller Auslauf.

Ehrliche Grenzen (bewusst, keine Luecken):
- Der Validator prueft FORM und KONSISTENZ von AUFRUFER_ANGABEN;
  er misst NICHTS Reales (SENSOR != ANGABE, WERT != MESSUNG).
- Fehlende Daten bleiben NICHT VERFUEGBAR / UNKNOWN; synthetische
  Fixtures sind SYNTHETIC_TEST_DATA und niemals reale Messung.
- Keine Wirkung nach aussen; keine Autorisierung durch Form;
  Aktionen bleiben Betreiber-autorisiert (Issue #526 Nr. 6).
"""
from __future__ import annotations

import argparse
import json
import pathlib
import sys
from typing import Any, Dict, List, Optional, Tuple

# evidence_report importiert v99.* (Paket unter der Repo-Wurzel);
# pytest loest das via tests/conftest.py. Fuer Standalone-Laufe
# (CLI-Selbstcheck, eigener Test-Runner) ergibt das Modul die
# Repo-Wurzel selbst auf (STANDORTUNABHAENGIG, kein Zweitpfad-Zauber).
_REPO_WURZEL = str(pathlib.Path(__file__).resolve().parent.parent)
if _REPO_WURZEL not in sys.path:
    sys.path.insert(0, _REPO_WURZEL)

from evidence_report import VALID_STATUSES  # noqa: E402

MODULE_STATUSSE = frozenset(VALID_STATUSES | {"NICHT VERFUEGBAR"})
BETRIEBSANSPRUECHE = ("DAUERBETRIEB", "WORM", "PRODUKTIV")
NACHWEISBLOCK_FELDER = (
    "module_id", "ziel", "systemgrenze", "messung", "quelle", "status",
    "autorisierung", "baseline", "ergebnis", "nebenwirkungen",
    "rollback", "naechste_pruefung",
)
DOMAENEN = ("energie", "digital", "kreislauf")


def _ascii_nicht_leer(daten: Dict[str, Any], feld: str, befunde: List[str]) -> None:
    wert = daten.get(feld)
    if not isinstance(wert, str) or not wert.strip():
        befunde.append(f"Nachweisblock: {feld} fehlt oder ist leer (fail-closed)")


def _zahl(daten: Dict[str, Any], feld: str, befunde: List[str]) -> Optional[float]:
    wert = daten.get(feld)
    if isinstance(wert, bool) or not isinstance(wert, (int, float)):
        befunde.append(f"Nachweisblock: {feld} muss eine Zahl sein")
        return None
    return float(wert)


def validiere_nachweisblock(daten: Any) -> Tuple[bool, List[str]]:
    """Prueft den einheitlichen Nachweisblock (Issue #526)."""
    if not isinstance(daten, dict):
        return False, ["Nachweisblock: muss ein Objekt sein"]
    befunde: List[str] = []

    for feld in ("module_id", "ziel", "systemgrenze"):
        _ascii_nicht_leer(daten, feld, befunde)

    messung = daten.get("messung")
    if not isinstance(messung, dict):
        befunde.append("messung: fehlt oder ist kein Objekt")
    else:
        for feld in ("groesse", "einheit", "definition", "zeitraum"):
            if not isinstance(messung.get(feld), str) or not messung[feld].strip():
                befunde.append(f"messung.{feld}: fehlt oder ist leer")

    quelle = daten.get("quelle")
    quelle_ref = None
    if not isinstance(quelle, dict):
        befunde.append("quelle: fehlt oder ist kein Objekt")
    else:
        quelle_ref = quelle.get("referenz")
        for feld in ("zeitstempel", "methode", "rohdaten", "unsicherheit", "grenzen"):
            if feld not in quelle:
                befunde.append(f"quelle.{feld}: fehlt (fail-closed)")

    status = daten.get("status")
    if not isinstance(status, str) or status not in MODULE_STATUSSE:
        befunde.append(
            f"status: {status!r} ist keine gueltige V91-Statusmeldung "
            f"(REUSE evidence_report + NICHT VERFUEGBAR)"
        )
    elif status == "BELEGT" and (not isinstance(quelle_ref, str) or not quelle_ref.strip()):
        befunde.append(
            "status: BELEGT ohne quelle.referenz verweigert (CLAIM != EVIDENCE)"
        )

    autorisierung = daten.get("autorisierung")
    if not isinstance(autorisierung, dict):
        befunde.append(
            "autorisierung: fehlt; getrennt von Erkennung/Bewertung Pflicht"
        )

    for feld in ("baseline", "ergebnis"):
        if feld not in daten:
            befunde.append(f"{feld}: fehlt (auch UNKNOWN erlaubt, aber nicht absent)")

    nebenwirkungen = daten.get("nebenwirkungen")
    if not isinstance(nebenwirkungen, dict):
        befunde.append("nebenwirkungen: fehlt oder ist kein Objekt (Verlagerung Pflicht)")

    rollback = daten.get("rollback")
    if not isinstance(rollback, str) or not rollback.strip():
        befunde.append("rollback: fehlt (NOT_AVAILABLE ist erlaubt, Stille nicht)")

    pruefung = daten.get("naechste_pruefung")
    if not isinstance(pruefung, dict):
        befunde.append("naechste_pruefung: fehlt oder ist kein Objekt")
    else:
        for feld in ("schritt", "rolle"):
            if not isinstance(pruefung.get(feld), str) or not pruefung[feld].strip():
                befunde.append(f"naechste_pruefung.{feld}: fehlt oder ist leer")

    unbekannt = set(daten) - set(NACHWEISBLOCK_FELDER)
    if unbekannt:
        befunde.append(f"Nachweisblock: unbekannte Felder {sorted(unbekannt)}")

    return (not befunde), befunde


def _ergebnis_daten(daten: Dict[str, Any]) -> Dict[str, Any]:
    """Domaenen-Kennzahlen leben im ergebnis-Block (Trennung: Block-Metadaten vs. Kennzahlen)."""
    erg = daten.get("ergebnis")
    return erg if isinstance(erg, dict) else {}


def validiere_energie(daten: Dict[str, Any]) -> Tuple[bool, List[str]]:
    """Modul Energie: eta wird NACHGEWIESEN; Vergleiche nur bei gleicher Grenze."""
    befunde: List[str] = []
    kennzahlen = _ergebnis_daten(daten)
    e_gesamt = _zahl(kennzahlen, "e_gesamt_kwh", befunde)
    e_nutz = _zahl(kennzahlen, "e_nutz_kwh", befunde)
    eta = kennzahlen.get("eta")
    if e_gesamt is not None and e_gesamt <= 0:
        befunde.append("energie: e_gesamt_kwh muss > 0 sein (fail-closed)")
        e_gesamt = None
    if e_gesamt is not None and e_nutz is not None:
        erwartet = e_nutz / e_gesamt
        if isinstance(eta, (int, float)) and not isinstance(eta, bool):
            if abs(float(eta) - erwartet) > 0.01:
                befunde.append(
                    f"energie: widerspruechlich: eta={eta} != e_nutz/e_gesamt="
                    f"{round(erwartet, 4)} (NACHWEIS, kein Glaube)"
                )
        elif eta is not None:
            befunde.append("energie: eta muss eine Zahl sein")
    vergleich = kennzahlen.get("vergleich") or daten.get("vergleich")
    if isinstance(vergleich, dict):
        grenze = vergleich.get("systemgrenze")
        eigene = daten.get("systemgrenze")
        if not isinstance(grenze, str) or not grenze.strip() or grenze.strip() != (
            eigene.strip() if isinstance(eigene, str) else ""
        ):
            befunde.append(
                "energie: Vergleich nur bei identischer Systemgrenze "
                "(GLEICHE GRENZE != GEGEBEN)"
            )
    return (not befunde), befunde


def validiere_digital(daten: Dict[str, Any]) -> Tuple[bool, List[str]]:
    """Modul Digital/Betrieb: Nenner, Zeitfenster, Betriebsbehauptungen."""
    befunde: List[str] = []
    kennzahlen = _ergebnis_daten(daten)
    fehlerquote = kennzahlen.get("fehlerquote")
    if fehlerquote is not None:
        nenner = kennzahlen.get("fehlerquote_nenner")
        if isinstance(nenner, bool) or not isinstance(nenner, int) or nenner < 1:
            befunde.append(
                "digital: fehlerquote verlangt einen Nenner >= 1 "
                "(Quote ohne Nenner ist keine Quote)"
            )
        elif isinstance(fehlerquote, (int, float)) and not isinstance(fehlerquote, bool):
            if fehlerquote < 0 or fehlerquote > 1:
                befunde.append("digital: fehlerquote muss in [0, 1] liegen")
    verfuegbarkeit = kennzahlen.get("verfuegbarkeit")
    if verfuegbarkeit is not None:
        if not isinstance(kennzahlen.get("zeitfenster"), str) or not kennzahlen["zeitfenster"].strip():
            befunde.append(
                "digital: verfuegbarkeit verlangt ein explizites Zeitfenster"
            )
    anspruch = kennzahlen.get("betriebsanspruch")
    if isinstance(anspruch, str) and anspruch.upper() in BETRIEBSANSPRUECHE:
        belege = kennzahlen.get("laufzeit_belege")
        if not isinstance(belege, list) or not belege:
            befunde.append(
                f"digital: Betriebsanspruch {anspruch} ohne Laufzeit-Evidenz "
                "verweigert (HASH != MANIPULATIONSSCHUTZ, TEST != BETRIEB, "
                "DOKUMENTIERT != PRODUKTIV)"
            )
    recovery = kennzahlen.get("recovery_zeit_min")
    if recovery is not None:
        protokoll = kennzahlen.get("recovery_protokoll")
        if not isinstance(protokoll, str) or not protokoll.strip():
            befunde.append(
                "digital: recovery_zeit_min verlangt eine Protokoll-Referenz "
                "(GEMESSEN != BEHAUPTET; Restore-Drill-Beleg)"
            )
    return (not befunde), befunde


def validiere_kreislauf(daten: Dict[str, Any]) -> Tuple[bool, List[str]]:
    """Modul Ressourcen & Kreislauf: Quoten, Ausschuss, Verlagerungspruefung."""
    befunde: List[str] = []
    kennzahlen = _ergebnis_daten(daten)
    quote = kennzahlen.get("wiederverwendungsquote")
    if quote is not None:
        if isinstance(quote, bool) or not isinstance(quote, (int, float)):
            befunde.append("kreislauf: wiederverwendungsquote muss eine Zahl sein")
        elif not 0.0 <= quote <= 1.0:
            befunde.append("kreislauf: wiederverwendungsquote muss in [0, 1] liegen")
    ausschuss = kennzahlen.get("ausschuss")
    if ausschuss is not None:
        if isinstance(ausschuss, bool) or not isinstance(ausschuss, (int, float)) or ausschuss < 0:
            befunde.append("kreislauf: ausschuss muss >= 0 sein")
    einsparung = kennzahlen.get("einsparungsbehauptung")
    if isinstance(einsparung, str) and einsparung.strip():
        verlagerung = kennzahlen.get("verlagerungspruefung")
        if not isinstance(verlagerung, dict) or verlagerung.get("geprueft") is not True:
            befunde.append(
                "kreislauf: Einsparungsbehauptung ohne Verlagerungspruefung "
                "verweigert (KEINE EINSPARUNG AUS EINER TEILGRENZE; "
                "REUSE rebound_verlagerung-Denkregel)"
            )
        elif not isinstance(verlagerung.get("ergebnis"), str) or not verlagerung["ergebnis"].strip():
            befunde.append("kreislauf: verlagerungspruefung.ergebnis fehlt")
    return (not befunde), befunde


def pruefe_ueberfaellig(daten: Dict[str, Any], heute: str) -> Optional[str]:
    """naechste_pruefung.datum in der Vergangenheit ist ein BEFUND."""
    pruefung = daten.get("naechste_pruefung")
    if not isinstance(pruefung, dict):
        return None
    datum = pruefung.get("datum")
    if isinstance(datum, str) and datum.strip() and datum.strip() < heute.strip():
        return (
            f"naechste_pruefung.datum {datum} liegt vor dem Prueftag {heute} "
            "(ueberfaellig, kein stiller Auslauf)"
        )
    return None


DOMAEN_PRUEFER = {
    "energie": validiere_energie,
    "digital": validiere_digital,
    "kreislauf": validiere_kreislauf,
}


def validiere_modul(daten: Any, domaene: str, heute: str = "2026-11-28") -> Tuple[bool, List[str]]:
    """Vollpruefung: Nachweisblock + Domaene + Ueberfaelligkeit."""
    if domaene not in DOMAENEN:
        return False, [f"domaene: {domaene!r} unbekannt (erlaubt: {DOMAENEN})"]
    if not isinstance(daten, dict):
        return False, ["Modulnachweis: muss ein Objekt sein"]
    ok_block, befunde = validiere_nachweisblock(daten)
    ok_domaene, dom_befunde = DOMAEN_PRUEFER[domaene](daten)
    befunde.extend(dom_befunde)
    befund_datum = pruefe_ueberfaellig(daten, heute)
    if befund_datum:
        befunde.append(befund_datum)
    return ok_block and ok_domaene and not befunde, befunde


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(
        description="V91 Modulvertraege (Issue #526; FORM != MESSUNG)"
    )
    parser.add_argument(
        "--self-check", action="store_true",
        help="synthetischer Fixture-Selbstcheck (SYNTHETIC_TEST_DATA != MESSUNG)",
    )
    args = parser.parse_args(argv)
    if not args.self_check:
        print("usage: --self-check", file=sys.stderr)
        return 2

    fixture_energie = {
        "module_id": "MOD-ENERGIE-SELF",
        "ziel": "Versorgungssicherheit und Wirkungsgrad",
        "systemgrenze": "Hausanschluss V91-Knoten 1",
        "messung": {"groesse": "elektrische Energie", "einheit": "kWh",
                    "definition": "Zaehlerdifferenz", "zeitraum": "2026-11"},
        "quelle": {"referenz": "zaehler/2026-11.jsonl", "zeitstempel": "2026-11-28T22:00Z",
                   "methode": "Zaehlerablesung", "rohdaten": "ledger://zaehler",
                   "unsicherheit": "+/-0.5%", "grenzen": "keine Pauschalisierung"},
        "status": "UNKNOWN",
        "autorisierung": {"rollen": ["BETREIBER"]},
        "baseline": "UNKNOWN",
        "ergebnis": {"e_gesamt_kwh": 100.0, "e_nutz_kwh": 40.0, "eta": 0.4},
        "nebenwirkungen": {"bekannt": "keine"},
        "rollback": "NOT_AVAILABLE",
        "naechste_pruefung": {"schritt": "echte Zaehlerdaten verbinden",
                              "rolle": "BETREIBER", "datum": "2026-12-31"},
    }
    ok, befunde = validiere_modul(fixture_energie, "energie")
    schlecht_ok, schlecht_befunde = validiere_modul(
        dict(fixture_energie, ergebnis={"e_gesamt_kwh": 100.0, "e_nutz_kwh": 40.0, "eta": 0.9}),
        "energie",
    )
    ergebnis = {
        "mechanismus": "getestet",
        "reale_messung": "NICHT_GEPRUEFT",
        "self_check": "PASS" if ok and not schlecht_ok else "FEHLER",
        "guelig": ok,
        "widerspruch_erkannt": bool(schlecht_befunde),
    }
    print(json.dumps(ergebnis, indent=2))
    return 0 if ok and not schlecht_ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
