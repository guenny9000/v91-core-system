#!/usr/bin/env python3
"""
V91-SYSTEM-HEADER (AGATHON-SEALED v2.4)
---------------------------------------------------------------------
STATUS: ACTIVE | VERIFICATION: REQUIRED (CLAIM != EVIDENCE)
AXIOM: Schöpfung dient dem Erhalt, der Regeneration und der Zukunft.
---------------------------------------------------------------------

Ressourcen-Limits (Issue #8-Rest: Ressourcen-Limits): EINE geteilte,
stdlib-only Eingabe- und Laufzeit-Begrenzung fuer Offline-Kernwerkzeuge.
Kein Netz, kein Subprocess, kein Ledger- oder Outbox-Schreibzugriff,
kein echtes Schlafen (die Uhr wird injiziert).

Vertrag (fail-closed):
- RessourcenLimits(max_bytes, max_zeilen, max_eintraege, max_laufzeit_s):
  alle Grenzen sind optional, aber MINDESTENS EINE muss gesetzt, endlich
  und > 0 sein (FEHLER_KEINE_GRENZE). Nicht-int, bool, NaN, +inf/-inf,
  0 oder negativ sind Fehler, niemals still akzeptiert (KEINE_STILLE_*
  -Schwaeche; eine ungueltige Grenze ist keine Grenze).
- lies_begrenzt(pfad): liest Text SEQUENZIELL zeilenweise mit Byte- und
  Zeilen-Obergrenze. Ueberschreitung -> RessourcenLimitsError mit
  limit_kz und Messwerten; es wird NIEMALS still gekuerzt (stilles
  Kuerzen haette unbegrenzte Eingaben als Erfolg erscheinen lassen,
  UNKNOWN != PASS). Dateifehler (fehlt/leserunfaehig) werden als
  RessourcenLimitsError(DATEI_NICHT_LESBAR) gemeldet, Originalfehler
  angehaengt.
- pruefe_eintraege(n) / pruefe_bytes(n) / pruefe_zeilen(n): einzelne
  fail-closed Grenzpruefungen fuer Zaehler in Werkzeugen.
- Laufzeitgrenze: injizierte monotone Uhr, pruefe_laufzeit() kann je
  Iteration aufgerufen werden; Ueberschreitung -> LIMIT_UEBERSCHRITTEN
  (KEIN_ENDELOS). Ohne Grenze bleibt die Pruefung ein No-Op, das
  Werkzeug entscheidet die Grenze, nicht dieses Modul.
- Jedes Ergebnis liefert eine Messung (bytes, zeilen, eintraege),
  nie nur einen Status (MESSUNG != BEHAUPTUNG).

REUSE statt Neubau (NO_DUPLICATE_SYSTEMS):
- controller/bounded_retry.py = geteilte Wiederholungspolitik (unberuehrt).
- controller/resource_admission.py = Kapazitaetsmessung und Zulassung
  (Issue #47 Stage 3, unberuehrt): misst CPU/RAM/Platte des Hosts und
  entscheidet Zulassung; dieses Modul hier begrenzt EINGABEN und
  Schleifenlaeufe eines Werkzeugs, misst keine Hostressourcen.
- controller/archive_restore_bilanz.py = Domain-Limits beim ZIP-Restore
  (unberuehrt); dieses Modul ist die geteilte Grenzpolitik fuer neue
  Offline-Werkzeuge. Bestehende gruene Werkzeuge werden NICHT angefasst
  (Betreiber-Arbeitsregel); eine Integration erfolgt je Werkzeug als
  eigener kleiner Block (DOKUMENTIERT != UEBERALL_IMPLEMENTIERT).

Grenzen (ehrlich): LIMIT != ABSICHERUNG gegen boesen Willen (wer die
Grenze zu hoch setzt, bekommt keine Grenze); Textmodus liest UTF-8;
Binaerdateien sind NICHT_GEPRUEFT. GATE != ENTSCHEIDUNG != AUSFUEHRUNG.
"""

from __future__ import annotations

import argparse
import sys
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable, Optional

SCHEMA = "v91.ressourcen_limits.v1"


class RessourcenLimitsError(Exception):
    """Fail-closed Fehler mit maschinenlesbarem kennzeichen."""

    def __init__(self, kennzeichen: str, detail: str = "") -> None:
        self.kennzeichen = kennzeichen
        self.detail = detail
        super().__init__(f"{kennzeichen}: {detail}" if detail else kennzeichen)


def _ist_endliche_positive_ganze_zahl(wert: Any, name: str) -> int:
    if isinstance(wert, bool) or not isinstance(wert, int):
        raise RessourcenLimitsError(
            "UNGUELTIGE_GRENZE", f"{name} muss int sein, ist {type(wert).__name__}"
        )
    if wert <= 0:
        raise RessourcenLimitsError(
            "UNGUELTIGE_GRENZE", f"{name} muss > 0 sein, ist {wert}"
        )
    return wert


@dataclass
class Messung:
    """Messwerte eines begrenzten Laufs; UNKNOWN wird nie als 0 ausgegeben."""

    bytes_gelesen: int = 0
    zeilen_gelesen: int = 0
    eintraege_gezaehlt: int = 0

    def als_dict(self) -> dict[str, int]:
        return {
            "bytes_gelesen": self.bytes_gelesen,
            "zeilen_gelesen": self.zeilen_gelesen,
            "eintraege_gezaehlt": self.eintraege_gezaehlt,
        }


class RessourcenLimits:
    """Geteilte Eingabe- und Laufzeitgrenzen fuer Offline-Werkzeuge."""

    def __init__(
        self,
        max_bytes: Optional[int] = None,
        max_zeilen: Optional[int] = None,
        max_eintraege: Optional[int] = None,
        max_laufzeit_s: Optional[int] = None,
        uhr: Optional[Callable[[], float]] = None,
    ) -> None:
        self.max_bytes = (
            _ist_endliche_positive_ganze_zahl(max_bytes, "max_bytes")
            if max_bytes is not None
            else None
        )
        self.max_zeilen = (
            _ist_endliche_positive_ganze_zahl(max_zeilen, "max_zeilen")
            if max_zeilen is not None
            else None
        )
        self.max_eintraege = (
            _ist_endliche_positive_ganze_zahl(max_eintraege, "max_eintraege")
            if max_eintraege is not None
            else None
        )
        self.max_laufzeit_s = (
            _ist_endliche_positive_ganze_zahl(max_laufzeit_s, "max_laufzeit_s")
            if max_laufzeit_s is not None
            else None
        )
        if (
            self.max_bytes is None
            and self.max_zeilen is None
            and self.max_eintraege is None
            and self.max_laufzeit_s is None
        ):
            raise RessourcenLimitsError(
                "FEHLER_KEINE_GRENZE",
                "mindestens eine Grenze (max_bytes, max_zeilen, "
                "max_eintraege, max_laufzeit_s) muss gesetzt sein",
            )
        self._uhr = uhr if uhr is not None else time.monotonic
        self._start = self._uhr()
        self.messung = Messung()

    # -- einzelne Grenzpruefungen ------------------------------------

    def pruefe_bytes(self, anzahl: int) -> None:
        if self.max_bytes is not None and anzahl > self.max_bytes:
            raise RessourcenLimitsError(
                "LIMIT_UEBERSCHRITTEN",
                f"bytes={anzahl} > max_bytes={self.max_bytes}",
            )

    def pruefe_zeilen(self, anzahl: int) -> None:
        if self.max_zeilen is not None and anzahl > self.max_zeilen:
            raise RessourcenLimitsError(
                "LIMIT_UEBERSCHRITTEN",
                f"zeilen={anzahl} > max_zeilen={self.max_zeilen}",
            )

    def pruefe_eintraege(self, anzahl: int) -> None:
        if self.max_eintraege is not None and anzahl > self.max_eintraege:
            raise RessourcenLimitsError(
                "LIMIT_UEBERSCHRITTEN",
                f"eintraege={anzahl} > max_eintraege={self.max_eintraege}",
            )

    def pruefe_laufzeit(self) -> None:
        if self.max_laufzeit_s is None:
            return
        vergangen = self._uhr() - self._start
        if vergangen > self.max_laufzeit_s:
            raise RessourcenLimitsError(
                "LIMIT_UEBERSCHRITTEN",
                f"laufzeit_s={vergangen} > max_laufzeit_s={self.max_laufzeit_s}",
            )

    # -- begrenztes Lesen ---------------------------------------------

    def lies_begrenzt(self, pfad: str | Path) -> tuple[str, dict[str, int]]:
        """Liest eine Textdatei sequenziell unter Byte-/Zeilen-/Laufzeitgrenze.

        Ueberschreitung -> Fehler (NIEMALS stilles Kuerzen). Rueckgabe:
        (inhalt, messung). DATEI_NICHT_LESBAR bei OSError; Binaer- oder
        Nicht-UTF-8-Inhalt ist NICHT_GEPRUEFT und schlaegt als
        DEKODIERFEHLER fehl (fail-closed, kein Teil-Erfolg).
        """
        datei = Path(pfad)
        try:
            with datei.open("r", encoding="utf-8", newline="") as handle:
                teile: list[str] = []
                bytes_gelesen = 0
                zeilen_gelesen = 0
                for zeile in handle:
                    self.pruefe_laufzeit()
                    zeilen_gelesen += 1
                    self.pruefe_zeilen(zeilen_gelesen)
                    bytes_gelesen += len(zeile.encode("utf-8"))
                    self.pruefe_bytes(bytes_gelesen)
                    teile.append(zeile)
                inhalt = "".join(teile)
        except UnicodeDecodeError as fehler:
            raise RessourcenLimitsError(
                "DEKODIERFEHLER", f"{datei}: {fehler}"
            ) from fehler
        except OSError as fehler:
            raise RessourcenLimitsError(
                "DATEI_NICHT_LESBAR", f"{datei}: {fehler}"
            ) from fehler
        self.messung.bytes_gelesen = bytes_gelesen
        self.messung.zeilen_gelesen = zeilen_gelesen
        self.messung.eintraege_gezaehlt += zeilen_gelesen
        return inhalt, self.messung.als_dict()

    # -- Selbstcheck ----------------------------------------------------

    @staticmethod
    def selbstcheck() -> list[str]:
        """Kurze Sonden fuer --self-check; Rueckgabe = Fehlerliste."""
        import tempfile

        fehler: list[str] = []
        with tempfile.TemporaryDirectory() as tmp_str:
            tmp = Path(tmp_str)
            probe = tmp / "probe.txt"
            probe.write_text("a\n" * 30, encoding="utf-8")
            # Sonde 1: ohne Grenze -> Fehler
            try:
                RessourcenLimits()
                fehler.append("FEHLER_KEINE_GRENZE nicht ausgeloest")
            except RessourcenLimitsError:
                pass
            # Sonde 2: Lesen unter Grenze ok
            try:
                limits = RessourcenLimits(max_bytes=100, max_zeilen=40)
                inhalt, messung = limits.lies_begrenzt(probe)
                if messung["zeilen_gelesen"] != 30 or len(inhalt) != 60:
                    fehler.append("Messung falsch")
            except RessourcenLimitsError as e:
                fehler.append(f"Sonde 2 zu Unrecht fehlerhaft: {e}")
            # Sonde 3: Ueberschreitung -> Fehler, nicht stilles Kuerzen
            try:
                RessourcenLimits(max_bytes=10).lies_begrenzt(probe)
                fehler.append("LIMIT_UEBERSCHRITTEN nicht ausgeloest")
            except RessourcenLimitsError:
                pass
        return fehler


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Ressourcen-Limits Selbstcheck")
    parser.add_argument("--self-check", action="store_true")
    parser.add_argument(
        "--text", help="liest TEXT als Datei mit den Grenzen MAX_BYTES/MAX_ZEILEN"
    )
    parser.add_argument("--max-bytes", type=int)
    parser.add_argument("--max-zeilen", type=int)
    args = parser.parse_args(argv)
    if args.self_check:
        fehler = RessourcenLimits.selbstcheck()
        if fehler:
            for eintrag in fehler:
                print(f"SELFCHECK_FAIL {eintrag}")
            return 1
        print("SELFCHECK_PASS mechanisme=getestet reale_nutzung=NICHT_GEPRUEFT")
        return 0
    if args.text:
        if not args.max_bytes and not args.max_zeilen:
            print("FEHLER: --max-bytes oder --max-zeilen noetig")
            return 2
        limits = RessourcenLimits(
            max_bytes=args.max_bytes, max_zeilen=args.max_zeilen
        )
        try:
            _, messung = limits.lies_begrenzt(args.text)
        except RessourcenLimitsError as fehler:
            print(f"NICHT_GEPRUEFT {fehler.kennzeichen} {fehler.detail}")
            return 1
        print("PASS " + " ".join(f"{k}={v}" for k, v in messung.items()))
        return 0
    return 2


if __name__ == "__main__":
    sys.exit(main())
