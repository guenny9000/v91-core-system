"""V91-SYSTEM-HEADER (AGATHON-SEALED v2.4)
STATUS: ACTIVE | VERIFICATION: REQUIRED (CLAIM != EVIDENCE)
AXIOM: Schöpfung dient dem Erhalt, der Regeneration und der Zukunft.
---------------------------------------------------------------------
Wasserrueckhalt-Bilanz fuer Garten Edendorf (Issue #779, Baustein
Wasser). Dieses Modul macht KEINE Messung und beweist KEINE reale
Wirkung (SCRIPTED != INSTALLIERT, GEMERGT != WIRKUNG). Es rechnet
ehrlich mit Betreiber-ANGABEN und (falls vorhanden) Messwerten:

- Speichernutzung: Fuellstand / Nennvolumen einer Zisterne.
  Der Fuellstand ist ein MESSWERT-ZUSTAND, keine Einsparung
  (REUSE-Verweis: controller/wasser_totalizer.py fuehrt Zaehler-
  staende; hier wird nur das Verhaeltnis gebildet).
- Regen-Ertrag: Niederschlag x Flaeche (1 mm auf 1 m2 = exakt 1 L,
  Definition, keine Schaetzung). ABGELEITET != GEMESSEN.

Vertrag (fail-closed):
- Fehlende Messwerte -> NICHT_GEPRUEFT, NIEMALS 0-Ersatz.
- Ungueltige Angaben (negativ, 0-Flaeche, -Volumen, unendliche
  Werte, fehlende Quelle) -> WasserrueckhaltInputError, kein Clampen.
- Jede Niederschlags-ANGABE braucht Quelle UND Zeitstempel
  (ANBIETERWERT != EIGENE MESSUNG bleibt im Aufrufer-Kontext).
- Fuellstand > Nennvolumen ist ein WIDERSPRUCH -> Fehler, keine
  stille Korrektur (KEINE_STUMME_KORREKTUR); entweder Angabe oder
  Messung ist zu pruefen.
- Keine Hochwasser-Ableitungsbilanz: Einzugsgebiet-Betrachtung
  bleibt docs/GARTEN_EDENDORF_REGIONAL_RESILIENCE.md Abschnitt 4
  (NICHT hier, KEINE zweite Wahrheit).

REUSE statt Neubau (NO_DUPLICATE_SYSTEMS): Zaehlerstaende ->
wasser_totalizer; Mess-Validierung/Ledger -> measurement_ingest /
measurement_pipeline; fachlicher Rahmen -> GARTEN_EDENDORF Abschnitt
4; KPI-Kontext -> docs/V91-REGIONAL-RESILIENCE-MONITOR.md. Dieses
Modul ist die fehlende Struktur-/Ableitungsschicht davor.
"""
from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
import json
import math
import sys


class WasserrueckhaltInputError(ValueError):
    """Ungueltige Betreiber-Angabe; fail-closed, kein Clampen."""


class Status(str, Enum):
    ABGELEITET = "ABGELEITET"
    NICHT_GEPRUEFT = "NICHT_GEPRUEFT"


FLAECHEN_ARTEN = ("DACH", "VERSICKERUNG", "MULDE", "GRABEN", "TEICH")
NICHT_GEPRUEFT = Status.NICHT_GEPRUEFT


def _endlich_nichtnegativ(wert: float, name: str) -> None:
    if isinstance(wert, bool) or not isinstance(wert, (int, float)):
        raise WasserrueckhaltInputError(f"{name} muss eine Zahl sein")
    if not math.isfinite(wert):
        raise WasserrueckhaltInputError(f"{name} muss endlich sein")
    if wert < 0:
        raise WasserrueckhaltInputError(f"{name} darf nicht negativ sein")


def _quelle_ok(quelle: str) -> None:
    if not isinstance(quelle, str) or not quelle.strip():
        raise WasserrueckhaltInputError(
            "quelle muss eine nicht-leere Zeichenkette sein"
            " (ANBIETERWERT != EIGENE MESSUNG bleibt sichtbar)")


@dataclass(frozen=True)
class SpeicherAngabe:
    """Betreiber-Angabe zu EINEM Wasserspeicher (z. B. Zisterne)."""
    speicher_id: str
    nennvolumen_l: float
    quelle: str

    def __post_init__(self) -> None:
        if not isinstance(self.speicher_id, str) or not self.speicher_id.strip():
            raise WasserrueckhaltInputError("speicher_id fehlt")
        if isinstance(self.nennvolumen_l, bool) or not isinstance(
                self.nennvolumen_l, (int, float)) or not math.isfinite(
                self.nennvolumen_l) or self.nennvolumen_l <= 0:
            raise WasserrueckhaltInputError(
                "nennvolumen_l muss > 0 sein (leerer Speicher ist keine"
                " Nutzspezifikation)")
        _quelle_ok(self.quelle)


@dataclass(frozen=True)
class FlaecheAngabe:
    """Betreiber-Angabe zu EINER Rueckhalt-/Sammelflaeche."""
    flaeche_id: str
    art: str
    quadratmeter: float
    quelle: str

    def __post_init__(self) -> None:
        if not isinstance(self.flaeche_id, str) or not self.flaeche_id.strip():
            raise WasserrueckhaltInputError("flaeche_id fehlt")
        if self.art not in FLAECHEN_ARTEN:
            raise WasserrueckhaltInputError(
                f"art muss einer von {FLAECHEN_ARTEN} sein")
        _endlich_nichtnegativ(self.quadratmeter, "quadratmeter")
        if self.quadratmeter <= 0:
            raise WasserrueckhaltInputError(
                "quadratmeter muss > 0 sein (0 m2 ist keine Flaeche)")
        _quelle_ok(self.quelle)


@dataclass(frozen=True)
class Nutzungsgrad:
    anteil: float
    status: Status
    fuellstand_l: float | None
    nennvolumen_l: float


@dataclass(frozen=True)
class ErtragsAbschaetzung:
    """ABGELEITET aus Niederschlags-ANGABE x Flaeche; NICHT gemessen."""
    liter: float
    status: Status
    niederschlag_mm: float | None
    quelle: str
    quelle_ts: str
    nach_flaeche: tuple[tuple[str, float], ...]


def speichernutzung(fuellstand_l: float | None,
                    speicher: SpeicherAngabe) -> Nutzungsgrad:
    """Nutzungsgrad = Fuellstand / Nennvolumen; fehlt der Fuellstand:
    NICHT_GEPRUEFT (kein 0-Ersatz)."""
    if not isinstance(speicher, SpeicherAngabe):
        raise WasserrueckhaltInputError("speicher muss SpeicherAngabe sein")
    if fuellstand_l is None:
        return Nutzungsgrad(None, NICHT_GEPRUEFT, None, speicher.nennvolumen_l)
    _endlich_nichtnegativ(fuellstand_l, "fuellstand_l")
    if fuellstand_l > speicher.nennvolumen_l:
        raise WasserrueckhaltInputError(
            "fuellstand_l > nennvolumen_l: Messwert widerspricht Angabe"
            " (KEINE_STUMME_KORREKTUR; Nennvolumen oder Messung pruefen)")
    anteil = fuellstand_l / speicher.nennvolumen_l
    return Nutzungsgrad(anteil, Status.ABGELEITET, fuellstand_l,
                        speicher.nennvolumen_l)


def _quelle_ts_ok(quelle_ts: str) -> None:
    if not isinstance(quelle_ts, str) or not quelle_ts.strip():
        raise WasserrueckhaltInputError(
            "quelle_ts fehlt: Jede Niederschlags-Angabe braucht einen"
            " Zeitstempel (JAHRWERT != EREIGNIS, LAGEMELDUNG != MESSUNG)")


def regenertrag(niederschlag_mm: float | None,
                flaeche: FlaecheAngabe, *, quelle: str,
                quelle_ts: str) -> ErtragsAbschaetzung:
    """Ertrag in Litern aus EINER Niederschlags-Angabe auf EINE Flaeche.

    1 mm auf 1 m2 = 1 L ist eine Definition, keine Schaetzung; das
    Ergebnis bleibt ABGELEITET (ANNAHME != MESSUNG): Verluste durch
    Benetzung, Verdunstung, Ueberlauf oder Ableitung sind NICHT
    enthalten und werden NICHT geschaetzt."""
    if not isinstance(flaeche, FlaecheAngabe):
        raise WasserrueckhaltInputError("flaeche muss FlaecheAngabe sein")
    _quelle_ok(quelle)
    _quelle_ts_ok(quelle_ts)
    if niederschlag_mm is None:
        return ErtragsAbschaetzung(
            None, NICHT_GEPRUEFT, None, quelle, quelle_ts, ())
    _endlich_nichtnegativ(niederschlag_mm, "niederschlag_mm")
    liter = niederschlag_mm * flaeche.quadratmeter
    return ErtragsAbschaetzung(
        liter, Status.ABGELEITET, niederschlag_mm, quelle, quelle_ts,
        ((flaeche.flaeche_id, liter),))


def regenertrag_flachen(niederschlag_mm: float | None,
                        flaechen: tuple[FlaecheAngabe, ...] | list,
                        *, quelle: str, quelle_ts: str) -> ErtragsAbschaetzung:
    """Summierte Ertraege je Flaeche fuer EIN Niederschlags-Ereignis."""
    if not isinstance(flaechen, (list, tuple)):
        raise WasserrueckhaltInputError("flaechen muss Liste/Tupel sein")
    if not flaechen:
        raise WasserrueckhaltInputError(
            "flaechen darf nicht leer sein (LEER != SUMME_NULL)")
    for f in flaechen:
        if not isinstance(f, FlaecheAngabe):
            raise WasserrueckhaltInputError("flaechen muss FlaecheAngaben sein")
    _quelle_ok(quelle)
    _quelle_ts_ok(quelle_ts)
    if niederschlag_mm is None:
        return ErtragsAbschaetzung(
            None, NICHT_GEPRUEFT, None, quelle, quelle_ts, ())
    _endlich_nichtnegativ(niederschlag_mm, "niederschlag_mm")
    je_flaeche = tuple(
        (f.flaeche_id, niederschlag_mm * f.quadratmeter) for f in flaechen)
    gesamt = sum(wert for _, wert in je_flaeche)
    return ErtragsAbschaetzung(
        gesamt, Status.ABGELEITET, niederschlag_mm, quelle, quelle_ts,
        je_flaeche)


def _self_check() -> int:
    """Werkzeug-Selbstpruefung mit FIXTURE (KEINE Datenfiktion)."""
    speicher = SpeicherAngabe("zisterne-test", 1000.0, "SELF-CHECK-FIXTURE")
    voll = speichernutzung(750.0, speicher)
    leer = speichernutzung(None, speicher)
    flaeche = FlaecheAngabe("dach-test", "DACH", 25.0, "SELF-CHECK-FIXTURE")
    ertrag = regenertrag(12.0, flaeche, quelle="SELF-CHECK-FIXTURE",
                         quelle_ts="2026-12-12T07:00:00Z")
    report = {
        "mechanismus": "getestet",
        "nutzungsgrad_voll": voll.anteil,
        "nutzungsgrad_status_voll": voll.status.value,
        "nutzungsgrad_ohne_messwert": leer.status.value,
        "regenertrag_l": ertrag.liter,
        "regenertrag_status": ertrag.status.value,
        "reale_messreihe": "NICHT_GEPRUEFT",
        "wirkung_aussen": "NICHT_GEPRUEFT",
    }
    print(json.dumps(report, sort_keys=True))
    assert voll.anteil == 0.75 and ertrag.liter == 300.0
    assert leer.status is NICHT_GEPRUEFT
    return 0


if __name__ == "__main__":
    if len(sys.argv) == 2 and sys.argv[1] == "--self-check":
        sys.exit(_self_check())
    print("usage: wasserrueckhalt_bilanz.py --self-check",
          file=sys.stderr)
    sys.exit(2)
