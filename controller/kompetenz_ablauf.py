#!/usr/bin/env python3
"""
V91-SYSTEM-HEADER (AGATHON-SEALED v2.4)
---------------------------------------------------------------------
STATUS: ACTIVE | VERIFICATION: REQUIRED (CLAIM != EVIDENCE)
AXIOM: Schöpfung dient dem Erhalt, der Regeneration und der Zukunft.
---------------------------------------------------------------------
Garten Edendorf Block 23a: Ablaufpruefung fuer das Kompetenzregister.

Zweck
-----
Umsetzung von Befund B aus dem Block-23a-Integrationsaudit (PR #831):
Der Katalog leitet Pruefrhythmen ab (Stufe 2: 24 Monate, Stufe 3:
12 Monate, controller/garten_berufsfelder.PRUEFINTERVALL), aber die
Statusableitung im Kompetenzregister wertet diese Fristen NICHT aus.
Alte Nachweise plus alte Freigaben koennen unbegrenzt als BELEGT
erscheinen. Dieses Modul leitet die zeitliche Gueltigkeit READ-ONLY
ab und verhindert, dass ein ueberfaelliger Nachweis weiter still
als BELEGT gilt (ABGELAUFEN statt BELEGT, NIEMALS 0-Ersatz).

Entwurfsentscheidungen (REUSE, keine zweite Wahrheit)
-----------------------------------------------------
- KEIN zweites Register: gelesen wird dieselbe append-only Hash-Kette
  (controller/ledger.py). Kettenintegritaet bleibt Massstab
  (verify_chain); bei Manipulation ist das Ergebnis UNKNOWN.
- Die Statuslogik ZIEL/IN_PRUEFUNG/BELEGT bleibt allein im
  Kompetenzregister (controller/garten_kompetenzregister.py). Dieses
  Modul ergaenzt NUR die zeitliche Komponente und aendert keine
  gespeicherten Daten (ABLEITUNG != SCHREIBEN).
- Pruefintervalle kommen aus dem Katalog (PRUEFINTERVALL,
  ANNAHME/Richtwerte, keine gesetzlichen Fristen) und werden je
  Verantwortungsstufe uebergeben. Die Verknuepfung Modul ->
  Berufsfeld-ID ist Befund A aus PR #831 und bleibt OFFEN.
- Gueltigkeitsbasis ist das DATUM des jeweils massgeblichen Nachweises
  (PRAXIS/EXTERNE_QUALIFIKATION) beziehungsweise der Zeitstempel der
  letzten gueltigen Vier-Augen-Freigabe im Ledger, je das Juengste.
- 'jetzt' ist injizierbar (Pflicht-Parameter in der Funktion, im CLI
  optional mit ehrlichem UTC-Default). Naive Zeitstempel sind
  fail-closed UNKNOWN, nie PASS.

Ehrliche Grenzen
----------------
- ABLAUF != ENTZUG: ABGELAUFEN ist eine Anzeige, keine automatische
  Ruecknahme; Ruecknahme/Sperre/Wiederfreigabe als Ledger-Ereignisse
  bleiben eine eigene, getrennt zu testende Erweiterung (PR #831
  Befund B, Ereignisreihenfolge: eine spaetere Sperre darf nicht von
  einem aelteren positiven Eintrag ueberstimmt werden).
- STUFE != RECHT: Prueffristen sind lokale Richtwerte (ANNAHME) und
  vor produktiver Nutzung fachlich zu validieren.
- STATUS != WIRKUNG: auch BELEGT_GUELTIG ist ein dokumentierter
  Registerzustand, kein zertifizierter Abschluss.
- Kein Netzwerk, keine Ausfuehrung, keine Bewertung von Personen.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from datetime import datetime, timedelta, timezone
from typing import Any, Iterable

# #460-Schatten-Reparatur (workload_norm.py-Muster): im Skriptmodus
# schattet controller/controller.py das Namespace-Paket; der Skript-
# Ordner wird deshalb entfernt (idempotent), bevor ROOT eingefuegt wird.
_SCRIPT_DIR = str(os.path.dirname(os.path.abspath(__file__)))
while _SCRIPT_DIR in sys.path:
    sys.path.remove(_SCRIPT_DIR)
_ROOT = str(os.path.dirname(_SCRIPT_DIR))
if _ROOT not in sys.path:
    sys.path.insert(0, _ROOT)

try:
    from controller.ledger import verify_chain
except ModuleNotFoundError:
    # Legacy-Flat-Import: controller-Ordner ANHAENGEN (nicht vorne),
    # damit das Paket 'controller' nicht erneut schattet (#460-Lektion).
    sys.path.append(_SCRIPT_DIR)
    from ledger import verify_chain

try:
    from controller.garten_berufsfelder import PRUEFINTERVALL
except ImportError:  # direkter Start aus controller/ (flat-Pfad)
    from garten_berufsfelder import PRUEFINTERVALL

NACHWEIS_ARTEN_MASSGEBLICH = ("PRAXIS", "EXTERNE_QUALIFIKATION")
AUSGABE_STATUS = (
    "BELEGT_GUELTIG",
    "BELEGT_UNBEFRISTET",
    "ABGELAUFEN",
    "NICHT_BELEGT",
    "UNKNOWN",
)


def _parse_zeit(text: Any, feld: str) -> datetime:
    """ISO-8601 mit Zeitzone; naive Werte sind fail-closed."""
    if not isinstance(text, str) or not text.strip():
        raise ValueError(feld + " fehlt oder ist kein Text")
    try:
        wert = datetime.fromisoformat(text.replace("Z", "+00:00"))
    except ValueError as exc:
        raise ValueError(feld + " muss ISO-8601 sein") from exc
    if wert.tzinfo is None or wert.utcoffset() is None:
        raise ValueError(feld + " braucht eine Zeitzone (NAIV != ZEITSTEMPEL)")
    return wert


def _plus_monate(basis: datetime, monate: int) -> datetime:
    """Monatsaddition ohne Kalenderbibliothek (Monatsende-Clamp)."""
    jahr = basis.year + (basis.month - 1 + monate) // 12
    monat = (basis.month - 1 + monate) % 12 + 1
    if basis.day > 28:
        probe = datetime(jahr, monat, 1, basis.hour, basis.minute, basis.second, tzinfo=basis.tzinfo)
        naechster = datetime(
            probe.year + (probe.month // 12), (probe.month % 12) + 1, 1, tzinfo=basis.tzinfo
        )
        tage = (naechster - datetime(probe.year, probe.month, 1, tzinfo=basis.tzinfo)).days
        tag = min(basis.day, tage)
    else:
        tag = basis.day
    return datetime(jahr, monat, tag, basis.hour, basis.minute, basis.second, tzinfo=basis.tzinfo)


def lies_ereignisse_mit_zeit(pfad: str) -> list[dict[str, Any]]:
    """Liest (timestamp, payload)-Paare; verifiziert NICHT die Kette.

    verify_chain bleibt Massstab und wird vom Aufrufer (bewerte_register)
    gepflegt; hier wird nur gelesen, keine zweite Kettenlogik erfunden.
    Unlesbare Zeilen werden uebersprungen, nicht erfunden.
    """
    paare: list[dict[str, Any]] = []
    if not os.path.exists(pfad):
        return paare
    with open(pfad, encoding="utf-8") as griff:
        for zeile in griff:
            if not zeile.strip():
                continue
            try:
                datensatz = json.loads(zeile)
            except ValueError:
                continue
            payload = datensatz.get("payload")
            timestamp = datensatz.get("timestamp")
            if isinstance(payload, dict) and isinstance(timestamp, str):
                paare.append({"timestamp": timestamp, "payload": payload})
    return paare


def bewerte_ablauf(
    ereignisse_mit_zeit: Iterable[dict[str, Any]],
    *,
    intervall_monate: int | None,
    jetzt: datetime,
) -> dict[str, Any]:
    """Leitet die zeitliche Gueltigkeit ab (reine Funktion, kein I/O).

    UNKNOWN bleibt UNKNOWN: fehlende/unlesbare Zeitstempel oder eine
    ungueltige Stufe fueren zu UNKNOWN, NIEMALS zu PASS oder 0-Ersatz.
    """
    if not isinstance(jetzt, datetime) or jetzt.tzinfo is None or jetzt.utcoffset() is None:
        return {
            "status": "UNKNOWN",
            "grund": "JETZT_NAIV",
            "hinweis": "UNKNOWN != PASS",
        }
    if intervall_monate is not None and (
        not isinstance(intervall_monate, int) or isinstance(intervall_monate, bool) or intervall_monate < 0
    ):
        raise ValueError("intervall_monate muss None oder int >= 0 sein")

    paare = list(ereignisse_mit_zeit)
    praxis_zeiten: list[datetime] = []
    freigabe_zeiten: list[datetime] = []
    try:
        for eintrag in paare:
            payload = eintrag.get("payload", {})
            if payload.get("ereignis") == "NACHWEIS" and payload.get("art") in NACHWEIS_ARTEN_MASSGEBLICH:
                praxis_zeiten.append(_parse_zeit(payload.get("datum"), "nachweis.datum"))
            if payload.get("ereignis") == "VIER_AUGEN" and payload.get("freigegeben") is True:
                freigabe_zeiten.append(_parse_zeit(eintrag.get("timestamp"), "vier_augen.timestamp"))
    except ValueError as fehler:
        return {"status": "UNKNOWN", "grund": "ZEITSTEMPEL_UNGUELTIG", "detail": str(fehler), "hinweis": "UNKNOWN != PASS"}

    hat_praxis = bool(praxis_zeiten)
    hat_freigabe = bool(freigabe_zeiten)
    if not (hat_praxis and hat_freigabe):
        registerstatus = "IN_PRUEFUNG" if (hat_praxis or hat_freigabe) else "ZIEL"
        return {
            "status": "NICHT_BELEGT",
            "registerstatus": registerstatus,
            "grund": "PRAXIS_ODER_FREIGABE_FEHLT",
            "hinweis": "ABLAUF NUR FUER BELEGT ANWENDBAR; STATUS != WIRKUNG",
        }

    basis = max(max(praxis_zeiten), max(freigabe_zeiten))
    if intervall_monate is None:
        return {
            "status": "BELEGT_UNBEFRISTET",
            "gueltigkeitsbasis": basis.isoformat(),
            "grund": "STUFE_1_OHNE_PRUEFINTERVALL",
            "hinweis": "UNBEFRISTET != EWIG; KATALOG-RICHTWERT FEHLT",
        }
    gueltig_bis = _plus_monate(basis, intervall_monate)
    if jetzt > gueltig_bis:
        return {
            "status": "ABGELAUFEN",
            "gueltigkeitsbasis": basis.isoformat(),
            "gueltig_bis": gueltig_bis.isoformat(),
            "grund": "PRUEFFRIST_UEBERSCHRITTEN",
            "hinweis": "ABLAUF != ENTZUG; ERNEUTE_PRUEFUNG MOEGLICH",
        }
    return {
        "status": "BELEGT_GUELTIG",
        "gueltigkeitsbasis": basis.isoformat(),
        "gueltig_bis": gueltig_bis.isoformat(),
        "restmonate": max(0, (gueltig_bis - jetzt).days // 30),
        "hinweis": "RICHTWERT != GESETZLICHE FRIST",
    }


def bewerte_register(pfad: str, *, modul_id: str, stufe: int, jetzt: datetime) -> dict[str, Any]:
    """Kettenpruefung + Ablaufbewertung fuer EIN Modul (read-only)."""
    if stufe not in PRUEFINTERVALL:
        return {
            "modul_id": modul_id,
            "stufe": stufe,
            "status": "UNKNOWN",
            "grund": "STUFE_UNBEKANNT",
            "hinweis": "UNKNOWN != PASS; FAIL-CLOSED",
        }
    bericht = verify_chain(pfad)
    if not bericht.get("chain_valid"):
        return {
            "modul_id": modul_id,
            "stufe": stufe,
            "status": "UNKNOWN",
            "grund": "KETTE_UNGUELTIG",
            "fehler": bericht.get("errors", [])[:3],
            "hinweis": "MANIPULATION; KEINE ABLEITUNG AUS UNVERIFIZIERTEN DATEN",
        }
    paare = [
        eintrag for eintrag in lies_ereignisse_mit_zeit(pfad)
        if eintrag.get("payload", {}).get("modul_id") == modul_id
    ]
    ergebnis = bewerte_ablauf(paare, intervall_monate=PRUEFINTERVALL[stufe], jetzt=jetzt)
    ergebnis["modul_id"] = modul_id
    ergebnis["stufe"] = stufe
    ergebnis["intervall_monate"] = PRUEFINTERVALL[stufe]
    ergebnis["mechanismus"] = "kompetenz_ablauf.v1"
    return ergebnis


def self_check() -> dict[str, Any]:
    """Kleine Struktursonde ohne Datenfiktion (CI, KEINE Betriebsbehauptung)."""
    jetzt = datetime(2026, 12, 16, tzinfo=timezone.utc)
    gueltig = bewerte_ablauf(
        [{"timestamp": "2026-12-01T00:00:00Z",
          "payload": {"ereignis": "NACHWEIS", "art": "PRAXIS", "datum": "2026-12-01T00:00:00+00:00"}},
         {"timestamp": "2026-12-02T00:00:00Z",
          "payload": {"ereignis": "VIER_AUGEN", "freigegeben": True}}],
        intervall_monate=24,
        jetzt=jetzt,
    )
    abgelaufen = bewerte_ablauf(
        [{"timestamp": "2024-01-01T00:00:00Z",
          "payload": {"ereignis": "NACHWEIS", "art": "PRAXIS", "datum": "2024-01-01T00:00:00+00:00"}},
         {"timestamp": "2024-01-02T00:00:00Z",
          "payload": {"ereignis": "VIER_AUGEN", "freigegeben": True}}],
        intervall_monate=12,
        jetzt=jetzt,
    )
    unbefristet = bewerte_ablauf(
        [{"timestamp": "2026-12-01T00:00:00Z",
          "payload": {"ereignis": "NACHWEIS", "art": "PRAXIS", "datum": "2026-12-01T00:00:00+00:00"}},
         {"timestamp": "2026-12-02T00:00:00Z",
          "payload": {"ereignis": "VIER_AUGEN", "freigegeben": True}}],
        intervall_monate=None,
        jetzt=jetzt,
    )
    unknown = bewerte_ablauf(
        [{"timestamp": "2026-12-01T00:00:00Z",
          "payload": {"ereignis": "NACHWEIS", "art": "PRAXIS", "datum": "2026-12-01"}}],
        intervall_monate=24,
        jetzt=jetzt,
    )
    ok = (
        gueltig.get("status") == "BELEGT_GUELTIG"
        and abgelaufen.get("status") == "ABGELAUFEN"
        and unbefristet.get("status") == "BELEGT_UNBEFRISTET"
        and unknown.get("status") == "UNKNOWN"
    )
    return {
        "mechanismus": "kompetenz_ablauf.v1",
        "getestet": ok,
        "reale_registerdaten": "NICHT_GEPRUEFT",
        "hinweis": "SELF-CHECK != BETRIEB",
    }


def main(argv: Iterable[str] | None = None) -> int:
    """CLI: read-only Ablaufbewertung eines Moduls im Register."""
    parser = argparse.ArgumentParser(
        prog="kompetenz_ablauf",
        description="Ablaufpruefung (PR #831 Befund B) fuer das Kompetenzregister.",
    )
    parser.add_argument("--ledger", help="Pfad zur Register-JSONL-Datei")
    parser.add_argument("--modul", help="modul_id im Register")
    parser.add_argument("--stufe", type=int, choices=sorted(PRUEFINTERVALL), help="Verantwortungsstufe (1/2/3)")
    parser.add_argument("--jetzt", help="ISO-8601 mit Zeitzone (Default: echte UTC-Zeit)")
    parser.add_argument("--self-check", action="store_true", help="Struktursonde ohne Daten")
    args = parser.parse_args(list(argv) if argv is not None else None)

    if args.self_check:
        bericht = self_check()
        print(json.dumps(bericht, ensure_ascii=True, sort_keys=True))
        return 0 if bericht["getestet"] else 2

    if not args.ledger or not args.modul or args.stufe is None:
        print(json.dumps({"fehler": "ledger, modul und stufe sind Pflicht"}, ensure_ascii=True))
        return 2
    if args.jetzt is None:
        jetzt = datetime.now(timezone.utc)
    else:
        try:
            jetzt = _parse_zeit(args.jetzt, "jetzt")
        except ValueError as fehler:
            print(json.dumps({"fehler": str(fehler)}, ensure_ascii=True))
            return 2
    try:
        ergebnis = bewerte_register(args.ledger, modul_id=args.modul, stufe=args.stufe, jetzt=jetzt)
    except ValueError as fehler:
        print(json.dumps({"fehler": str(fehler)}, ensure_ascii=True))
        return 2
    print(json.dumps(ergebnis, ensure_ascii=True, sort_keys=True))
    if ergebnis["status"] == "UNKNOWN":
        return 3
    if ergebnis["status"] == "BELEGT_GUELTIG":
        return 0
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
