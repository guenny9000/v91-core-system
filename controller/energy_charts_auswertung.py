#!/usr/bin/env python3
"""
V91-SYSTEM-HEADER (AGATHON-SEALED v2.4)
---------------------------------------------------------------------
STATUS: ACTIVE | VERIFICATION: REQUIRED (CLAIM != EVIDENCE)
AXIOM: Schöpfung dient dem Erhalt, der Regeneration und der Zukunft.
---------------------------------------------------------------------

Energy-Charts-Ledger-Auswertung: nur-lesende, deterministische Ist-Aufnahme
des RESOURCE_DAILY-Bestands (HashChainLedger-JSONL, geschrieben von
controller/energy_charts_adapter.py). Zweck: den VORHANDENEN Messbestand
einer Metrik als fensterbegrenzte Beschreibung (Anzahl, Min, Max, Median,
Mittelwert, Zeitraum) auszuweisen, damit spaetere Vergleiche und Berichte
auf eine reproduzierbare Zahl statt auf Einzelabrufe verweisen koennen
(#592: Baselines/Vorher-Nachher brauchen sichtbare Datenluecken und
Fenster; UNKNOWN bleibt UNKNOWN).

REUSE-Abgrenzung (NO_DUPLICATE_SYSTEMS):
- controller/ledger.py bleibt ALLEINVERBINDLICH fuer Ketten-Verifikation
  (verify_chain) und das Schreiben (HashChainLedger). Dieses Modul
  verifiziert die Kette NUR durch Aufruf von verify_chain und schreibt
  nie in das Ledger (100 % nur-lesend).
- controller/energy_charts_adapter.py bleibt ALLEINVERBINDLICH fuer den
  echten Abruf (poll_once) und das Anhaengen der Records.
- controller/energy_ledger_export.py bleibt ALLEINVERBINDLICH fuer den
  CSV-Export in das impact.py-Zeilenformat (Gueltigkeits-Bewertung bleibt
  dort und in impact.py). Dieses Modul bewertet NICHT, es beschreibt
  bestaende; es erzeugt KEINE zweite Impact-Definition.
- controller/baseline_register.py bleibt ALLEINVERBINDLICH fuer
  Vorher-/Nachher-Registrierung echter Messreihen. Diese Auswertung ist
  KEINE Baseline im Sinne des Registers (ANBIETERWERT != EIGENE MESSUNG,
  KATALOG-Bestand != Messpfad-Baseline).

Regeln (fail-closed):
- Vor jeder Auswertung wird die Kette verifiziert; ist sie ungueltig,
  wird KEINE Zahl ausgegeben (KETTE_UNGUELTIG, kein stiller Teilimport).
- Kaputte Registerzeilen stoppen die Auswertung (ValueError), nichts wird
  still uebersprungen (KEINE_IMPUTATION).
- Nur Records mit status == "VALID" und endlichem numerischen "wert"
  fliessen in Min/Max/Median/Mittelwert ein. Records ohne gueltigen Wert
  werden je Status gezaehlt und ausgewiesen, NIEMALS durch 0 oder
  Schaetzwerte ersetzt (UNKNOWN != PASS).
- Eine Metrik ohne gueltigen Wert bleibt NICHT_GEPRUEFT (keine Zahlen).
- bis_seq begrenzt das Fenster auf seq <= bis_seq (fensterstabil gegen
  spaetere Appends); ohne Angabe gilt der ganze Bestand.
- Mittelwert/Median sind CALCULATED aus dem Bestand; sie sind keine
  Wahrheit ueber die Anlage und keine Vorhersage (AUSWERTUNG !=
  VORHERSAGE, VERGANGENHEIT != ZUKUNFT).

Ehrliche Grenzen:
- ANBIETERWERT != EIGENE MESSUNG: Quelle bleibt energy-charts (Datenbasis
  ENTSO-E Transparency, Lizenz CC BY 4.0 Fraunhofer ISE).
- RECORD == LETZTER SLOT je Abruf: die Auswahl der Abrufzeitpunkte
  praegt die Verteilung; der Median ueber Tageswerte ist KEIN
  Lastgang-Profil und keine Repraesentativmessung.
- WIRKUNG AUSSEN: UNKNOWN. Diese Auswertung reduziert, speichert oder
  schaltet nichts (KEIN Eingriff, KEIN Daemon, KEIN Netz).
"""

from __future__ import annotations

import argparse
import json
import math
import os
import statistics
import sys
from typing import Any

try:
    from controller.ledger import verify_chain
except ImportError:  # direkter Start aus controller/ (flat-Pfad)
    from ledger import verify_chain

STATUS_BEWERTUNG = "ANBIETERWERT"
STATUS_VERARBEITUNG = "CALCULATED"


class AuswertungError(ValueError):
    """Ungueltiger Bestand oder ungueltige Eingabe; Auswertung verweigert."""


def lade_records(pfad: str) -> list[dict[str, Any]]:
    """Ledger-Zeilen lesen; kaputte Zeilen stoppen fail-closed."""
    if not os.path.exists(pfad):
        raise AuswertungError(f"Ledger-Datei nicht gefunden: {pfad}")
    records: list[dict[str, Any]] = []
    with open(pfad, encoding="utf-8") as fh:
        for nr, zeile in enumerate(fh, 1):
            if not zeile.strip():
                continue
            try:
                records.append(json.loads(zeile))
            except ValueError as exc:
                raise AuswertungError(f"Zeile {nr}: MALFORMED") from exc
    return records


def _ist_endliche_zahl(wert: Any) -> bool:
    return isinstance(wert, (int, float)) and not isinstance(wert, bool) and math.isfinite(wert)


def auswertung(records: list[dict[str, Any]], bis_seq: int | None = None) -> dict[str, Any]:
    """Beschreibende Ist-Aufnahme je Metrik; nur-lesend, KEINE_IMPUTATION."""
    if bis_seq is not None and (not isinstance(bis_seq, int) or bis_seq < 0):
        raise AuswertungError("bis_seq muss eine nicht-negative Ganzzahl sein")
    fenster = [r for r in records if bis_seq is None or r.get("seq", -1) <= bis_seq]

    metriken: dict[str, list[dict[str, Any]]] = {}
    for rec in fenster:
        payload = rec.get("payload") or {}
        metrik = payload.get("metrik")
        if not isinstance(metrik, str) or not metrik:
            raise AuswertungError(f"seq {rec.get('seq')}: Metrik fehlt")
        metriken.setdefault(metrik, []).append(rec)

    je_metrik: dict[str, Any] = {}
    for metrik, group in sorted(metriken.items()):
        status_zaehler: dict[str, int] = {}
        werte: list[float] = []
        quelle_zeitpunkte: list[str] = []
        seqs: list[int] = []
        for rec in group:
            payload = rec["payload"]
            status = str(payload.get("status", "UNBEKANNT"))
            status_zaehler[status] = status_zaehler.get(status, 0) + 1
            wert = payload.get("wert")
            if status == "VALID" and _ist_endliche_zahl(wert):
                werte.append(float(wert))
                seqs.append(int(rec["seq"]))
                qts = payload.get("quelle_ts")
                if isinstance(qts, str):
                    quelle_zeitpunkte.append(qts)
        eintrag: dict[str, Any] = {
            "n_records": len(group),
            "n_gueltig": len(werte),
            "status_zaehler": status_zaehler,
        }
        if werte:
            eintrag.update(
                {
                    "status": "AUSGEWERTET",
                    "min": round(min(werte), 4),
                    "max": round(max(werte), 4),
                    "median": round(statistics.median(werte), 4),
                    "mittelwert": round(statistics.mean(werte), 4),
                    "seq_bereich": [min(seqs), max(seqs)],
                    "erste_quelle_ts": min(quelle_zeitpunkte) if quelle_zeitpunkte else None,
                    "letzte_quelle_ts": max(quelle_zeitpunkte) if quelle_zeitpunkte else None,
                }
            )
        else:
            eintrag["status"] = "NICHT_GEPRUEFT"
        je_metrik[metrik] = eintrag

    return {
        "schema": "v91.energy_charts_auswertung.v1",
        "n_records_fenster": len(fenster),
        "bis_seq": bis_seq,
        "bewertung": STATUS_BEWERTUNG,
        "verarbeitung": STATUS_VERARBEITUNG,
        "keine_imputation": True,
        "grenzen": (
            "ANBIETERWERT != EIGENE MESSUNG, AUSWERTUNG != VORHERSAGE, "
            "VERGANGENHEIT != ZUKUNFT, RECORD == LETZTER SLOT je Abruf, "
            "WIRKUNG AUSSEN: UNKNOWN, KEIN Eingriff, KEIN Daemon, KEIN Netz"
        ),
        "metriken": je_metrik,
    }


def auswertung_datei(pfad: str, bis_seq: int | None = None) -> dict[str, Any]:
    """Kette verifizieren (REUSE verify_chain), dann auswerten; fail-closed."""
    report = verify_chain(pfad)
    if not report["chain_valid"]:
        raise AuswertungError(f"KETTE_UNGUELTIG: {report['errors'][:3]}")
    records = lade_records(pfad)
    if report["records_checked"] != len(records):
        raise AuswertungError("KETTEN_REPORT_UNVOLLSTAENDIG")
    return auswertung(records, bis_seq=bis_seq)


def _fixtureSelbstpruefung() -> None:
    import tempfile

    try:
        from controller.ledger import HashChainLedger
    except ImportError:  # direkter Start aus controller/ (flat-Pfad)
        from ledger import HashChainLedger

    def payload(seq_tag: int, metrik: str, wert, status: str) -> dict[str, Any]:
        return {
            "metrik": metrik,
            "quelle": "energy-charts",
            "quelle_ts": f"2026-12-0{seq_tag}T00:00:00+00:00",
            "region": "de",
            "sensor_id": "energy-charts:de",
            "status": status,
            "wert": wert,
            "einheit": "anteil" if metrik == "demo_anteil" else "MW",
            "zeitfenster_stunden": 24,
        }

    with tempfile.TemporaryDirectory() as tmp:
        pfad = os.path.join(tmp, "selfcheck_ledger.jsonl")
        instanz = HashChainLedger(pfad)
        for i, (metrik, wert, status) in enumerate(
            [
                ("demo_anteil", 0.2, "VALID"),
                ("demo_anteil", 0.4, "VALID"),
                ("demo_anteil", 0.6, "VALID"),
                ("demo_anteil", None, "NICHT_GEPRUEFT"),
                ("demo_last_mw", 100.0, "VALID"),
            ]
        ):
            instanz.append(payload(i, metrik, wert, status), timestamp=f"2026-12-0{i}T01:00:00+00:00")
        ergebnis = auswertung_datei(pfad)
        anteil = ergebnis["metriken"]["demo_anteil"]
        if not (
            anteil["n_gueltig"] == 3
            and anteil["status_zaehler"]["NICHT_GEPRUEFT"] == 1
            and anteil["min"] == 0.2
            and anteil["max"] == 0.6
            and anteil["median"] == 0.4
            and anteil["mittelwert"] == 0.4
        ):
            raise AuswertungError(f"SELF_CHECK_FEHLER: {json.dumps(ergebnis, sort_keys=True)}")
        last = ergebnis["metriken"]["demo_last_mw"]
        if last["n_gueltig"] != 1 or last["mittelwert"] != 100.0:
            raise AuswertungError("SELF_CHECK_FEHLER: demo_last_mw")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Nur-lesende Ist-Aufnahme des Energy-Charts-Ledgers")
    parser.add_argument("--ledger", help="Pfad zur Ledger-JSONL-Datei")
    parser.add_argument("--bis-seq", type=int, default=None, help="Fenster: nur seq <= bis-seq auswerten")
    parser.add_argument("--self-check", action="store_true", help="Fixture-Selbstpruefung ohne Repository-Dateien")
    args = parser.parse_args(argv)

    if args.self_check:
        try:
            _fixtureSelbstpruefung()
        except AuswertungError as exc:
            print(f"SELF_CHECK_FEHLER: {exc}", file=sys.stderr)
            return 1
        print(json.dumps({"self_check": "PASS", "mechanismus": "getestet", "echter_bestand": "NICHT_GEPRUEFT"}, sort_keys=True))
        return 0

    if not args.ledger:
        parser.error("--ledger oder --self-check angeben")
        return 1
    try:
        ergebnis = auswertung_datei(args.ledger, bis_seq=args.bis_seq)
    except AuswertungError as exc:
        print(f"AUSWERTUNG_VERWEIGERT: {exc}", file=sys.stderr)
        return 2
    print(json.dumps(ergebnis, sort_keys=True, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
