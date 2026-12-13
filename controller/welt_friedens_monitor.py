"""
V91-SYSTEM-HEADER (AGATHON-SEALED v2.4)
---------------------------------------------------------------------
STATUS: ACTIVE | VERIFICATION: REQUIRED (CLAIM != EVIDENCE)
AXIOM: Schöpfung dient dem Erhalt, der Regeneration und der Zukunft.
---------------------------------------------------------------------
Welt- und Friedensmonitor: ZWEI GETRENNTE, NUR LESENDE
Bewertungsfunktionen (Betreiber-Empfehlung 13.12.2026: Friedensmonitor
und weltweiten Nachrichtenmonitor zusammenfuehren, getrennte read-only
Funktionen; vorher war der Friedensmonitor nur ein ANTRAG).

Kontrakt (READ-ONLY, UNKNOWN != PASS, CLAIM != EVIDENCE):

1. REUSE: Meldungs-Gueltigkeit baut auf dem Vertrag aus daily_report
   (_entry_ok: claim/source/date als nicht-leere Strings), kein
   Zweitvertrag (NO_DUPLICATE_SYSTEMS). Bewertungsmassstab ist
   ALLEINVERBINDLICH docs/V91-WELTBERICHT-REGELN.md (drei Gewinntypen,
   Fuenf-Stufen als ANZEIGE des MAX-BEST-2.0-Pruefstatus); dieses
   Modul ZAEHLT nur, es bewertet nicht neu.
2. GETRENNT: wertet_weltmonitor (NATURGEWINN, RESSOURCENGEWINN,
   MENSCHHEITSGEWINN, BAD_NEWS) und wertet_friedensmonitor (KONFLIKT,
   ZIVILE_GEFAEHRDUNG, DEESKALATION, WIEDERAUFBAU) teilen KEINE
   Kategorien und werfen KEINE Meldungen des jeweils anderen weg.
3. Ehrlichkeit: stufe GRUEN nur mit pruefstatus BELEGT
   (CLAIM != EVIDENCE, SZENARIO != ERREICHT); ereignis_datum nach
   veroeffentlichungs_datum ist ein Verstoss; keine gueltige Meldung
   = UNKNOWN, nie geraten.
4. Fail-closed: malformed Wurzel/Meldungen = INPUT_ERROR (exit 3);
   einzelne ungueltige Meldungen werden MIT Begrundung gefuehrt und
   ergeben exit 1, nichts wird still unterschlagen.
5. Stdlib-only, kein Netz, keine Dateischreibzugriffe, kein Betrieb.
   MONITOR != WAHRHEIT, MONITOR != EINGRIFF, DETECTION !=
   AUTHORIZATION; reale Eingriffe bleiben allowlist-pflichtig je
   Aktion. exit 0/1/3.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

_REPO_ROOT = Path(__file__).resolve().parents[1]
_SKRIPT_ORDNER = Path(__file__).resolve().parent
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))
# #460-Schatten-Reparatur (Vorbild workload_norm.py, Reparatur 27.11.2026):
# Im Skript-Modus liegt controller/ selbst auf sys.path und
# controller/controller.py schattet dann das Namespace-Paket 'controller'
# (ModuleNotFoundError: 'controller' is not a package). Der Skript-Ordner
# wird deshalb VOR dem ersten controller-Import idempotent entfernt.
while str(_SKRIPT_ORDNER) in sys.path:
    sys.path.remove(str(_SKRIPT_ORDNER))

from controller.daily_report import _entry_ok  # REUSE, PR #130 Vertrag

WELT_KATEGORIEN = ("NATURGEWINN", "RESSOURCENGEWINN", "MENSCHHEITSGEWINN", "BAD_NEWS")
FRIEDEN_KATEGORIEN = ("KONFLIKT", "ZIVILE_GEFAEHRDUNG", "DEESKALATION", "WIEDERAUFBAU")
STUFEN = ("GRUEN", "GELB", "BLAU", "NEUTRAL", "ROT")
PRUEFSTATUSSE = ("BELEGT", "NICHT_GEPRUEFT", "FORSCHUNG", "IN_ENTWICKLUNG", "NEGATIV_BEFUND")

PFLICHTFELDER = (
    "kategorie",
    "quelle",
    "ereignis_datum",
    "veroeffentlichungs_datum",
    "sachverhalt",
    "pruefstatus",
    "stufe",
)
OPTIONALFELDER = ("bedeutung", "konsequenz")

EXIT_OK = 0
EXIT_VIOLATIONS = 1
EXIT_INPUT_ERROR = 3

_DATUM_RE = re.compile(r"^[0-9]{4}-[0-9]{2}-[0-9]{2}$")


class MonitorInputError(Exception):
    """Malformed input (fail-closed)."""


def _meldung_fehler(meldung, kategorien):
    """Alle Verstoesse EINER Meldung als Liste (leer = gueltig)."""
    fehler = []
    if not isinstance(meldung, dict):
        return ["meldung ist kein Objekt"]
    for feld in PFLICHTFELDER:
        wert = meldung.get(feld)
        if not isinstance(wert, str) or not wert.strip():
            fehler.append("pflichtfeld %s fehlt oder ist leer" % feld)
    if not _entry_ok({
        "claim": meldung.get("sachverhalt", ""),
        "source": meldung.get("quelle", ""),
        "date": meldung.get("veroeffentlichungs_datum", ""),
    }):
        fehler.append("basisvertrag daily_report._entry_ok nicht erfuellt")
    for feld in OPTIONALFELDER:
        wert = meldung.get(feld)
        if wert is not None and (not isinstance(wert, str) or not wert.strip()):
            fehler.append("optionalfeld %s ist kein nicht-leerer String" % feld)
    kategorie = meldung.get("kategorie")
    if isinstance(kategorie, str) and kategorie not in kategorien:
        fehler.append("kategorie %r nicht in %s" % (kategorie, "/".join(kategorien)))
    stufe = meldung.get("stufe")
    if isinstance(stufe, str) and stufe.strip() and stufe not in STUFEN:
        fehler.append("stufe %r nicht in %s" % (stufe, "/".join(STUFEN)))
    status = meldung.get("pruefstatus")
    if isinstance(status, str) and status.strip() and status not in PRUEFSTATUSSE:
        fehler.append("pruefstatus %r nicht in %s" % (status, "/".join(PRUEFSTATUSSE)))
    e_datum = meldung.get("ereignis_datum")
    v_datum = meldung.get("veroeffentlichungs_datum")
    for name, wert in (("ereignis_datum", e_datum), ("veroeffentlichungs_datum", v_datum)):
        if isinstance(wert, str) and wert.strip() and not _DATUM_RE.match(wert):
            fehler.append("%s ist kein ISO-Datum YYYY-MM-DD" % name)
    if (isinstance(e_datum, str) and isinstance(v_datum, str)
            and _DATUM_RE.match(e_datum) and _DATUM_RE.match(v_datum)
            and e_datum > v_datum):
        fehler.append("ereignis_datum liegt nach veroeffentlichungs_datum")
    if stufe == "GRUEN" and status != "BELEGT":
        fehler.append("stufe GRUEN ohne pruefstatus BELEGT (CLAIM != EVIDENCE)")
    return fehler


def _zaehle(meldungen, kategorien):
    """Kern: Zaehlung je Kategorie/Stufe/Pruefstatus + Verstossliste."""
    if not isinstance(meldungen, list):
        raise MonitorInputError("meldungen ist keine Liste")
    kategorie_zaehler = {k: 0 for k in kategorien}
    stufe_zaehler = {s: 0 for s in STUFEN}
    status_zaehler = {p: 0 for p in PRUEFSTATUSSE}
    verstoesse = []
    gueltig = 0
    for index, meldung in enumerate(meldungen):
        fehler = _meldung_fehler(meldung, kategorien)
        if fehler:
            verstoesse.append({"index": index, "fehler": fehler})
            continue
        gueltig += 1
        kategorie_zaehler[meldung["kategorie"]] += 1
        stufe_zaehler[meldung["stufe"]] += 1
        status_zaehler[meldung["pruefstatus"]] += 1
    leer = (gueltig == 0)
    lage = {
        "funktion": "read-only",
        "gueltige_meldungen": gueltig,
        "gesamt_tendenz": "UNKNOWN" if leer else None,
        "kategorien": dict(kategorie_zaehler),
        "stufen": dict(stufe_zaehler),
        "pruefstatusse": dict(status_zaehler),
        "verstoesse": verstoesse,
    }
    if leer:
        lage["gesamt_tendenz"] = "UNKNOWN"
    elif stufe_zaehler["GRUEN"] > 0 and stufe_zaehler["ROT"] > 0:
        lage["gesamt_tendenz"] = "GEMISCHT"
    elif stufe_zaehler["GRUEN"] > 0:
        lage["gesamt_tendenz"] = "BESSER"
    elif stufe_zaehler["ROT"] > 0:
        lage["gesamt_tendenz"] = "SCHLECHTER"
    else:
        lage["gesamt_tendenz"] = "NEUTRAL"
    return lage


def wertet_weltmonitor(meldungen):
    """GETRENNTE Funktion 1: Weltweite Nachrichten (nur lesend)."""
    return _zaehle(meldungen, WELT_KATEGORIEN)


def wertet_friedensmonitor(meldungen):
    """GETRENNTE Funktion 2: Friedenslage (nur lesend)."""
    return _zaehle(meldungen, FRIEDEN_KATEGORIEN)


def max_best_auswertung(welt_lage, frieden_lage):
    """NUR LESENDE Sammelauswertung beider Lagebilder: keine Aktion,
    kein Eingriff, keine Abschaltung (DETECTION != AUTHORIZATION)."""
    ergebnis = {
        "uebernehmbar_gruen_belegt": 0,
        "zu_pruefen_gelb_blau": 0,
        "nicht_geprueft": 0,
        "handlungsbedarf_rot": 0,
        "quelle": "weltmonitor+friedensmonitor",
    }
    for lage in (welt_lage, frieden_lage):
        if not isinstance(lage, dict):
            raise MonitorInputError("lage ist kein Objekt")
        stufen = lage.get("stufen")
        statusse = lage.get("pruefstatusse")
        if not isinstance(stufen, dict) or not isinstance(statusse, dict):
            raise MonitorInputError("lage ohne stufen/pruefstatusse")
        ergebnis["uebernehmbar_gruen_belegt"] += stufen.get("GRUEN", 0)
        ergebnis["zu_pruefen_gelb_blau"] += stufen.get("GELB", 0) + stufen.get("BLAU", 0)
        ergebnis["nicht_geprueft"] += statusse.get("NICHT_GEPRUEFT", 0)
        ergebnis["handlungsbedarf_rot"] += stufen.get("ROT", 0)
    if (ergebnis["uebernehmbar_gruen_belegt"] == 0
            and ergebnis["zu_pruefen_gelb_blau"] == 0
            and ergebnis["nicht_geprueft"] == 0
            and ergebnis["handlungsbedarf_rot"] == 0):
        ergebnis["gesamturteil"] = "UNKNOWN"
    elif ergebnis["uebernehmbar_gruen_belegt"] > 0 and ergebnis["handlungsbedarf_rot"] > 0:
        ergebnis["gesamturteil"] = "GEMISCHT"
    elif ergebnis["uebernehmbar_gruen_belegt"] > 0:
        ergebnis["gesamturteil"] = "UEBERNEHMEN_MOEGLICH"
    else:
        ergebnis["gesamturteil"] = "PRUEFEN"
    return ergebnis


def _self_check():
    return {
        "mechanismus": "getestet",
        "modus": "read-only",
        "datenfeed": "NICHT_VERFUEGBAR",
        "echte_meldungen": "NICHT_GEPRUEFT",
        "betrieb": "SCRIPTED != BETRIEB",
    }


def _lies_eingabe(pfad):
    try:
        with open(pfad, "r", encoding="utf-8") as handle:
            raw = json.load(handle)
    except (OSError, ValueError) as fehler:
        raise MonitorInputError("eingabe unlesbar: %s" % fehler)
    if not isinstance(raw, dict):
        raise MonitorInputError("eingabe ist kein JSON-Objekt")
    for schluessel in ("weltmonitor", "friedensmonitor"):
        if schluessel not in raw:
            raise MonitorInputError("eingabe ohne schluessel %s" % schluessel)
    return raw


def main(argv=None):
    parser = argparse.ArgumentParser(description="V91 Welt- und Friedensmonitor (read-only)")
    parser.add_argument("--input", help="Pfad zur JSON-Eingabedatei")
    parser.add_argument("--self-check", action="store_true")
    args = parser.parse_args(argv)

    if args.self_check:
        print(json.dumps(_self_check(), sort_keys=True))
        return EXIT_OK
    if not args.input:
        parser.error("--input oder --self-check erforderlich")

    try:
        raw = _lies_eingabe(args.input)
        welt_lage = wertet_weltmonitor(raw["weltmonitor"])
        frieden_lage = wertet_friedensmonitor(raw["friedensmonitor"])
        auswertung = max_best_auswertung(welt_lage, frieden_lage)
    except MonitorInputError as fehler:
        print(json.dumps({"fehler_status": "INPUT_ERROR", "meldung": str(fehler)}))
        return EXIT_INPUT_ERROR

    bericht = {
        "weltmonitor": welt_lage,
        "friedensmonitor": frieden_lage,
        "max_best_auswertung": auswertung,
    }
    print(json.dumps(bericht, sort_keys=True))
    hat_verstoesse = bool(welt_lage["verstoesse"] or frieden_lage["verstoesse"])
    return EXIT_VIOLATIONS if hat_verstoesse else EXIT_OK


if __name__ == "__main__":
    sys.exit(main())
