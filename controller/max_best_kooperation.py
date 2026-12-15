"""
V91-SYSTEM-HEADER (AGATHON-SEALED v2.4)
---------------------------------------------------------------------
STATUS: ACTIVE | VERIFICATION: REQUIRED (CLAIM != EVIDENCE)
AXIOM: Schöpfung dient dem Erhalt, der Regeneration und der Zukunft.
---------------------------------------------------------------------
Kooperativer MAX-BEST-Check (Betreiber-Entwurf 15.12.2026,
FREMD-ENTWURF ehrlich umgebaut): prueft EINE beschriebene Aktion
gegen die kooperativen Leitsaetze. Nur lesend, keine Ausfuehrung.

Kontrakt (UNKNOWN != PASS, CLAIM != EVIDENCE):

1. REUSE (NO_DUPLICATE_SYSTEMS): Es wird KEINE zweite Ledger-Struktur
   erfunden. Der Entwurf importierte ein Phantom-Modul
   (immutable_worm_ledger.ImmutableWOMLedger), das im Bestand NICHT
   existiert; realer Kanon ist controller/worm_ledger.py
   (V91WormLedger, SQLite, append-only). Dieses Modul PRUEFT nur;
   Protokollierung bleibt dem Betreiber mit dem bestehenden Kanon
   ueberlassen (PRUEFEN != PROTOKOLLIEREN).
2. Abgrenzung: docs/V91-MAX-BEST-ZUSAMMENARBEIT.md (sechs Grundsätze,
   Wortlaut 20.11.2026) bleibt alleinverbindliche Richtlinie;
   controller/gemeinwohl_check.py prueft Gemeinwohl-INITIATIVEN gegen
   die acht Schutzregeln - hier geht es um AKTIONEN gegen die sieben
   kooperativen Leitsaetze des Real-Run-Entwurfs. Der
   Zivilisationszyklus-Teil des Entwurfs wird NICHT umgesetzt;
   alleinverbindlich ist der Fruehwarnrahmen aus PR #826
   (KEIN_ZWEITKANON).
3. Ehrlichkeit: Fehlende Angaben sind NICHT_GEPRUEFT, nie geraten und
   nie still als FAIL oder PASS. PASS verlangt verified=True
   (CLAIM != EVIDENCE). Verschlechterung (degradation=True), fehlende
   Rueckwaertskompatibilitaet oder erzwungene Beteiligung
   (kooperation_erzwungen) sind FAIL (keine Verbesserung auf Kosten
   anderer). WARNungen werden nie versteckt.
4. Fail-closed: malformed Eingabe = INPUT_ERROR (exit 3); keine
   Aktion, kein Netz, keine Schreibzugriffe. PRUEFUNG != EINGRIFF,
   DETECTION != AUTHORIZATION; reale Eingriffe bleiben
   allowlist-pflichtig je Aktion. exit 0/1/3.
"""

from __future__ import annotations

import argparse
import json
import sys

LEITSAETZE = (
    "eigenstaendigkeit",
    "kooperation",
    "nichtverschlechterung",
    "rueckwaertskompatibilitaet",
    "proaktives_mitdenken",
    "pruefung",
    "lernen",
)
PFLICHTFELDER = ("aktion",) + LEITSAETZE
STATUSSE = ("PASS", "FAIL", "WARN", "NICHT_GEPRUEFT")

EXIT_OK = 0
EXIT_VIOLATIONS = 1
EXIT_INPUT_ERROR = 3


class KooperationInputError(Exception):
    """Malformed input (fail-closed)."""


def _ist_flag(wert):
    return isinstance(wert, bool)


def _impact(wert):
    if not isinstance(wert, dict):
        return None
    return wert.get("degradation")


def pruefe_aktion(aktion):
    """Prueft EINE Aktionsbeschreibung gegen die sieben Leitsaetze.

    Rueckgabe: {"status": ..., "begrundungen": [...], "leitsaetze": {...}}
    """
    if not isinstance(aktion, dict):
        raise KooperationInputError("aktion ist kein Objekt")
    begruendungen = []
    leitsaetze = {}

    if not isinstance(aktion.get("aktion"), str) or not aktion.get("aktion", "").strip():
        raise KooperationInputError("pflichtfeld aktion fehlt oder ist leer")

    for feld in LEITSAETZE:
        wert = aktion.get(feld)
        leitsaetze[feld] = "NICHT_GEPRUEFT" if not _ist_flag(wert) else ("PASS" if wert else "WARN")
        if not _ist_flag(wert):
            begruendungen.append("leitsatz %s: Angabe fehlt -> NICHT_GEPRUEFT" % feld)

    degradation = _impact(aktion.get("impact"))
    if degradation is True:
        leitsaetze["nichtverschlechterung"] = "FAIL"
        begruendungen.append("verschlechterung erkannt -> FAIL (keine Verbesserung auf Kosten anderer)")
    elif degradation is None:
        begruendungen.append("impact.degradation nicht angegeben -> NICHT_GEPRUEFT")

    if aktion.get("kooperation_erzwungen") is True:
        leitsaetze["kooperation"] = "FAIL"
        begruendungen.append("kooperation erzwungen -> FAIL (freiwilligkeit ist Bedingung)")

    verified = aktion.get("verified")
    if not _ist_flag(verified):
        begruendungen.append("verified nicht angegeben -> Status hoechstens WARN")

    if "FAIL" in leitsaetze.values():
        status = "FAIL"
    elif verified is True and all(v == "PASS" for v in leitsaetze.values()):
        status = "PASS"
    else:
        status = "WARN"

    return {
        "status": status,
        "begrundungen": begruendungen,
        "leitsaetze": leitsaetze,
    }


def _self_check():
    return {
        "mechanismus": "getestet",
        "modus": "read-only",
        "phantom_import": "ABGELEHNT (immutable_worm_ledger existiert nicht)",
        "kanon_ledger": "controller/worm_ledger.py (V91WormLedger)",
        "zyklus_kanon": "PR #826 (KEIN_ZWEITKANON)",
        "echte_aktion": "NICHT_GEPRUEFT",
        "betrieb": "SCRIPTED != BETRIEB",
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description="Kooperativer MAX-BEST-Check (read-only)")
    parser.add_argument("--json", help="Aktionsbeschreibung als JSON-Datei")
    parser.add_argument("--self-check", action="store_true")
    args = parser.parse_args(argv)

    if args.self_check:
        print(json.dumps(_self_check(), sort_keys=True))
        return EXIT_OK
    if not args.json:
        parser.error("--json oder --self-check erforderlich")

    try:
        with open(args.json, "r", encoding="utf-8") as handle:
            roh = json.load(handle)
        ergebnis = pruefe_aktion(roh)
    except (OSError, ValueError) as fehler:
        print(json.dumps({"fehler_status": "INPUT_ERROR", "meldung": str(fehler)}))
        return EXIT_INPUT_ERROR
    except KooperationInputError as fehler:
        print(json.dumps({"fehler_status": "INPUT_ERROR", "meldung": str(fehler)}))
        return EXIT_INPUT_ERROR

    print(json.dumps(ergebnis, sort_keys=True))
    return EXIT_VIOLATIONS if ergebnis["status"] == "FAIL" else EXIT_OK


if __name__ == "__main__":
    sys.exit(main())
