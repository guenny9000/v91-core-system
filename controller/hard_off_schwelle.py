#!/usr/bin/env python3
"""
V91-SYSTEM-HEADER (AGATHON-SEALED v2.4)
---------------------------------------------------------------------
STATUS: ACTIVE | VERIFICATION: REQUIRED (CLAIM != EVIDENCE)
AXIOM: Schöpfung dient dem Erhalt, der Regeneration und der Zukunft.
---------------------------------------------------------------------
HARD_OFF-Dynamische Schwelle: autonome Schwellen-Festlegung INNER-
HALB fester Betreiber-Grenzen (Betreiber-Direktive 01.12.2026:
Schwellen sitzen im System, Autonomie, das System legt sie selbst
fest, so gut es arbeiten kann und will).

Vertrag (AUTONOMIE != UNBEGRENZTE BEFUGNIS, fail-closed):

1. FESTE GRENZEN AUSSEN, AUTONOMIE INNEN: Die Betreiber-Regeln vom
   29.11.2026 (AN 500 W, AUS 200 W, 300 W Totband, Min-ON 15 Min,
   Min-OFF 30 Min) bleiben die Ruheposition. Dieses Modul waehlt
   die Schwellen-Mitte je Messreihe SELBST - aber NUR innerhalb
   explizit gelieferter fester Grenzen (SchwellenGrenzen). Ohne
   Grenzen: NICHT_GEPRUEFT, keine Bewegung, KEIN Raten von Grenzen.
2. NUR GEMESSENES BEWEGT: Anpassung NUR aus einer echten Ueber-
   schuss-Messreihe (watt >= 0, endlich, echte Zahlen, keine
   bools). Zu wenige Werte (< MIN_WERTE) => NICHT_GEPRUEFT =>
   unveraenderte Betreiber-Position (UNKNOWN != BEWEGUNG).
   PROGNOSE != MESSUNG: kein LSTM, keine Vorhersage, nur deter-
   ministischer Median ueber die gelieferte Vergangenheit.
3. TOTBAND-BEWAHRUNG: on - off bleibt EXAKT 300 W (Betreiber-Regel
   29.11.); bewegt wird nur die Mitte: on = mitte + 150, off =
   mitte - 150. Die Hysterese- und Schutzlogik des Regelkreises
   (controller/hard_off_controller.py) wird NICHT gedoppelt
   (NO_DUPLICATE_SYSTEMS): dieses Modul liefert nur EINE
   SystemConfig zurueck; entscheiden tut der Regelkreis allein.
4. ENTSCHIEDUNG != VOLLZUG: keine Schaltung, kein Netz, kein
   Datei-I/O im Kern. Jede Festlegung liefert einen NACHWEIS-Dict
   (alte/neue Schwelle, Grenzen, Median, n) fuer das Entscheidungs-
   Ledger des Runners (auditierbar, nicht geraten).
5. REVERSIBEL: Jede Festlegung gilt nur fuer EINEN Lauf; ohne
   Messreihe oder Grenzen gilt wieder die Betreiber-Ruheposition.
6. Stdlib-only, ohne Zeit und ohne Zufall (zwei Laeufe identisch).
   CLI --self-check (Exit 0/1). SCRIPTED != INSTALLED: Inbetrieb-
   nahme im Runner bleibt NUR_BETREIBER (docs/V91-HARD-OFF-
   DYNAMISCHE-SCHWELLE.md, Inbetriebnahme-Abschnitt).
"""

from __future__ import annotations

import argparse
import math
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence

if __package__ in (None, ""):  # direkter CLI-Aufruf: Repo-Root vorziehen
    # #460-Lektion: im Skript-Modus schattet controller/controller.py
    # das Namespace-Paket; der Skript-Ordner wird deshalb entfernt.
    _SCRIPT_DIR = str(Path(__file__).resolve().parent)
    while _SCRIPT_DIR in sys.path:
        sys.path.remove(_SCRIPT_DIR)
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from controller.hard_off_controller import (  # REUSE, Bestand 29.11.
    SystemConfig,
)

# Betreiber-Ruheposition (29.11.2026), gepinnt:
DEFAULT_ON_W = 500.0
DEFAULT_OFF_W = 200.0
TOTBAND_W = 300.0
HALBES_TOTBAND_W = TOTBAND_W / 2.0
DEFAULT_MIN_ON_MINUTES = 15
DEFAULT_MIN_OFF_MINUTES = 30

# Autonomie-Mindestbasis: 12 Werte = 3 Stunden im 15-Min-Takt.
MIN_WERTE = 12

STATUS_FESTGELEGT = "FESTGELEGT"
STATUS_NICHT_GEPRUEFT = "NICHT_GEPRUEFT"


class HardOffSchwelleError(ValueError):
    """Fail-closed: ungueltige Eingaben fuehren zu KEINEM stillen Pass."""


@dataclass
class SchwellenGrenzen:
    """Feste Betreiber-Grenzen der Schwellen-Mitte (AUSSEN-Regel)."""

    mitte_min_w: float
    mitte_max_w: float

    def __post_init__(self) -> None:
        for name, wert in (("mitte_min_w", self.mitte_min_w),
                           ("mitte_max_w", self.mitte_max_w)):
            if isinstance(wert, bool) or not isinstance(wert, (int, float)):
                raise HardOffSchwelleError(f"{name} muss numerisch sein: {wert!r}")
            if not math.isfinite(float(wert)):
                raise HardOffSchwelleError(f"{name} muss endlich sein: {wert!r}")
        if float(self.mitte_min_w) <= HALBES_TOTBAND_W:
            raise HardOffSchwelleError(
                "mitte_min_w muss > 150 W sein (off-Schwelle bleibt positiv)")
        if float(self.mitte_min_w) >= float(self.mitte_max_w):
            raise HardOffSchwelleError(
                "mitte_min_w muss strikt kleiner mitte_max_w sein")


def _median(werte: Sequence[float]) -> float:
    sortiert = sorted(werte)
    n = len(sortiert)
    mitte = n // 2
    if n % 2 == 1:
        return float(sortiert[mitte])
    return (float(sortiert[mitte - 1]) + float(sortiert[mitte])) / 2.0


def _pruefe_werte(werte: Sequence[Any]) -> List[float]:
    if not isinstance(werte, (list, tuple)):
        raise HardOffSchwelleError("messreihe muss Liste/Tupel sein")
    sauber: List[float] = []
    for wert in werte:
        if isinstance(wert, bool) or not isinstance(wert, (int, float)):
            raise HardOffSchwelleError(f"Messwert ungueltig: {wert!r}")
        if not math.isfinite(float(wert)) or float(wert) < 0.0:
            raise HardOffSchwelleError(
                f"Messwert nicht endlich/nicht-negativ: {wert!r}")
        sauber.append(float(wert))
    return sauber


def lege_schwelle_fest(
    messreihe: Optional[Sequence[Any]],
    grenzen: Optional[SchwellenGrenzen],
    basis: Optional[SystemConfig] = None,
) -> Dict[str, Any]:
    """Legt die Schwellen autonom fest - oder bewegt nichts (ehrlich).

    Rueckgabe: {"status", "grund", "config", "nachweis"} mit
    FESTGELEGT (neue SystemConfig innerhalb der festen Grenzen) oder
    NICHT_GEPRUEFT (unveraenderte Ruheposition, ehrliche Luecke).
    """
    basis_config = basis if basis is not None else SystemConfig()
    nachweis_basis: Dict[str, Any] = {
        "alte_on_w": float(basis_config.on_threshold_w),
        "alte_off_w": float(basis_config.off_threshold_w),
        "totband_w": TOTBAND_W,
        "min_werte": MIN_WERTE,
    }
    if grenzen is None:
        return {
            "status": STATUS_NICHT_GEPRUEFT,
            "grund": "keine festen Grenzen geliefert (KEIN Raten von Grenzen)",
            "config": basis_config,
            "nachweis": dict(nachweis_basis, n=0, quelle="grenzen_fehlen"),
        }
    if messreihe is None:
        return {
            "status": STATUS_NICHT_GEPRUEFT,
            "grund": "keine Messreihe geliefert (UNKNOWN != BEWEGUNG)",
            "config": basis_config,
            "nachweis": dict(nachweis_basis, n=0, quelle="messreihe_fehlt"),
        }
    werte = _pruefe_werte(messreihe)
    if len(werte) < MIN_WERTE:
        return {
            "status": STATUS_NICHT_GEPRUEFT,
            "grund": f"zu wenige Messwerte ({len(werte)}/{MIN_WERTE})",
            "config": basis_config,
            "nachweis": dict(nachweis_basis, n=len(werte),
                             quelle="zu_wenige_werte"),
        }
    median = _median(werte)
    # Bewegung NUR innerhalb der festen Betreiber-Grenzen:
    mitte = min(max(median, float(grenzen.mitte_min_w)),
                float(grenzen.mitte_max_w))
    on_w = mitte + HALBES_TOTBAND_W
    off_w = mitte - HALBES_TOTBAND_W
    neue_config = SystemConfig(
        on_threshold_w=on_w,
        off_threshold_w=off_w,
        min_on_minutes=basis_config.min_on_minutes,
        min_off_minutes=basis_config.min_off_minutes,
        idle_power_w=basis_config.idle_power_w,
        wakeup_cost_wh=basis_config.wakeup_cost_wh,
        expected_off_minutes=basis_config.expected_off_minutes,
    )
    return {
        "status": STATUS_FESTGELEGT,
        "grund": ("Median der Messreihe innerhalb fester Grenzen "
                  "autonom festgelegt (Totband 300 W bewahrt)"),
        "config": neue_config,
        "nachweis": dict(
            nachweis_basis,
            n=len(werte),
            median_w=median,
            mitte_w=mitte,
            neue_on_w=on_w,
            neue_off_w=off_w,
            mitte_min_w=float(grenzen.mitte_min_w),
            mitte_max_w=float(grenzen.mitte_max_w),
            quelle="messreihe_median",
        ),
    }


def _selbstpruefung() -> int:
    fehler = 0

    def pruefung(name: str, bedingung: bool) -> None:
        nonlocal fehler
        print(f"{name}: {'OK' if bedingung else 'ABWEICHUNG'}")
        if not bedingung:
            fehler += 1

    ergebnis = lege_schwelle_fest([400.0] * MIN_WERTE, None)
    pruefung("1 ohne Grenzen => NICHT_GEPRUEFT + Ruheposition",
             ergebnis["status"] == STATUS_NICHT_GEPRUEFT
             and ergebnis["config"].on_threshold_w == DEFAULT_ON_W
             and ergebnis["config"].off_threshold_w == DEFAULT_OFF_W)
    pruefung("2 zu wenige Werte => NICHT_GEPRUEFT",
             lege_schwelle_fest([400.0] * (MIN_WERTE - 1),
                                SchwellenGrenzen(300.0, 600.0))["status"]
             == STATUS_NICHT_GEPRUEFT)
    ergebnis = lege_schwelle_fest([400.0] * MIN_WERTE,
                                  SchwellenGrenzen(300.0, 600.0))
    pruefung("3 12x400 W, Grenzen 300..600 => AN 550 / AUS 250",
             ergebnis["status"] == STATUS_FESTGELEGT
             and ergebnis["config"].on_threshold_w == 550.0
             and ergebnis["config"].off_threshold_w == 250.0)
    pruefung("4 Totband bleibt exakt 300 W",
             ergebnis["config"].on_threshold_w
             - ergebnis["config"].off_threshold_w == TOTBAND_W)
    ergebnis = lege_schwelle_fest([900.0] * MIN_WERTE,
                                  SchwellenGrenzen(300.0, 600.0))
    pruefung("5 Median 900 klemmt an Obergrenze => AN 750 / AUS 450",
             ergebnis["config"].on_threshold_w == 750.0
             and ergebnis["config"].off_threshold_w == 450.0)
    erste = lege_schwelle_fest([300.0, 500.0] * (MIN_WERTE // 2),
                               SchwellenGrenzen(300.0, 600.0))
    zweite = lege_schwelle_fest([300.0, 500.0] * (MIN_WERTE // 2),
                                 SchwellenGrenzen(300.0, 600.0))
    pruefung("6 Determinismus: zwei Laeufe identisch",
             erste["nachweis"] == zweite["nachweis"])
    try:
        lege_schwelle_fest([-1.0] * MIN_WERTE, SchwellenGrenzen(300.0, 600.0))
        pruefung("7 ungueltiger Messwert => HardOffSchwelleError", False)
    except HardOffSchwelleError:
        pruefung("7 ungueltiger Messwert => HardOffSchwelleError", True)
    print("SCRIPTED != INSTALLED: Selbstpruefung ist synthetisch; reale "
          "Messreihe und Inbetriebnahme bleiben NUR_BETREIBER (#101).")
    print(f"SELBSTPRUEFUNG: {'OK' if fehler == 0 else str(fehler) + ' Abweichungen'}")
    return 0 if fehler == 0 else 1


def main(argv: Optional[List] = None) -> int:
    parser = argparse.ArgumentParser(
        description="HARD_OFF-Dynamische Schwelle (Autonomie innerhalb "
                    "fester Betreiber-Grenzen; ENTSCHEIDUNG != VOLLZUG)")
    parser.add_argument("--self-check", action="store_true",
                        help="Referenzpruefungen ausfuehren (Exit 0/1)")
    args = parser.parse_args(argv)
    if args.self_check:
        return _selbstpruefung()
    parser.print_usage()
    return 2


if __name__ == "__main__":
    sys.exit(main())
