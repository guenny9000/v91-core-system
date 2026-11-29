#!/usr/bin/env python3
"""
V91-SYSTEM-HEADER (AGATHON-SEALED v2.4)
---------------------------------------------------------------------
STATUS: ACTIVE | VERIFICATION: REQUIRED (CLAIM != EVIDENCE)
AXIOM: Schöpfung dient dem Erhalt, der Regeneration und der Zukunft.
---------------------------------------------------------------------
HARD_OFF-Schaltentscheidungskern: zustandsbasierter Regelkreis fuer
eine Verbraucherlast nach Betreiber-Regeln (29.11.2026): AN erst ab
500 W Ueberschuss, AUS erst unter 200 W (300 W Totband gegen
Wolken-Flattern), Mindestlaufzeit 15 Min ON, Mindest-Auszeit 30 Min
OFF, keine Schaltung ohne verifizierten Zaehler (UNKNOWN = Stopp),
kein HARD_OFF ohne nachgewiesenen Hardware-Weckpfad, Kernlast-
Schutz hat hoechste Prioritaet, Netto-Pruefung: Aufwachkosten duerfen
die erwartete Ersparnis nicht uebersteigen (Betreiber-Regel: keine
Ersparnis bleibt es ON).

Haertung gegenueber dem Betreiber-Entwurf (29.11.2026):
- ENTSCHIEDUNG != VOLLZUG: dieses Modul schaltet NICHTS. Es liefert
  nur eine Schalt-ENTSCHEIDUNG als dict. Jede reale Ausfuehrung
  braucht die Autorisierungskette (controller/verbund_arbeitszyklus.
  py pruefe_steueraktion) UND eine je Aktion freigegebene Allowlist
  des Betreibers (FREIGABE != BERECHTIGUNG). Kein Relais, kein
  Netz, kein Datei-I/O im Kern.
- UNKNOWN = Stopp: surplus_w muss endlich sein (None/NaN/inf/nicht
  numerisch => BLOCKED), meter_verified/wake_path_verified/is_core_
  load muessen echte bools sein (kein 1/0/"yes"-Gleiten), Zeit darf
  nicht zuruecklaufen (BLOCKED, kein Stillstandszaehler-Fake).
- ANNAHME != MESSUNG: idle_power_w, wakeup_cost_wh und expected_
  off_minutes sind PROGNOSE-Parameter. Der Wert saved_wh_prognose
  ist eine Rechnung, KEINE gemessene Einsparung.

REUSE-Abgrenzung (NO_DUPLICATE_SYSTEMS):
- controller/verbund_arbeitszyklus.py (pruefe_steueraktion) bleibt
  die alleinverbindliche AUTORISIERUNGSSCHicht fuer Steueraktionen;
  dieser Kern erzeugt nur die physikalische ENTSCHEIDUNG und
  dupliziert KEINE Policy-Pruefung.
- V91_Agathon src/v91/control_adapter.py bleibt die AUSFUEHRUNGS-
  seite (pause/isolate/restore auf registrierten Komponenten);
- controller/energy_charts_adapter.py bleibt DATENQUELLE (Anbieter-
  werte); dieser Kern konsumiert Ueberschusswerte als EINGABE.

Grenzen (bindend): SCRIPTED != INSTALLED, MECHANISMUS != MESSUNG,
echte Einsparung erst mit echtem Zaehler vor Ort (Issue #101/#100/
#103, NUR_BETREIBER), SIMULATION != ECHTLAUF.
"""

from __future__ import annotations

import argparse
import math
import sys
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Sequence, Tuple

ZUSTAND_ON = "ON"
ZUSTAND_HARD_OFF = "HARD_OFF"
AKTION_KEINE = "KEINE"
AKTION_SCHALT_AUS = "SCHALT_AUS"
AKTION_SCHALT_AN = "SCHALT_AN"
AKTION_GESPERRT = "GESPERRT"


class HardOffConfigError(ValueError):
    """Fail-closed bei ungueltiger Konfiguration: kein Clampen."""


@dataclass
class SystemConfig:
    on_threshold_w: float = 500.0
    off_threshold_w: float = 200.0
    min_on_minutes: int = 15
    min_off_minutes: int = 30
    idle_power_w: float = 40.0
    wakeup_cost_wh: float = 5.0
    expected_off_minutes: float = 60.0

    def __post_init__(self) -> None:
        spec: Sequence[Tuple[str, Any, Tuple[float, float], bool]] = (
            ("on_threshold_w", self.on_threshold_w, (0.0, math.inf), True),
            ("off_threshold_w", self.off_threshold_w, (0.0, math.inf), True),
            ("min_on_minutes", self.min_on_minutes, (0, math.inf), True),
            ("min_off_minutes", self.min_off_minutes, (0, math.inf), True),
            ("idle_power_w", self.idle_power_w, (0.0, math.inf), True),
            ("wakeup_cost_wh", self.wakeup_cost_wh, (0.0, math.inf), True),
            ("expected_off_minutes", self.expected_off_minutes, (0.0, math.inf), True),
        )
        for name, wert, (low, _high), strictly in spec:
            if isinstance(wert, bool) or not isinstance(wert, (int, float)):
                raise HardOffConfigError(f"{name} muss numerisch sein: {wert!r}")
            if not math.isfinite(float(wert)):
                raise HardOffConfigError(f"{name} muss endlich sein: {wert!r}")
            if strictly and float(wert) <= low:
                raise HardOffConfigError(f"{name} muss > {low} sein: {wert!r}")
        if self.on_threshold_w <= self.off_threshold_w:
            raise HardOffConfigError(
                "on_threshold_w muss strikt groesser off_threshold_w sein "
                "(positives Totband gegen Flattern)")


@dataclass
class Regelkreis:
    """Zustandsautomat fuer EINE Last (funktional, ohne Seiteneffekte)."""

    config: SystemConfig = field(default_factory=SystemConfig)
    zustand: str = ZUSTAND_ON
    letzter_wechsel_min: int = 0

    def _status(self, minute: int, aktion: str, grund: str,
                surplus_w: Optional[float] = None,
                vergangen_min: Optional[int] = None) -> Dict[str, Any]:
        return {
            "minute": minute,
            "zustand": self.zustand,
            "aktion": aktion,
            "grund": grund,
            "surplus_w": surplus_w,
            "vergangen_min": vergangen_min,
        }

    def bewerte(self, minute: int, surplus_w: Any,
                meter_verified: Any, wake_path_verified: Any,
                is_core_load: Any) -> Dict[str, Any]:
        """Eine Entscheidung je Aufruf. Fail-closed, nie ruhig falsch."""
        if isinstance(minute, bool) or not isinstance(minute, int):
            return self._status(-1, AKTION_GESPERRT, "Minute muss int sein")
        if minute < self.letzter_wechsel_min:
            return self._status(minute, AKTION_GESPERRT,
                                "Zeitregression abgewiesen (UNKNOWN = Stopp)")
        for name, wert in (("meter_verified", meter_verified),
                           ("wake_path_verified", wake_path_verified),
                           ("is_core_load", is_core_load)):
            if not isinstance(wert, bool):
                return self._status(minute, AKTION_GESPERRT,
                                    f"{name} nicht als bool verifizierbar "
                                    "(UNKNOWN = Stopp)")
        if (isinstance(surplus_w, bool) or not isinstance(surplus_w, (int, float))
                or not math.isfinite(float(surplus_w))):
            return self._status(minute, AKTION_GESPERRT,
                                "surplus_w nicht endlich messbar (UNKNOWN = Stopp)")
        surplus = float(surplus_w)
        vergangen = minute - self.letzter_wechsel_min
        cfg = self.config

        # 1. Kernlast-Schutz: hoechste Prioritaet, schlaegt alles.
        if is_core_load:
            if self.zustand != ZUSTAND_ON:
                self.zustand = ZUSTAND_ON
                self.letzter_wechsel_min = minute
                return self._status(minute, AKTION_SCHALT_AN,
                                    "Kernlast-Schutz: Grundversorgung ON",
                                    surplus, vergangen)
            return self._status(minute, AKTION_KEINE,
                                "Kernlast-Schutz: bleibt ON", surplus, vergangen)

        # 2. Zaehler-Verifizierung: UNKNOWN = Stopp, Zustand unveraendert.
        if not meter_verified:
            return self._status(minute, AKTION_GESPERRT,
                                "Zaehler nicht verifiziert (keine Schaltung)",
                                surplus, vergangen)

        # 3. ON -> HARD_OFF.
        if self.zustand == ZUSTAND_ON:
            if surplus >= cfg.off_threshold_w:
                return self._status(minute, AKTION_KEINE,
                                    "ON (Hysterese haelt, kein Flattern)",
                                    surplus, vergangen)
            if vergangen < cfg.min_on_minutes:
                return self._status(minute, AKTION_KEINE,
                                    f"Mindest-ON-Zeit laeuft "
                                    f"({vergangen}/{cfg.min_on_minutes} Min)",
                                    surplus, vergangen)
            if not wake_path_verified:
                return self._status(minute, AKTION_GESPERRT,
                                    "Kein Hardware-Weckpfad nachgewiesen "
                                    "(kein HARD_OFF)", surplus, vergangen)
            saved_wh = (cfg.idle_power_w * cfg.expected_off_minutes) / 60.0
            if saved_wh <= cfg.wakeup_cost_wh:
                return self._status(minute, AKTION_KEINE,
                                    f"Keine Netto-Einsparung: Prognose "
                                    f"{saved_wh:.2f} Wh <= Aufwecken "
                                    f"{cfg.wakeup_cost_wh:.2f} Wh => bleibt ON",
                                    surplus, vergangen)
            self.zustand = ZUSTAND_HARD_OFF
            self.letzter_wechsel_min = minute
            return self._status(minute, AKTION_SCHALT_AUS,
                                "HARD_OFF: unter AUS-Schwelle, Min-ON erfuellt, "
                                "Weckpfad + Netto-Ersparnis belegt => 0 W",
                                surplus, vergangen)

        # 4. HARD_OFF -> ON.
        if surplus < cfg.on_threshold_w:
            return self._status(minute, AKTION_KEINE,
                                "Bleibt HARD_OFF (unter AN-Schwelle, Hysterese)",
                                surplus, vergangen)
        if vergangen < cfg.min_off_minutes:
            return self._status(minute, AKTION_KEINE,
                                f"Mindest-OFF-Zeit laeuft "
                                f"({vergangen}/{cfg.min_off_minutes} Min)",
                                surplus, vergangen)
        self.zustand = ZUSTAND_ON
        self.letzter_wechsel_min = minute
        return self._status(minute, AKTION_SCHALT_AN,
                            "ON: Ueberschuss >= AN-Schwelle und "
                            "Mindest-OFF-Zeit erreicht", surplus, vergangen)


REFERENZ_SZENARIO: List[Tuple[int, float, bool, bool, bool]] = [
    (0, 650.0, True, True, False),
    (10, 450.0, True, True, False),
    (20, 180.0, True, True, False),
    (30, 400.0, True, True, False),
    (45, 620.0, True, True, False),
    (60, 620.0, True, True, False),
    (70, 800.0, False, True, False),
    (80, 100.0, True, True, True),
]


def laufe_szenario(schritte: Sequence[Tuple[int, float, bool, bool, bool]],
                   config: Optional[SystemConfig] = None) -> List[Dict[str, Any]]:
    kreis = Regelkreis(config=config or SystemConfig())
    ergebnisse: List[Dict[str, Any]] = []
    for schritt in schritte:
        ergebnisse.append(kreis.bewerte(*schritt))
    return ergebnisse


def _selbstpruefung() -> int:
    ergebnisse = laufe_szenario(REFERENZ_SZENARIO)
    erwartung = [
        (ZUSTAND_ON, AKTION_KEINE),
        (ZUSTAND_ON, AKTION_KEINE),
        (ZUSTAND_HARD_OFF, AKTION_SCHALT_AUS),
        (ZUSTAND_HARD_OFF, AKTION_KEINE),
        (ZUSTAND_HARD_OFF, AKTION_KEINE),
        (ZUSTAND_ON, AKTION_SCHALT_AN),
        (ZUSTAND_ON, AKTION_GESPERRT),
        (ZUSTAND_ON, AKTION_KEINE),
    ]
    fehler = 0
    for res, (w_zustand, w_aktion) in zip(ergebnisse, erwartung):
        if res["zustand"] != w_zustand or res["aktion"] != w_aktion:
            fehler += 1
        print(f"Min {res['minute']:02d} | {res['zustand']:8s} | "
              f"{res['aktion']:11s} | {res['grund']}")
    print("SIMULATION != ECHTLAUF: Referenzszenario ist synthetisch, "
          "reale Messung bleibt NUR_BETREIBER (Issue #101).")
    if fehler:
        print(f"SELBSTPRUEFUNG: {fehler} Abweichungen")
        return 1
    print("SELBSTPRUEFUNG: OK (8/8 Referenzpunkte)")
    return 0


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(
        description="HARD_OFF-Schaltentscheidungskern (nur ENTSCHEIDUNG, "
                    "kein Vollzug; SIMULATION != ECHTLAUF)")
    parser.add_argument("--self-check", action="store_true",
                        help="Referenzszenario pruefen (Exit 0/1)")
    args = parser.parse_args(argv)
    if args.self_check:
        return _selbstpruefung()
    parser.print_usage()
    return 2


if __name__ == "__main__":
    sys.exit(main())
