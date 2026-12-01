#!/usr/bin/env python3
"""
V91-SYSTEM-HEADER (AGATHON-SEALED v2.4)
---------------------------------------------------------------------
STATUS: ACTIVE | VERIFICATION: REQUIRED (CLAIM != EVIDENCE)
AXIOM: Schöpfung dient dem Erhalt, der Regeneration und der Zukunft.
---------------------------------------------------------------------
Begrenzte Wiederholung / Bounded-Retry (Issue #8-Rest: Bounded-Retry,
Ressourcen-Limits): EINE geteilte, stdlib-only Retry-Politik mit
harten Grenzen. Kein Netz, kein Subprocess, kein echtes Schlafen im
Test (die Schlafe-Funktion wird injiziert). Deterministisch ohne
Jitter (REPRODUZIERBARKEIT > SCHNELLIGKEIT, konsistent zu PR #537).

Vertrag (fail-closed):
- versuche >= 1 Pflicht; 0, negativ oder nicht-int ist ein FEHLER,
  kein endloses Warten (KEIN_ENDELOS).
- Backoff deterministisch: min(grundverzoegerung_s * 2**(n-1),
  maximalverzoegerung_s), n = Nummer des Fehlversuchs (1-basiert).
- grundverzoegerung_s > 0 und endlich; maximalverzoegerung_s >=
  grundverzoegerung_s sonst UNGUELTIGE_GRENZEN.
- Ergebnis ist IMMER explizit: status ERFOLG (mit wert) oder
  AUFGEGEBEN (mit letzter_fehler). AUFGEGEBEN ist keine
  Erfolgsmeldung und wird nie als 0-Ersatz interpretiert
  (UNKNOWN != PASS, CLAIM != EVIDENCE).
- Hoechstens (versuche - 1) Schlafzyklen: nach dem LETZTEN Versuch
  wird NICHT mehr geschlafen (KEIN_TOTES_WARTEN).
- Optionales Gesamtbudget gesamtverzoegerung_s (> 0): eine geplante
  naechste Verzoegerung, die das Budget sprengt, beendet die
  Wiederholung VOR dem naechsten Versuch (BUDGET_ERSCHOEPFT im
  Verlauf). Das Budget begrenzt nur Wartezeit, nicht Versuche.

REUSE statt Neubau (NO_DUPLICATE_SYSTEMS): alarm_outbox.py behaelt
seine Domain-Backoff-Logik unangetastet; dieser Baustein ist die
geteilte Politik fuer neue Adapter (IEA/FAO/WHO/Energy-Charts) und
den #8-Rest. KEINE Aenderung laufender Module in diesem PR
(never touch a running system).

Ehrliche Grenzen (bewusst, keine Luecken):
- Das Modul wiederholt nur, was der Aufrufer uebergibt
  (WERKZEUG != VOLLZUG); es oeffnet keine Verbindungen.
- Der Selbstcheck nutzt einen Zaehler-Stub statt echtem Schlafen und
  beweist NUR die Politik, keine Verfuegbarkeit irgendeines Dienstes
  (POLITIK != ERREICHBARKEIT, SCRIPTED != INSTALLED).
"""
from __future__ import annotations

import argparse
import sys
from typing import Any, Callable, Dict, List, Optional, Sequence

SCHEMA = "v91.bounded_retry.v1"


class BoundedRetryError(Exception):
    """Ungueltige Retry-Konfiguration (fail-closed)."""


def _endlich_positiv(wert: Any) -> bool:
    if isinstance(wert, bool) or not isinstance(wert, (int, float)):
        return False
    try:
        ok = wert > 0 and wert != float("inf") and wert == wert
    except (TypeError, ValueError):
        return False
    return ok


def _pruefe_grenzen(
    versuche: Any,
    grundverzoegerung_s: Any,
    maximalverzoegerung_s: Any,
    gesamtverzoegerung_s: Any,
) -> None:
    if isinstance(versuche, bool) or not isinstance(versuche, int) or versuche < 1:
        raise BoundedRetryError(
            "KEIN_ENDELOS: versuche muss int >= 1 sein (fail-closed)"
        )
    if not _endlich_positiv(grundverzoegerung_s):
        raise BoundedRetryError(
            "UNGUELTIGE_GRENZEN: grundverzoegerung_s muss endlich und > 0 sein"
        )
    if not _endlich_positiv(maximalverzoegerung_s):
        raise BoundedRetryError(
            "UNGUELTIGE_GRENZEN: maximalverzoegerung_s muss endlich und > 0 sein"
        )
    if maximalverzoegerung_s < grundverzoegerung_s:
        raise BoundedRetryError(
            "UNGUELTIGE_GRENZEN: maximalverzoegerung_s < grundverzoegerung_s"
        )
    if gesamtverzoegerung_s is not None and not _endlich_positiv(
        gesamtverzoegerung_s
    ):
        raise BoundedRetryError(
            "UNGUELTIGE_GRENZEN: gesamtverzoegerung_s muss endlich und > 0 sein"
        )


def naechste_verzoegerung_s(
    grundverzoegerung_s: float,
    maximalverzoegerung_s: float,
    fehler_nr: int,
) -> float:
    """Deterministische Backoff-Formel (kein Jitter, PR #537-Prinzip)."""
    if isinstance(fehler_nr, bool) or not isinstance(fehler_nr, int) or fehler_nr < 1:
        raise BoundedRetryError("UNGUELTIGE_FEHLERNUMMER: muss int >= 1 sein")
    return min(
        float(grundverzoegerung_s) * (2 ** (fehler_nr - 1)),
        float(maximalverzoegerung_s),
    )


def begrenzte_wiederholung(
    fn: Callable[[], Any],
    versuche: int = 3,
    grundverzoegerung_s: float = 1.0,
    maximalverzoegerung_s: float = 30.0,
    gesamtverzoegerung_s: Optional[float] = None,
    schlafe: Optional[Callable[[float], None]] = None,
) -> Dict[str, Any]:
    """Fuehrt fn bis zu `versuche`-mal deterministisch begrenzt aus.

    Liefert IMMER ein explizites Ergebnis-Dict (KEIN stiller
    Fehlerschluck, KEINE Exception-Maskierung ueber mehrere Versuche):
    ERFOLG mit wert, oder AUFGEGEBEN mit letzter_fehler.
    """
    _pruefe_grenzen(versuche, grundverzoegerung_s, maximalverzoegerung_s, gesamtverzoegerung_s)
    wartend = schlafe if schlafe is not None else _echtes_schlafen

    verzoegerungen_s: List[float] = []
    verlauf: List[str] = []
    gewartet_s = 0.0
    letzter_fehler = ""

    for versuch in range(1, versuche + 1):
        verlauf.append("VERSUCH_%d" % versuch)
        try:
            wert = fn()
        except KeyboardInterrupt:
            raise
        except Exception as fehler:  # bewusst: Nur der letzte bleibt sichtbar
            letzter_fehler = "%s: %s" % (type(fehler).__name__, fehler)
            if versuch == versuche:
                verlauf.append("AUFGEGEBEN")
                break
            verzoegerung = naechste_verzoegerung_s(
                grundverzoegerung_s, maximalverzoegerung_s, versuch
            )
            if (
                gesamtverzoegerung_s is not None
                and gewartet_s + verzoegerung > gesamtverzoegerung_s
            ):
                verlauf.append("BUDGET_ERSCHOEPFT")
                verlauf.append("AUFGEGEBEN")
                break
            wartend(verzoegerung)
            verzoegerungen_s.append(verzoegerung)
            gewartet_s += verzoegerung
            continue
        return {
            "schema": SCHEMA,
            "status": "ERFOLG",
            "wert": wert,
            "letzter_fehler": None,
            "versuche_ausgefuehrt": versuch,
            "fehlversuche": versuch - 1,
            "verzoegerungen_s": verzoegerungen_s,
            "verlauf": verlauf,
            "grenzen": {
                "versuche": versuche,
                "grundverzoegerung_s": grundverzoegerung_s,
                "maximalverzoegerung_s": maximalverzoegerung_s,
                "gesamtverzoegerung_s": gesamtverzoegerung_s,
            },
        }
    return {
        "schema": SCHEMA,
        "status": "AUFGEGEBEN",
        "wert": None,
        "letzter_fehler": letzter_fehler,
        "versuche_ausgefuehrt": len([e for e in verlauf if e.startswith("VERSUCH_")]),
        "fehlversuche": len([e for e in verlauf if e.startswith("VERSUCH_")]),
        "verzoegerungen_s": verzoegerungen_s,
        "verlauf": verlauf,
        "grenzen": {
            "versuche": versuche,
            "grundverzoegerung_s": grundverzoegerung_s,
            "maximalverzoegerung_s": maximalverzoegerung_s,
            "gesamtverzoegerung_s": gesamtverzoegerung_s,
        },
    }


def _echtes_schlafen(sekunden: float) -> None:
    import time

    time.sleep(sekunden)


def _selbstcheck() -> int:
    """CLI-Selbstcheck: beweist die POLITIK mit Stub, ohne echtes Schlafen."""
    grund, maximum = 1.0, 4.0
    geplant = [
        naechste_verzoegerung_s(grund, maximum, n) for n in (1, 2, 3, 4, 5)
    ]
    if geplant != [1.0, 2.0, 4.0, 4.0, 4.0]:
        return 1

    aufrufe: List[float] = []
    ergebnis = begrenzte_wiederholung(
        fn=_FailTwiceThenValue(7),
        versuche=3,
        grundverzoegerung_s=grund,
        maximalverzoegerung_s=maximum,
        schlafe=aufrufe.append,
    )
    if (
        ergebnis["status"] != "ERFOLG"
        or ergebnis["wert"] != 7
        or aufrufe != [1.0, 2.0]
        or ergebnis["fehlversuche"] != 2
    ):
        return 1

    immer_fehler = begrenzte_wiederholung(
        fn=_ImmerFehler(),
        versuche=3,
        grundverzoegerung_s=grund,
        maximalverzoegerung_s=maximum,
        schlafe=aufrufe.append,
    )
    if (
        immer_fehler["status"] != "AUFGEGEBEN"
        or len(immer_fehler["verzoegerungen_s"]) != 2
        or immer_fehler["verlauf"][-1] != "AUFGEGEBEN"
    ):
        return 1
    return 0


class _FailTwiceThenValue:
    def __init__(self, wert: Any) -> None:
        self.wert = wert
        self.zaehler = 0

    def __call__(self) -> Any:
        self.zaehler += 1
        if self.zaehler <= 2:
            raise RuntimeError("TransientError-%d" % self.zaehler)
        return self.wert


class _ImmerFehler:
    def __call__(self) -> Any:
        raise RuntimeError("Dauerfehler")


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = argparse.ArgumentParser(
        description="Bounded-Retry-Politik (Issue #8-Rest); kein Daemon, kein Netz."
    )
    parser.add_argument(
        "--self-check",
        action="store_true",
        help="Selbstcheck der Politik mit Stub (kein echtes Schlafen, kein Netz).",
    )
    args = parser.parse_args(argv)
    if args.self_check:
        return _selbstcheck()
    parser.print_help()
    return 2


if __name__ == "__main__":
    sys.exit(main())
