#!/usr/bin/env python3
"""
V91-SYSTEM-HEADER (AGATHON-SEALED v2.4)
---------------------------------------------------------------------
STATUS: ACTIVE | VERIFICATION: REQUIRED (CLAIM != EVIDENCE)
AXIOM: Schöpfung dient dem Erhalt, der Regeneration und der Zukunft.
---------------------------------------------------------------------
Alsfeld-Health-Export fuer das Aktivierungsgate (Issue #101,
Korrektur 5: ein Health-Exporter, der nur JSONL-Zeilen zaehlt und
den letzten entry_hash abschreibt, ist KEIN Integritaetspruefer).
Dieser Baustein verifiziert die GESAMTE Kette und meldet fail-closed.

REUSE, keine zweite Wahrheit: Die Verifikation liegt ALLEIN bei
controller.ledger.verify_chain (KANON); dieses Modul ist nur
Vokabular + CLI-Verkabelung dafuer (ABLEITUNG != ZWEITE_WAHRHEIT,
NO_DUPLICATE_SYSTEMS).

Verdict-Vokabular (ehrlich, UNKNOWN != PASS):
- VERIFIED  : Kette vollstaendig geprueft, 0 Fehler, > 0 Eintraege
- EMPTY     : Datei existiert, Kette formal gueltig, aber 0 Eintraege
              (LEER != GESUND: ohne Daten ist nichts belegt)
- CORRUPT   : verify_chain meldet Fehler (SEQ/CHAIN/HASH/MALFORMED)
- UNKNOWN   : Datei fehlt oder unlesbar; KEIN Rueckfall auf 'gueltig'

Exit-Codes (deterministisch):
- 0 VERIFIED oder EMPTY (Kette nicht korrupt)
- 1 Nutzungs-/Eingabefehler (Pfad fehlt, ungueltig)
- 3 CORRUPT (Integritaetsfehler, fail-closed)
- 4 UNKNOWN (Datei fehlt/unlesbar)

Ehrliche Grenzen (bewusst, keine Luecken):
- HEALTH != BETRIEB: Ein verifizierter Ledger belegt Kette und
  Dauerhaftigkeit der Datei, NICHT dass Sensoren liefern oder ein
  Dienst laeuft (SCRIPTED != INSTALLED, PROBE != BETRIEB).
- READ-ONLY: dieses Modul schreibt NIEMALS in ein Ledger.
- Tamper-EVIDENT, nicht tamper-proof (siehe controller/ledger.py).
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from typing import Any

try:
    from controller import ledger
except ImportError:  # direkter Start aus controller/ (flat-Pfad)
    import ledger  # type: ignore

SCHEMA = "v91.alsfeld_health.v1"

VERDICT_VERIFIED = "VERIFIED"
VERDICT_EMPTY = "EMPTY"
VERDICT_CORRUPT = "CORRUPT"
VERDICT_UNKNOWN = "UNKNOWN"

EXIT_OK = 0
EXIT_USAGE = 1
EXIT_CORRUPT = 3
EXIT_UNKNOWN = 4

EXIT_BY_VERDICT = {
    VERDICT_VERIFIED: EXIT_OK,
    VERDICT_EMPTY: EXIT_OK,
    VERDICT_CORRUPT: EXIT_CORRUPT,
    VERDICT_UNKNOWN: EXIT_UNKNOWN,
}


def export(path: str, now: str) -> dict[str, Any]:
    """Vollstaendige Kettenpruefung als ehrlicher Health-Report.

    'now' (ISO-8601) wird vom Aufrufer injiziert (deterministische
    Tests, kein versteckter Zeitbezug im Modulkern).
    """
    if not path:
        raise ValueError("ledger-pfad fehlt (fail-closed)")
    if not os.path.exists(path):
        return {
            "schema": SCHEMA,
            "ledger": path,
            "records_checked": 0,
            "chain_valid": None,
            "verdict": VERDICT_UNKNOWN,
            "errors": ["LEDGER_FILE_MISSING"],
            "checked_at": now,
        }
    try:
        report = ledger.verify_chain(path)
    except OSError as exc:
        return {
            "schema": SCHEMA,
            "ledger": path,
            "records_checked": 0,
            "chain_valid": None,
            "verdict": VERDICT_UNKNOWN,
            "errors": ["LEDGER_UNREADABLE: %s" % exc],
            "checked_at": now,
        }
    if report["errors"]:
        verdict = VERDICT_CORRUPT
    elif report["records_checked"] == 0:
        verdict = VERDICT_EMPTY
    else:
        verdict = VERDICT_VERIFIED
    return {
        "schema": SCHEMA,
        "ledger": path,
        "records_checked": report["records_checked"],
        "chain_valid": bool(report["chain_valid"]) if not report["errors"] else False,
        "verdict": verdict,
        "errors": list(report["errors"]),
        "checked_at": now,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="alsfeld_health_export",
        description="Fail-closed Ketten-Health fuer Alsfeld (Issue #101, Korrektur 5)",
    )
    parser.add_argument("--ledger", required=True, help="Pfad zur JSONL-Ledger-Datei (read-only)")
    args = parser.parse_args(argv)
    try:
        report = export(args.ledger, now=__now_iso())
    except ValueError as exc:
        print("Eingabefehler: %s" % exc, file=sys.stderr)
        return EXIT_USAGE
    print(json.dumps(report, sort_keys=True))
    return EXIT_BY_VERDICT[report["verdict"]]


def __now_iso() -> str:  # pragma: no cover - Zeitbezug nur im CLI-Rand
    import datetime as _dt

    return _dt.datetime.now(_dt.timezone.utc).isoformat(timespec="seconds")


if __name__ == "__main__":  # pragma: no cover
    sys.exit(main())
