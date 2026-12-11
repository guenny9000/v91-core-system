#!/usr/bin/env python3
"""
V91-SYSTEM-HEADER (AGATHON-SEALED v2.4)
---------------------------------------------------------------------
STATUS: ACTIVE | VERIFICATION: REQUIRED (CLAIM != EVIDENCE)
AXIOM: Schöpfung dient dem Erhalt, der Regeneration und der Zukunft.
---------------------------------------------------------------------

Tausch-Vertrag zwischen freiwilligen Teilnehmern (Dorf-/Knoten-Handel,
Betreiber-Entwurf 10.12.2026 'Dorf-Handel ohne Banken').

Vertrags-Journal = append-only HashChainLedger (controller/ledger.py,
REUSE, kein Zweit-Ledger, NO_DUPLICATE_SYSTEMS). Jede Statusaenderung
ist ein NEUES Ereignis; vergangene Ereignisse werden NIE veraendert
(APPEND_ONLY, das Original bleibt immer erhalten).

Ehrliche Grenzen (verbindlich, fail-closed dokumentiert):
- LEDGER != BLOCKCHAIN: lokale Hash-Kette ist manipulationsEVIDENT,
  nicht manipulationssicher; kein Konsens ueber Doerfer, kein Mining.
- VERTRAG != LIEFERUNG: ein Journal-Eintrag ist Absicht, keine physische
  Ware. ERFUELLT_BELEGT heisst 'Beleg erfasst', NICHT 'Ware geprueft'.
- BELEG != WARE: der Beleg-String ist eine Angabe des Aufrufers,
  keine automatisierte Pruefung der Ware (UNKNOWN != PASS).
- KEIN_GELDSYSTEM: das Modul erzeugt KEINE Waehrung, KEIN Token, keine
  Guthaben; 'preis_eur' ist nur eine vereinbarte Zahl, KEIN Zahlungsvorgang.
  Tausch-Vertraege (preis 0) brauchen eine Gegenleistung als Pflichtfeld.
- KEIN_NETZ: kein Transport (LoRa etc.), keine Kommunikation; der
  Journal-Pfad ist lokal. VERBUND-Messaging bleibt andere Module.
- FREIWILLIG: nur Angaben freiwilliger Teilnehmer; das Modul erzwingt
  nichts, schaltet nichts, greift in kein fremdes System ein. Reale
  Eingriffe bleiben allowlist-pflichtig je Aktion.
- SCRIPTED != INSTALLED: Existenz hier ist kein laufender Handel;
  WIRKUNG AUSSEN bleibt NICHT_GEPRUEFT bis echte Vorgaenge gemessen sind.
- LEBENSZYKLUS (Haertung 11.12.2026): Doppel-Anlege derselben
  vertrags_id wird fail-closed verweigert (DOPPELANLEGEN != NEUER_VERTRAG,
  ein abgeschlossener Vertrag bleibt abgeschlossen); Erfuellung/Storno
  NACH der Vertragsanlage chronologisch (ZEITREISE != CHRONOLOGIE);
  now_iso muss ISO-8601 sein (TEXT != ZEIT). ANNAHME: naive Angabe = UTC.
"""

from __future__ import annotations

import argparse
import hashlib
import os
import json
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Optional

try:
    from controller.ledger import HashChainLedger  # REUSE
except ImportError:  # direkter Start aus controller/ (flat-Pfad)
    from ledger import HashChainLedger  # type: ignore

SCHEMA_VERSION = "V91_TAUSCH_VERTRAG.v1"

EREIGNIS_ANGELEGT = "VERTRAG_ANGELEGT"
EREIGNIS_ERFUELLT = "ERFUELLUNG_BELEGT"
EREIGNIS_STORNIERT = "STORNIERT"

STATUS_OFFEN = "OFFEN"
STATUS_ERFUELLT = "ERFUELLT_BELEGT"
STATUS_STORNIERT = "STORNIERT"
STATUS_UNBEKANNT = "UNBEKANNT"

ART_GELD = "GELD"
ART_TAUSCH = "TAUSCH"
ZULAESSIGE_ARTEN = (ART_GELD, ART_TAUSCH)

GRENZEN = (
    "LEDGER != BLOCKCHAIN",
    "VERTRAG != LIEFERUNG",
    "BELEG != WARE",
    "KEIN_GELDSYSTEM",
    "KEIN_NETZ",
    "FREIWILLIG",
    "SCRIPTED != INSTALLED",
    "DOPPELANLEGEN != NEUER_VERTRAG",
    "ZEITREISE != CHRONOLOGIE",
)


class VertragsFehler(ValueError):
    """Fail-closed: Vertragsregeln verletzt -> Ablehnung, kein Raten."""


def _kanon(obj: dict[str, Any]) -> str:
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def angefuegt_wert(ereignis: Optional[dict[str, Any]]) -> Any:
    """Lesender Zugriff auf den ANGELEGT-Zeitstempel (nur fuer Meldungen)."""
    if not isinstance(ereignis, dict):
        return None
    return ereignis.get("zeitstempel")


def _vertrags_id(ereignis: dict[str, Any]) -> str:
    """Deterministische ID aus dem Kanonischem Ereignis-Rumpf (ohne seq)."""
    return hashlib.sha256(_kanon(ereignis).encode("utf-8")).hexdigest()[:16]


def _parse_iso(feld: str, wert: Any) -> datetime:
    """ISO-8601-Pruefung fail-closed (TEXT != ZEIT, KEINE_STUMME_KORREKTUR).

    ANNAHME != MESSUNG: eine Angabe ohne Offset wird als UTC gedeutet,
    damit Vergleichbarkeiten ehrlich bleiben (dokumentiert, nicht gemessen).
    """
    if not isinstance(wert, str) or not wert.strip():
        raise VertragsFehler(f"{feld}: ISO-8601-Zeitstempel noetig (LEER != ZEIT)")
    text = wert.strip()
    norm = text[:-1] + "+00:00" if text.endswith("Z") else text
    try:
        stempel = datetime.fromisoformat(norm)
    except ValueError:
        raise VertragsFehler(
            f"{feld}: ISO-8601 noetig, war {text!r} (TEXT != ZEIT)"
        ) from None
    if stempel.tzinfo is None:
        stempel = stempel.replace(tzinfo=timezone.utc)
    return stempel


def _pruefe_iso(now_iso: str) -> str:
    _parse_iso("now_iso", now_iso)
    return now_iso.strip()


def _pruefe_text(feld: str, wert: str) -> str:
    if not isinstance(wert, str) or not wert.strip():
        raise VertragsFehler(f"{feld}: nicht leer noetig (LEER != ANGABE)")
    return wert.strip()


def _pruefe_zahl(feld: str, wert: Any, minimum: float) -> float:
    if isinstance(wert, bool) or not isinstance(wert, (int, float)):
        raise VertragsFehler(f"{feld}: Zahl noetig (TEXT != ZAHL)")
    wert = float(wert)
    if wert != wert or wert in (float("inf"), float("-inf")):
        raise VertragsFehler(f"{feld}: endliche Zahl noetig (NAN != ZAHL)")
    if wert < minimum:
        raise VertragsFehler(f"{feld}: >= {minimum} noetig, war {wert}")
    return wert


class VertragsJournal:
    """Append-only Vertrags-Journal auf einem HashChainLedger (REUSE).

    Zustand wird JEDES MAL aus der Journal-Datei neu abgespielt
    (REPLAY statt Vertrauen in Speicher; Datei ist Massstab).
    Manipulation am Journal verweigert HashChainLedger bereits beim
    Oeffnen (fail-closed, MANIPULIERT != STARTFAEHIG).
    """

    def __init__(self, pfad: str) -> None:
        self.pfad = str(Path(pfad))
        self._ledger = HashChainLedger(self.pfad)

    # -- interne Hilfen ------------------------------------------------
    def _ereignisse(self) -> list[dict[str, Any]]:
        ereignisse: list[dict[str, Any]] = []
        if not os.path.exists(self.pfad):
            return ereignisse  # LEERES_JOURNAL != FEHLER (KEIN_EINTRAG != MANIPULATION)
        with open(self.pfad, encoding="utf-8") as fh:
            for zeile in fh:
                if not zeile.strip():
                    continue
                satz = json.loads(zeile)
                payload = satz.get("payload", {})
                if payload.get("schema") == SCHEMA_VERSION:
                    ereignisse.append(payload)
        return ereignisse

    def _stand(self, vertrags_id: str) -> tuple[str, Optional[dict[str, Any]]]:
        zuletzt: Optional[dict[str, Any]] = None
        for payload in self._ereignisse():
            if payload.get("vertrags_id") == vertrags_id:
                zuletzt = payload  # letztes Ereignis gewinnt (Replay-Ordnung)
        if zuletzt is None:
            return STATUS_UNBEKANNT, None
        art = zuletzt.get("ereignis")
        if art == EREIGNIS_ERFUELLT:
            return STATUS_ERFUELLT, zuletzt
        if art == EREIGNIS_STORNIERT:
            return STATUS_STORNIERT, zuletzt
        return STATUS_OFFEN, zuletzt

    def _anhaengen(self, payload: dict[str, Any], now_iso: str) -> dict[str, Any]:
        return self._ledger.append(payload, timestamp=now_iso)

    # -- oeffentliche Vertrags-Operationen -----------------------------
    def vertrag_anlegen(
        self,
        verkaeufer: str,
        kaeufer: str,
        ware: str,
        menge: float,
        vertragsart: str,
        preis_eur: float,
        now_iso: str,
        gegenleistung: Optional[str] = None,
    ) -> dict[str, Any]:
        verkaeufer = _pruefe_text("verkaeufer", verkaeufer)
        kaeufer = _pruefe_text("kaeufer", kaeufer)
        ware = _pruefe_text("ware", ware)
        menge = _pruefe_zahl("menge", menge, 0.000001)
        now_iso = _pruefe_iso(now_iso)
        if vertragsart not in ZULAESSIGE_ARTEN:
            raise VertragsFehler(
                f"vertragsart: eine von {ZULAESSIGE_ARTEN} noetig, war {vertragsart!r}"
            )
        if verkaeufer == kaeufer:
            raise VertragsFehler("verkaeufer != kaeufer noetig (SELBSTHANDEL != HANDEL)")
        if vertragsart == ART_GELD:
            preis_eur = _pruefe_zahl("preis_eur", preis_eur, 0.01)
            if gegenleistung is not None:
                raise VertragsFehler(
                    "GELD-Vertrag: gegenleistung unzulaessig (GELD != TAUSCH)"
                )
        else:  # ART_TAUSCH
            gegenleistung = _pruefe_text("gegenleistung", gegenleistung or "")
            preis_eur = _pruefe_zahl("preis_eur", preis_eur, 0.0)
            if preis_eur != 0.0:
                raise VertragsFehler(
                    "TAUSCH-Vertrag: preis_eur muss 0 sein (TAUSCH != GELD)"
                )
        ereignis = {
            "schema": SCHEMA_VERSION,
            "ereignis": EREIGNIS_ANGELEGT,
            "verkaeufer": verkaeufer,
            "kaeufer": kaeufer,
            "ware": ware,
            "menge": menge,
            "vertragsart": vertragsart,
            "preis_eur": preis_eur,
            "gegenleistung": gegenleistung,
            "zeitstempel": now_iso,
        }
        vertrags_id = _vertrags_id(ereignis)
        stand_alt, _ = self._stand(vertrags_id)
        if stand_alt != STATUS_UNBEKANNT:
            raise VertragsFehler(
                f"vertrags_id {vertrags_id} bereits im Journal ({stand_alt}); "
                "DOPPELANLEGEN != NEUER_VERTRAG (APPEND_ONLY schuetzt den "
                "Lebenszyklus; gleicher Inhalt + gleicher Zeitpunkt = gleiche ID)"
            )
        ereignis["vertrags_id"] = vertrags_id
        self._anhaengen(ereignis, now_iso)
        return ereignis

    def vertrag_erfuellen(
        self, vertrags_id: str, beleg: str, now_iso: str
    ) -> dict[str, Any]:
        vertrags_id = _pruefe_text("vertrags_id", vertrags_id)
        beleg = _pruefe_text("beleg", beleg)
        now_iso = _pruefe_iso(now_iso)
        status, angelegt = self._stand(vertrags_id)
        if status == STATUS_UNBEKANNT:
            raise VertragsFehler(f"Vertrag {vertrags_id} nicht im Journal (UNBEKANNT != OFFEN)")
        if status != STATUS_OFFEN:
            raise VertragsFehler(
                f"Vertrag {vertrags_id} ist {status}, Erfuellung unzulaessig "
                "(APPEND_ONLY, KEIN Zustands-Rewrite)"
            )
        angelegt_ts = _parse_iso("zeitstempel (ANGELEGT)", angelegt.get("zeitstempel"))
        jetzt_ts = _parse_iso("now_iso", now_iso)
        if jetzt_ts < angelegt_ts:
            raise VertragsFehler(
                f"Erfuellung vor Vertragsanlage unzulaessig "
                f"({now_iso} < {angefuegt_wert(angelegt)}); ZEITREISE != CHRONOLOGIE"
            )
        ereignis = {
            "schema": SCHEMA_VERSION,
            "ereignis": EREIGNIS_ERFUELLT,
            "vertrags_id": vertrags_id,
            "beleg": beleg,
            "zeitstempel": now_iso,
        }
        self._anhaengen(ereignis, now_iso)
        return ereignis

    def vertrag_stornieren(
        self, vertrags_id: str, grund: str, now_iso: str
    ) -> dict[str, Any]:
        vertrags_id = _pruefe_text("vertrags_id", vertrags_id)
        grund = _pruefe_text("grund", grund)
        now_iso = _pruefe_iso(now_iso)
        status, angelegt = self._stand(vertrags_id)
        if status == STATUS_UNBEKANNT:
            raise VertragsFehler(f"Vertrag {vertrags_id} nicht im Journal (UNBEKANNT != OFFEN)")
        if status != STATUS_OFFEN:
            raise VertragsFehler(
                f"Vertrag {vertrags_id} ist {status}, Storno unzulaessig "
                "(APPEND_ONLY, KEIN Zustands-Rewrite)"
            )
        angelegt_ts = _parse_iso("zeitstempel (ANGELEGT)", angelegt.get("zeitstempel"))
        jetzt_ts = _parse_iso("now_iso", now_iso)
        if jetzt_ts < angelegt_ts:
            raise VertragsFehler(
                f"Storno vor Vertragsanlage unzulaessig "
                f"({now_iso} < {angefuegt_wert(angelegt)}); ZEITREISE != CHRONOLOGIE"
            )
        ereignis = {
            "schema": SCHEMA_VERSION,
            "ereignis": EREIGNIS_STORNIERT,
            "vertrags_id": vertrags_id,
            "grund": grund,
            "zeitstempel": now_iso,
        }
        self._anhaengen(ereignis, now_iso)
        return ereignis

    def vertrags_stand(self, vertrags_id: str) -> dict[str, Any]:
        """Lesender Stand: Status + Ereignis-Historie (APPEND_ONLY sichtbar)."""
        vertrags_id = _pruefe_text("vertrags_id", vertrags_id)
        status, zuletzt = self._stand(vertrags_id)
        historie = [
            p for p in self._ereignisse()
            if p.get("vertrags_id") == vertrags_id
        ]
        return {
            "vertrags_id": vertrags_id,
            "status": status,
            "ereignisse": historie,
            "grenzen": list(GRENZEN),
        }


# -- CLI ---------------------------------------------------------------

def _self_check() -> int:
    """Kleiner Echtlauf im tempfile (KEINE Datenfiktion, NICHT_GEPRUEFT bleibt sichtbar)."""
    import tempfile

    from controller.ledger import verify_chain  # REUSE

    with tempfile.TemporaryDirectory() as tmp:
        pfad = str(Path(tmp) / "vertrag_journal.jsonl")
        journal = VertragsJournal(pfad)
        v = journal.vertrag_anlegen(
            verkaeufer="Dorf_A",
            kaeufer="Dorf_B",
            ware="Saatgut (Dinkel)",
            menge=50.0,
            vertragsart=ART_TAUSCH,
            preis_eur=0.0,
            gegenleistung="50 kg Getreide",
            now_iso="2026-12-10T14:00:00Z",
        )
        journal.vertrag_erfuellen(
            v["vertrags_id"], beleg="Lieferschein-2026-12-10", now_iso="2026-12-10T15:00:00Z"
        )
        stand = journal.vertrags_stand(v["vertrags_id"])
        bericht = verify_chain(pfad)
        ok = (
            stand["status"] == STATUS_ERFUELLT
            and len(stand["ereignisse"]) == 2
            and bericht["chain_valid"]
            and bericht["records_checked"] == 2
        )
        print(
            json.dumps(
                {
                    "self_check": "PASS" if ok else "FAIL",
                    "status": stand["status"],
                    "ereignisse": len(stand["ereignisse"]),
                    "kette": "VALID" if bericht["chain_valid"] else "MANIPULIERT",
                    "reale_lieferung": "NICHT_GEPRUEFT",
                    "wirkung_aussen": "NICHT_GEPRUEFT",
                },
                sort_keys=True,
            )
        )
    return 0 if ok else 1


def main(argv: Optional[list[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="V91 Tausch-Vertrag (append-only Journal)")
    parser.add_argument("--self-check", action="store_true", help="Temp-Journal-Roundtrip pruefen")
    parser.add_argument("--journal", help="Pfad zum Vertrags-Journal (JSONL)")
    parser.add_argument("--stand", help="vertrags_id fuer lesenden Stand")
    args = parser.parse_args(argv)

    if args.self_check:
        return _self_check()
    if args.journal and args.stand:
        journal = VertragsJournal(args.journal)
        print(json.dumps(journal.vertrags_stand(args.stand), sort_keys=True, ensure_ascii=False))
        return 0
    if args.journal or args.stand:
        print("--journal und --stand gehoeren zusammen", file=sys.stderr)
        return 2
    parser.print_help()
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
