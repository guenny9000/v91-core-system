#!/usr/bin/env python3
"""
V91-SYSTEM-HEADER (AGATHON-SEALED v2.4)
---------------------------------------------------------------------
STATUS: ACTIVE | VERIFICATION: REQUIRED (CLAIM != EVIDENCE)
AXIOM: Schöpfung dient dem Erhalt, der Regeneration und der Zukunft.
---------------------------------------------------------------------
Interessenkonflikt-Register (Issue #276 Punkt 4: Abuse and
influence transparency; Betreiber-Prioritaet Weltlage/Lobbyismus
02.12.2026): EIN schlichter, stdlib-only, NUR-LESENDER Baustein,
um Interessenkonflikte, Mandate, Beteiligungen und
Auftragsbeziehungen aus OEFFENTLICHEN Quellen sachlich zu
dokumentieren. Kein Netz, kein Subprocess, keine Bewertung.

Vertrag (fail-closed):
- Jeder Eintrag braucht zwingend akteur, rollen (>= 1),
  beschreibung, quelle_url, quelle_titel und quelle_datum
  (ISO-8601). Fehlt etwas: InteressenkonfliktError, KEIN
  stiller Teil-Eintrag (DOKUMENTIERT != BEWIESEN).
- pruefstatus ist nur BELEGT_FREMDQUELLE (Quelle vorhanden und
  geprueft geliefert am quelle_datum) oder NICHT_GEPRUEFT.
  BELEGT_FREMDQUELLE ist NIE ein Schuldspruch: FREMDQUELLE
  != EIGENE MESSUNG, BELEG != BEWERTUNG, BESCHREIBUNG !=
  ANKLAGE.
- Anklagende/strafende Wortwahl (verbotene Phrase) wird
  ABGELEHNT, nicht bereinigt (KEINE_STUMME_KORREKTUR).
  Der Register Eintrag beschreibt, es verurteilt nicht.
- KEINE Bewertung, KEINE Score, KEINE automatische Massnahme.
  REGEL_EXISTENZ != REGEL_EINHALTUNG, REGISTRIERT !=
  GEPRUEFT_GEHALTEN.
- Duplikate (gleicher akteur + quelle_url) werden ABGELEHNT, beim
  Laden ueber den GESAMTEN Bestand, nicht nur benachbarte Zeilen
  (Lade-Haertung 04.12.2026; NO_DUPLICATE_SYSTEMS).
- --check PFAD laedt EINE Register-Datei NUR LESSEND und prueft
  sie: fehlende Datei oder Regelverstoss = exit 1, kein Ersatzwert
  (SCRIPTED != BETRIEB, keine Aenderung an der Datei).
- Serialisierung ist JSON, verlustfrei, datum-stabil.

REUSE statt Neubau (NO_DUPLICATE_SYSTEMS): structure_review.py
bleibt der Validator fuer Struktur-Lagebilder; gemeinwohl_check
bleibt Bewertungswerk. Dieses Register ist NUR die maschinenpruefbare
Konflikt-Dokumentation (FREMD-ENTWURF-ANREGUNG aus #276 Punkt 4).

Grenzen: REGISTER != STRAFVERFOLGUNG, DOKUMENTIERT != VERIFIZIERT,
WIRKUNG AUSSEN != REGISTRIEREN INNEN. Reale Eingriffe und
Konsequenzen bleiben Betreiber-/Gesellschaftsentscheide.
"""
from __future__ import annotations

import datetime as _dt
import json
import pathlib

SCHEMA_VERSION = "v91.interessenkonflikt_register.1"

# Verbotene anklagende Wortfragmente: BESCHREIBUNG != ANKLAGE.
# Zurueckweisung bleibt generisch (Dauerregel 02.12.2026: eigene
# Sonden duerfen verbotene Begriffe nicht wortlautgemaess zitieren).
VERBOTENE_FRAGMENTE = (
    "verbrecher",
    "kriminell",
    "maffia",
    "gangster",
    "abschaum",
    "verrueckt",
    "Idiot",
)

ROLLEN = (
    "amt",
    "mandat",
    "anteil",
    "beratung",
    "auftrag",
    "spende",
    "vorstand",
    "lobby",
    "medieneigentum",
    "sonstige",
)


class InteressenkonfliktError(ValueError):
    """Fail-closed Fehler: Eintrag unzulaessig. Kein Ersatzwert."""


def _ist_iso_datum(wert: str) -> bool:
    try:
        _dt.date.fromisoformat(str(wert))
    except (TypeError, ValueError):
        return False
    return True


def eintrag_pruefen(eintrag: dict) -> "list[str]":
    """Liefert die Liste der Verstoesse. Leere Liste = zulaessig."""
    fehler: "list[str]" = []
    for feld in ("akteur", "beschreibung", "quelle_url", "quelle_titel"):
        if not isinstance(eintrag.get(feld), str) or not eintrag[feld].strip():
            fehler.append("feld_fehlt_oder_leer:%s" % feld)
    rollen = eintrag.get("rollen")
    if not isinstance(rollen, (list, tuple)) or not rollen:
        fehler.append("rollen_fehlen")
    elif any(not isinstance(r, str) or r not in ROLLEN for r in rollen):
        fehler.append("rolle_unbekannt")
    quelle_datum = eintrag.get("quelle_datum")
    if not isinstance(quelle_datum, str) or not _ist_iso_datum(quelle_datum):
        fehler.append("quelle_datum_kein_iso")
    if isinstance(eintrag.get("quelle_url"), str) and not (
        eintrag["quelle_url"].startswith("http://")
        or eintrag["quelle_url"].startswith("https://")
    ):
        fehler.append("quelle_url_kein_http")
    for feld, wert in eintrag.items():
        if isinstance(wert, str):
            lowered = wert.lower()
            for fragment in VERBOTENE_FRAGMENTE:
                if fragment.lower() in lowered:
                    fehler.append("anklagende_wortwahl:%s" % feld)
                    break
    if eintrag.get("pruefstatus") not in (None, "BELEGT_FREMDQUELLE", "NICHT_GEPRUEFT"):
        fehler.append("pruefstatus_unzulaessig")
    return fehler


def eintrag_eroeffnen(
    *,
    akteur: str,
    rollen: "list[str]",
    beschreibung: str,
    quelle_url: str,
    quelle_titel: str,
    quelle_datum: str,
    pruefstatus: "str | None" = None,
) -> dict:
    """EIN sachlicher Konflikt-Eintrag oder InteressenkonfliktError."""
    eintrag = {
        "schema": SCHEMA_VERSION,
        "akteur": akteur,
        "rollen": list(rollen),
        "beschreibung": beschreibung,
        "quelle_url": quelle_url,
        "quelle_titel": quelle_titel,
        "quelle_datum": quelle_datum,
        "pruefstatus": pruefstatus or "NICHT_GEPRUEFT",
    }
    fehler = eintrag_pruefen(eintrag)
    if fehler:
        raise InteressenkonfliktError(";".join(fehler))
    if not eintrag["beschreibung"].endswith("."):
        raise InteressenkonfliktError("beschreibung_kein_satz")
    return eintrag


class InteressenkonfliktRegister:
    """Nur-lesendes Register mit append-only Datei-Serialisierung."""

    def __init__(self, pfad: "pathlib.Path | None" = None):
        self.pfad = pathlib.Path(pfad) if pfad is not None else None
        self.eintraege: "list[dict]" = []
        if self.pfad is not None and self.pfad.exists():
            self.laden()

    # -- Serialisierung ------------------------------------------------
    def laden(self) -> None:
        text = self.pfad.read_text(encoding="utf-8")
        daten = json.loads(text)
        if daten.get("schema") != SCHEMA_VERSION:
            raise InteressenkonfliktError("schema_unbekannt")
        roh = daten.get("eintraege", [])
        if not isinstance(roh, list):
            raise InteressenkonfliktError("eintraege_keine_liste")
        gesehen: "set[tuple[str, str]]" = set()
        for eintrag in roh:
            fehler = eintrag_pruefen(eintrag)
            if fehler:
                raise InteressenkonfliktError(";".join(fehler))
            schluessel = (eintrag.get("akteur"), eintrag.get("quelle_url"))
            if schluessel in gesehen:
                raise InteressenkonfliktError("duplikat")
            gesehen.add(schluessel)
        self.eintraege = roh

    def speichern(self) -> None:
        if self.pfad is None:
            raise InteressenkonfliktError("kein_pfad")
        daten = {"schema": SCHEMA_VERSION, "eintraege": self.eintraege}
        self.pfad.write_text(
            json.dumps(daten, ensure_ascii=True, indent=2, sort_keys=False) + "\n",
            encoding="utf-8",
        )

    # -- Mutationen (nur Appends, keine stillen Reparaturen) -------------
    def aufnehmen(self, eintrag: dict) -> int:
        if eintrag_pruefen(eintrag):
            raise InteressenkonfliktError("eintrag_unzulaessig")
        if any(
            e.get("akteur") == eintrag.get("akteur")
            and e.get("quelle_url") == eintrag.get("quelle_url")
            for e in self.eintraege
        ):
            raise InteressenkonfliktError("duplikat")
        self.eintraege.append(dict(eintrag))
        return len(self.eintraege)

    # -- Auswertung (nur Zaehlen, keine Bewertung) -----------------------
    def zaehle_je_akteur(self) -> dict:
        ergebnis: dict = {}
        for e in self.eintraege:
            ergebnis[e["akteur"]] = ergebnis.get(e["akteur"], 0) + 1
        return ergebnis

    def zaehle_je_rolle(self) -> dict:
        ergebnis: dict = {r: 0 for r in ROLLEN}
        for e in self.eintraege:
            for r in e["rollen"]:
                ergebnis[r] = ergebnis.get(r, 0) + 1
        return ergebnis


def _self_check() -> int:
    """SYNTHETIC_TEST_DATA: Formkontraktion ohne Behauptung."""
    eintrag = eintrag_eroeffnen(
        akteur="SYNTHESE-BEHOERDE",
        rollen=["amt"],
        beschreibung="SYNTHESE: Postenverzeichnis als Formalbeispiel.",
        quelle_url="https://example.org/synthese",
        quelle_titel="SYNTHESEQUELLE",
        quelle_datum="2026-12-03",
    )
    register = InteressenkonfliktRegister()
    register.aufnehmen(eintrag)
    if register.zaehle_je_akteur() != {"SYNTHESE-BEHOERDE": 1}:
        return 1
    return 0


def main(argv: "list[str] | None" = None) -> int:
    import argparse

    parser = argparse.ArgumentParser(description="Interessenkonflikt-Register (nur lesend)")
    parser.add_argument("--self-check", action="store_true", help="SYNTHETIC_TEST_DATA")
    parser.add_argument(
        "--check",
        metavar="PFAD",
        help="Register-Datei laden und pruefen (nur lesend, keine Aenderung)",
    )
    args = parser.parse_args(argv)
    if args.self_check:
        return _self_check()
    if args.check:
        pfad = pathlib.Path(args.check)
        if not pfad.is_file():
            print("REGISTER_FEHLER: datei_fehlt")
            return 1
        try:
            register = InteressenkonfliktRegister(pfad)
        except (InteressenkonfliktError, OSError, ValueError) as fehler:
            print("REGISTER_FEHLER: %s" % fehler)
            return 1
        print(
            "REGISTER_OK eintraege=%d akteure=%d"
            % (len(register.eintraege), len(register.zaehle_je_akteur()))
        )
        return 0
    parser.print_help()
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
