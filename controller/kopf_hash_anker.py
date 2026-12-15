#!/usr/bin/env python3
"""
V91-SYSTEM-HEADER (AGATHON-SEALED v2.4)
---------------------------------------------------------------------
STATUS: ACTIVE | VERIFICATION: REQUIRED (CLAIM != EVIDENCE)
AXIOM: Schöpfung dient dem Erhalt, der Regeneration und der Zukunft.
---------------------------------------------------------------------
Kopf-Hash-Anker fuer das oeffentliche Vermerk-Register (Issue #815,
Mitwirk-Punkt "Externer Anker fuer das Register").

Zweck: Dritte sollen die Hash-Kette des oeffentlichen Registers
(controller/oeffentliche_vermerke.py) UNABHAENGIG beobachten koennen.
Dieses Modul erstellt einen veroeffentlichbaren Anker (Kopf-Hash je
Register-Version) und prueft einen Anker gegen ein Register. Es ist
bewusst schluessellos: KEINE Signatur, KEIN Secret-Store, KEIN Netz.

Design (REUSE, NO_DUPLICATE_SYSTEMS):
- Kette und Register bleiben in controller/ledger.py +
  controller/oeffentliche_vermerke.py; hier wird NUR gelesen und
  geprueft (verify_chain / OeffentlicheVermerke.pruefen, REUSE).
- Der Anker ist ein kleines JSON-Objekt (schema v91.kopf_hash_anker.v1):
  register_id, seq, kopf_hash, anker_datum, optional extern_ref (wo der
  Anker veroeffentlicht wurde - ein CLAIM, bis von Dritten geprueft).
- Fail-closed: ungueltige Register-Kette, unbekannte Felder, naive
  Zeitstempel, schluesselartige Werte (REUSE secret_scan
  HIGH_SIGNAL_PATTERNS) und falsche Hash-/Seq-Werte werden verweigert
  bzw. als NICHT_BESTAETIGT gemeldet. UNKNOWN != PASS.

Ehrliche Grenzen:
- ANKER != BEWEIS: ein Anker dokumentiert, dass dieser Kopf-Hash zur
  anker_datum-Zeit existierte. Er beweist NICHT, wer ihn geschrieben hat
  (TAMPER-EVIDENT != AUTHENTISCH bleibt bestehen).
- ANKER_PRUEFUNG != WIRKUNG: WIRKUNG AUSSEN bleibt UNKNOWN.
- extern_ref ist eine Angabe des Anker-Erstellers (CLAIM), keine
  Verifikation der Veroeffentlichung.
- Kein Daemon, kein Netzwerk, keine Schluessel. SCRIPTED != RUNNING.
"""
from __future__ import annotations

import argparse
import datetime
import json
import pathlib
import re
import sys
from typing import Any, Dict, List, Mapping, Optional

# Skript-Modus: controller/-Ordner aus sys.path nehmen, damit das
# Namespace-Paket 'controller' nicht von controller.py schattiert wird
# (#460-Schatten, Reparatur nach workload_norm.py-Muster), dann ROOT.
_HERE = pathlib.Path(__file__).resolve().parent
_ROOT = str(_HERE.parent)
if sys.path and pathlib.Path(sys.path[0]).resolve() == _HERE:
    sys.path.pop(0)
if _ROOT not in sys.path:
    sys.path.insert(0, _ROOT)

from controller.ledger import GENESIS, verify_chain  # noqa: E402
from controller.oeffentliche_vermerke import (  # noqa: E402
    NICHT_GEPRUEFT,
    OeffentlicheVermerke,
    VermerkFehler,
)
from controller.secret_scan import HIGH_SIGNAL_PATTERNS  # noqa: E402

SCHEMA = "v91.kopf_hash_anker.v1"
ANKER_PFLICHT = ("schema", "register_id", "seq", "kopf_hash", "anker_datum")
ANKER_OPTIONAL = ("extern_ref",)
ANKER_FELDER = frozenset(ANKER_PFLICHT + ANKER_OPTIONAL)

REGISTER_ID_MUSTER = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{2,63}$")
HASH_MUSTER = re.compile(r"^[0-9a-f]{64}$")
MAX_TEXT = 500

BESTAETIGT = "ANKER_BESTAETIGT"
NICHT_BESTAETIGT = "NICHT_BESTAETIGT"


class AnkerFehler(ValueError):
    """Ein Anker ist nicht erstellbar/pruefbar (fail-closed, nie halb)."""


def _datum(wert: Any) -> str:
    if not isinstance(wert, str):
        raise AnkerFehler("anker_datum muss ein ISO-8601-Text sein")
    try:
        geparst = datetime.datetime.fromisoformat(wert.strip())
    except ValueError as exc:
        raise AnkerFehler(f"anker_datum ist kein ISO-8601: {wert}") from exc
    if geparst.tzinfo is None or geparst.tzinfo.utcoffset(geparst) is None:
        raise AnkerFehler("anker_datum muss zeitzonenbewusst sein (naive Zeitstempel sind verweigert)")
    return geparst.isoformat()


def _text(wert: Any, feld: str, max_len: int = MAX_TEXT) -> str:
    if not isinstance(wert, str):
        raise AnkerFehler(f"{feld} muss Text sein")
    text = wert.strip()
    if not text:
        raise AnkerFehler(f"{feld} darf nicht leer sein")
    if len(text) > max_len:
        raise AnkerFehler(f"{feld} ist laenger als {max_len} Zeichen")
    return text


def _kein_schluessel(werte: List[str]) -> None:
    for wert in werte:
        for name, muster in HIGH_SIGNAL_PATTERNS:
            if muster.search(wert):
                raise AnkerFehler(
                    f"SECRET_IM_ANKER ({name}): Geheimnisse gehoeren nicht in den Anker"
                )


def _register_gueltig(register_pfad: str) -> Dict[str, Any]:
    """Register nur aus gueltiger Kette + gueltigen Vermerken anchoren.

    Liefert den Pruefbericht; bei gebrochener Kette oder semantisch
    ungueltigem Register wird AnkerFehler geworfen (fail-closed).
    """
    try:
        bericht = OeffentlicheVermerke(register_pfad).pruefen()
    except (VermerkFehler, ValueError) as exc:
        raise AnkerFehler(f"REGISTER_NICHT_VERIFIZIERBAR: {exc}") from exc
    if not bericht["gueltig"] or not bericht["kette_gueltig"]:
        raise AnkerFehler(
            "REGISTER_NICHT_GUELTIG: Anker nur auf gueltiger Kette und "
            "gueltigen Vermerken (UNKNOWN != PASS)"
        )
    return bericht


def anker_erstellen(
    register_pfad: str,
    register_id: str,
    anker_datum: str,
    extern_ref: Optional[str] = None,
) -> Dict[str, Any]:
    """EINEN Anker fuer die aktuelle Kopf-Version des Registers erstellen."""
    if not isinstance(register_pfad, str) or not register_pfad.strip():
        raise AnkerFehler("register_pfad muss ein Dateipfad sein")
    register_id = _text(register_id, "register_id", 64)
    if not REGISTER_ID_MUSTER.match(register_id):
        raise AnkerFehler("register_id erlaubt nur A-Z a-z 0-9 . _ - (3 bis 64 Zeichen)")
    anker_datum = _datum(anker_datum)
    if extern_ref is not None:
        extern_ref = _text(extern_ref, "extern_ref")

    bericht = _register_gueltig(register_pfad)
    anker: Dict[str, Any] = {
        "schema": SCHEMA,
        "register_id": register_id,
        "seq": int(bericht["vermerke"]),
        "kopf_hash": bericht["kopf"],
        "anker_datum": anker_datum,
    }
    if extern_ref is not None:
        anker["extern_ref"] = extern_ref
    _kein_schluessel([str(wert) for wert in anker.values()])
    return anker


def normalisiere_anker(anker: Mapping[str, Any]) -> Dict[str, Any]:
    """EIN Anker in kanonischer Form - oder AnkerFehler, nie halb."""
    if not isinstance(anker, Mapping):
        raise AnkerFehler("anker muss ein Mapping sein")
    unbekannt = sorted(set(anker) - ANKER_FELDER)
    if unbekannt:
        raise AnkerFehler(f"unbekannte Felder: {', '.join(unbekannt)}")
    fehlend = [feld for feld in ANKER_PFLICHT if feld not in anker]
    if fehlend:
        raise AnkerFehler(f"Pflichtfelder fehlen: {', '.join(fehlend)}")

    schema = anker["schema"]
    if schema != SCHEMA:
        raise AnkerFehler(f"schema muss {SCHEMA} sein")

    register_id = _text(anker["register_id"], "register_id", 64)
    if not REGISTER_ID_MUSTER.match(register_id):
        raise AnkerFehler("register_id ungueltig")

    seq = anker["seq"]
    if isinstance(seq, bool) or not isinstance(seq, int) or seq < 0:
        raise AnkerFehler("seq muss eine ganze Zahl >= 0 sein")

    kopf_hash = anker["kopf_hash"]
    if not isinstance(kopf_hash, str) or not HASH_MUSTER.match(kopf_hash):
        raise AnkerFehler("kopf_hash muss ein SHA-256-Hextext (64 Zeichen) sein")

    kanonisch: Dict[str, Any] = {
        "schema": schema,
        "register_id": register_id,
        "seq": seq,
        "kopf_hash": kopf_hash,
        "anker_datum": _datum(anker["anker_datum"]),
    }
    if "extern_ref" in anker:
        kanonisch["extern_ref"] = _text(anker["extern_ref"], "extern_ref")
    _kein_schluessel([str(wert) for wert in kanonisch.values()])
    return kanonisch


def anker_pruefen(anker: Mapping[str, Any], register_pfad: str) -> Dict[str, Any]:
    """Anker gegen das Register pruefen - Bericht, kein Urteil ueber Wahrheit."""
    kanonisch = normalisiere_anker(anker)
    try:
        bericht = OeffentlicheVermerke(register_pfad).pruefen()
    except (VermerkFehler, ValueError) as exc:
        return {
            "anker": kanonisch,
            "register": register_pfad,
            "status": NICHT_BESTAETIGT,
            "grund": f"REGISTER_NICHT_VERIFIZIERBAR ({exc})",
            "kopf_jetzt": None,
            "seq_jetzt": None,
        }
    kopf_jetzt = bericht["kopf"]
    seq_jetzt = int(bericht["vermerke"])
    gruende: List[str] = []
    if not bericht["gueltig"] or not bericht["kette_gueltig"]:
        gruende.append("REGISTER_NICHT_GUELTIG")
    if kopf_jetzt != kanonisch["kopf_hash"]:
        gruende.append("KOPF_HASH_ABWEICHEND")
    if seq_jetzt != kanonisch["seq"]:
        gruende.append("SEQ_ABWEICHEND")
    return {
        "anker": kanonisch,
        "register": register_pfad,
        "status": BESTAETIGT if not gruende else NICHT_BESTAETIGT,
        "grund": "; ".join(gruende) if gruende else "kopf_hash und seq stimmen mit gueltiger Kette ueberein",
        "kopf_jetzt": kopf_jetzt,
        "seq_jetzt": seq_jetzt,
        "hinweis": "ANKER != BEWEIS: bestaetigt nur Kopf-Hash + seq zum Pruefzeitpunkt; "
        "TAMPER-EVIDENT != AUTHENTISCH, WIRKUNG AUSSEN bleibt UNKNOWN",
    }


def _self_check() -> int:
    import tempfile

    with tempfile.TemporaryDirectory() as tmp:
        pfad = str(pathlib.Path(tmp) / "vermerke.jsonl")
        register = OeffentlicheVermerke(pfad)
        register.anlegen(
            {
                "kennung": "self-check-belegt",
                "datum": "2026-12-15T12:00:00+00:00",
                "behauptung": "Selbsttest: BELEGT braucht Quelle und Pruefung",
                "status": "BELEGT",
                "quelle": "fixture://self-check",
                "pruefung": "fixture-Pruefung, KEINE reale Messung",
            }
        )
        anker = anker_erstellen(pfad, "register-self-check", "2026-12-15T18:00:00+00:00")
        bericht = anker_pruefen(anker, pfad)
        # nachtraeglicher Eintrag darf den alten Anker NICHT mehr decken
        register.anlegen(
            {
                "kennung": "self-check-offen",
                "datum": "2026-12-15T12:01:00+00:00",
                "behauptung": "Selbsttest: offener Punkt bleibt NICHT_GEPRUEFT",
                "status": NICHT_GEPRUEFT,
            }
        )
        bericht_alt = anker_pruefen(anker, pfad)
        verweigert = False
        try:
            anker_erstellen(pfad, "register-self-check", "2026-12-15T18:00:00")
        except AnkerFehler:
            verweigert = True
        ok = (
            bericht["status"] == BESTAETIGT
            and bericht_alt["status"] == NICHT_BESTAETIGT
            and bericht_alt["grund"].startswith("KOPF_HASH_ABWEICHEND")
            and verweigert
        )
        print(
            json.dumps(
                {
                    "self_check": "PASS" if ok else "FAIL",
                    "mechanismus": "Anker erstellen/pruefen auf bestehender Hash-Kette, fail-closed",
                    "reale_messreihe": NICHT_GEPRUEFT,
                    "bericht": bericht,
                    "bericht_nach_append": bericht_alt,
                },
                ensure_ascii=True,
            )
        )
        return 0 if ok else 1


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(
        description="Kopf-Hash-Anker: veroeffentlichbarer Kopf-Hash des oeffentlichen Registers"
    )
    parser.add_argument("--self-check", action="store_true", help="Fixture im Tempdir, keine realen Daten")
    unter = parser.add_subparsers(dest="befehl")

    p_anker = unter.add_parser("anker", help="Anker fuer ein Register erstellen")
    p_anker.add_argument("pfad")
    p_anker.add_argument("--register-id", required=True)
    p_anker.add_argument("--datum", required=True, help="ISO-8601, zeitzonenbewusst")
    p_anker.add_argument("--extern-ref", help="wo der Anker veroeffentlicht wird (CLAIM, keine Pruefung)")

    p_pruefen = unter.add_parser("pruefen", help="Anker gegen ein Register pruefen")
    p_pruefen.add_argument("pfad")
    p_pruefen.add_argument("--anker-json", help="Anker als JSON-Text")
    p_pruefen.add_argument("--anker-datei", help="Pfad zu einer JSON-Datei mit dem Anker")

    args = parser.parse_args(argv)
    if args.self_check:
        return _self_check()
    if not args.befehl:
        parser.error("Befehl fehlt (anker|pruefen) oder --self-check")
    try:
        if args.befehl == "anker":
            anker = anker_erstellen(args.pfad, args.register_id, args.datum, args.extern_ref)
            print(json.dumps(anker, ensure_ascii=True, sort_keys=True))
            return 0
        if args.befehl == "pruefen":
            if bool(args.anker_json) == bool(args.anker_datei):
                parser.error("genau eine Quelle: --anker-json ODER --anker-datei")
            roh = args.anker_json
            if args.anker_datei:
                roh = pathlib.Path(args.anker_datei).read_text(encoding="utf-8")
            anker = json.loads(roh)
            bericht = anker_pruefen(anker, args.pfad)
            print(json.dumps(bericht, ensure_ascii=True, indent=2, sort_keys=True))
            return 0 if bericht["status"] == BESTAETIGT else 1
    except (AnkerFehler, VermerkFehler, ValueError, OSError) as exc:
        print(json.dumps({"error": str(exc)}, ensure_ascii=True))
        return 2
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
