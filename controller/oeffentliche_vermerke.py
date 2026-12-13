"""
V91-SYSTEM-HEADER (AGATHON-SEALED v2.4)
---------------------------------------------------------------------
STATUS: ACTIVE | VERIFICATION: REQUIRED (CLAIM != EVIDENCE)
AXIOM: Schöpfung dient dem Erhalt, der Regeneration und der Zukunft.
---------------------------------------------------------------------
Oeffentliche Vermerke (public claim register, ohne Schluesselverwaltung).

Zweck: Die Teile der V91-/MAX-BEST-Arbeit, die OHNE Schluesselverwaltung,
ohne Signaturen und ohne Secret-Store oeffentlich nutzbar sein sollen,
bekommen EINEN pruefbaren Ort. Je Vermerk: Kennung, Datum, Behauptung,
Status und - nur bei BELEGT - Quelle und Pruefung.

Design (bewusst schluessellos):
- Integritaet ueber die BESTEHENDE SHA-256-Hash-Kette aus
  controller/ledger.py (HashChainLedger/verify_chain, REUSE,
  NO_DUPLICATE_SYSTEMS). Es entsteht KEIN zweites Kettenformat.
- KEINE Schluesselverwaltung: keine Signaturen, kein Secret-Store,
  keine Zertifikate, keine Tokens. TAMPER-EVIDENT != AUTHENTISCH:
  die Kette erkennt Veraenderungen, sie beweist NICHT, WER geschrieben
  hat. Identitaet und Nichtabstreitbarkeit bleiben offen und sind
  ausdruecklich nicht Teil dieser Ausgabe.
- Schluessel-Assertion: Werte, die wie Zugangsdaten aussehen (Muster
  aus controller/secret_scan.py, REUSE von HIGH_SIGNAL_PATTERNS),
  werden fail-closed abgelehnt (SECRET_IM_VERMERK). Ein oeffentliches
  Register ist kein Ablageort fuer Geheimnisse.
- CLAIM != EVIDENCE, in der Datenschicht erzwungen: Status BELEGT ist
  NUR mit Quelle UND Pruefung speicherbar. Fehlt eines, wird der
  Vermerk verweigert; NICHT_GEPRUEFT bleibt erlaubt und ehrlich.
- Beschraenktes Schema: unbekannte Felder werden verweigert, naive
  Zeitstempel werden verweigert, doppelte Kennungen werden verweigert.

Ehrliche Grenzen:
- REGISTER != WAHRHEIT: ein Eintrag dokumentiert eine Behauptung und
  ihren Pruefstatus. Er ist kein Beweis fuer Wirkung nach aussen
  (WIRKUNG AUSSEN != REGISTRIEREN INNEN).
- OEFFENTLICH != UNVERAENDERLICH: wer Schreibzugriff auf die Datei hat,
  kann die ganze Kette neu schreiben. Ein externer Anker
  (veroeffentlichter Kopf-Hash) bleibt noetig fuer staerkere Garantien.
- Aufnahmezeit = Vermerk-Datum: es gibt bewusst KEINE Serveruhr und
  keinen Zeitdienst (REPRODUZIERBARKEIT > BEQUEMLICHKEIT).
- Kein Netzwerk, kein Daemon, keine Schluessel. SCRIPTED != RUNNING.
"""
from __future__ import annotations

import argparse
import datetime
import json
import pathlib
import re
import sys
from typing import Any, Dict, Iterable, List, Mapping, Optional

# Skript-Modus: controller/-Ordner aus sys.path nehmen, damit das
# Namespace-Paket 'controller' nicht von controller.py schattiert wird
# (#460-Schatten, Reparatur nach workload_norm.py-Muster), dann ROOT.
_HERE = pathlib.Path(__file__).resolve().parent
_ROOT = str(_HERE.parent)
if sys.path and pathlib.Path(sys.path[0]).resolve() == _HERE:
    sys.path.pop(0)
if _ROOT not in sys.path:
    sys.path.insert(0, _ROOT)

from controller.ledger import HashChainLedger, verify_chain  # noqa: E402
from controller.secret_scan import HIGH_SIGNAL_PATTERNS  # noqa: E402

BELEGT = "BELEGT"
NICHT_GEPRUEFT = "NICHT_GEPRUEFT"
NICHT_VERFUEGBAR = "NICHT_VERFUEGBAR"
STATUS_WERTE = frozenset({BELEGT, NICHT_GEPRUEFT, NICHT_VERFUEGBAR})

GEWINN_WERTE = frozenset({"NATUR", "RESSOURCE", "MENSCHHEIT", "UNBENANNT"})
GEWINN_STANDARD = "UNBENANNT"

PFLICHTFELDER = ("kennung", "datum", "behauptung", "status")
OPTIONALFELDER = ("quelle", "pruefung", "gewinn", "bereich")
ERLAUBTE_FELDER = frozenset(PFLICHTFELDER + OPTIONALFELDER)

KENNUNG_MUSTER = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{2,63}$")
MAX_TEXT = 500

HINWEISE = (
    "TAMPER-EVIDENT != AUTHENTISCH: die Kette erkennt Veraenderung, nicht den Autor",
    "KEINE Schluesselverwaltung: keine Signatur, kein Secret-Store, keine Tokens",
    "REGISTER != WAHRHEIT: BELEGT gilt fuer den dokumentierten Prueffall, nicht weltweit",
)


class VermerkFehler(ValueError):
    """Ein Vermerk ist nicht speicherbar (fail-closed, ohne Teilaufnahme)."""


def _text(wert: Any, feld: str, max_len: int = MAX_TEXT) -> str:
    if not isinstance(wert, str):
        raise VermerkFehler(f"{feld} muss Text sein")
    text = wert.strip()
    if not text:
        raise VermerkFehler(f"{feld} darf nicht leer sein")
    if len(text) > max_len:
        raise VermerkFehler(f"{feld} ist laenger als {max_len} Zeichen")
    return text


def _datum(wert: Any) -> str:
    if not isinstance(wert, str):
        raise VermerkFehler("datum muss ein ISO-8601-Text sein")
    try:
        geparst = datetime.datetime.fromisoformat(wert.strip())
    except ValueError as exc:
        raise VermerkFehler(f"datum ist kein ISO-8601: {wert}") from exc
    if geparst.tzinfo is None or geparst.tzinfo.utcoffset(geparst) is None:
        raise VermerkFehler("datum muss zeitzonenbewusst sein (naive Zeitstempel sind verweigert)")
    return geparst.isoformat()


def _kein_schluessel(werte: Iterable[str]) -> None:
    for wert in werte:
        for name, muster in HIGH_SIGNAL_PATTERNS:
            if muster.search(wert):
                raise VermerkFehler(f"SECRET_IM_VERMERK ({name}): Geheimnisse gehoeren nicht ins Register")


def normalisiere_vermerk(vermerk: Mapping[str, Any]) -> Dict[str, Any]:
    """EIN Vermerk in kanonischer Form - oder VermerkFehler, nie halb."""
    if not isinstance(vermerk, Mapping):
        raise VermerkFehler("Vermerk muss ein Mapping sein")
    unbekannt = sorted(set(vermerk) - ERLAUBTE_FELDER)
    if unbekannt:
        raise VermerkFehler(f"unbekannte Felder: {', '.join(unbekannt)}")

    kennung = _text(vermerk.get("kennung"), "kennung", 64)
    if not KENNUNG_MUSTER.match(kennung):
        raise VermerkFehler("kennung erlaubt nur A-Z a-z 0-9 . _ - (3 bis 64 Zeichen)")

    status = _text(vermerk.get("status"), "status", 32)
    if status not in STATUS_WERTE:
        raise VermerkFehler(f"status muss aus {sorted(STATUS_WERTE)} sein")

    kanonisch: Dict[str, Any] = {
        "kennung": kennung,
        "datum": _datum(vermerk.get("datum")),
        "behauptung": _text(vermerk.get("behauptung"), "behauptung"),
        "status": status,
    }
    for feld in ("quelle", "pruefung", "bereich"):
        wert = vermerk.get(feld)
        if wert is None:
            continue
        kanonisch[feld] = _text(wert, feld)

    gewinn = vermerk.get("gewinn", GEWINN_STANDARD)
    gewinn = _text(gewinn, "gewinn", 32).upper()
    if gewinn not in GEWINN_WERTE:
        raise VermerkFehler(f"gewinn muss aus {sorted(GEWINN_WERTE)} sein")
    kanonisch["gewinn"] = gewinn

    if status == BELEGT:
        fehlend = [feld for feld in ("quelle", "pruefung") if feld not in kanonisch]
        if fehlend:
            raise VermerkFehler(
                "BELEGT ohne " + " und ".join(fehlend) + ": CLAIM != EVIDENCE"
                " - nutze NICHT_GEPRUEFT, solange Quelle oder Pruefung fehlt"
            )

    _kein_schluessel([wert for wert in kanonisch.values() if isinstance(wert, str)])
    return kanonisch


def _lese_vermerke(pfad: str) -> List[Dict[str, Any]]:
    """Roh gelesene Payloads (nur bei gueltiger Kette sinnvoll auswertbar)."""
    datei = pathlib.Path(pfad)
    if not datei.exists():
        return []
    eintraege: List[Dict[str, Any]] = []
    with datei.open(encoding="utf-8") as fh:
        for zeile in fh:
            if not zeile.strip():
                continue
            eintraege.append(json.loads(zeile)["payload"])
    return eintraege


class OeffentlicheVermerke:
    """Oeffentliches Register auf der bestehenden Hash-Kette (kein eigenes Format)."""

    def __init__(self, pfad: str) -> None:
        if not isinstance(pfad, str) or not pfad.strip():
            raise VermerkFehler("pfad muss ein Dateipfad sein")
        self.pfad = pfad
        # HashChainLedger verifiziert die bestehende Kette beim Oeffnen
        # und verweigert bei Manipulation den Dienst (fail-closed, REUSE).
        self._ledger = HashChainLedger(pfad)

    @property
    def kopf(self) -> str:
        return self._ledger.head

    def kennungen(self) -> List[str]:
        return [payload.get("kennung") for payload in _lese_vermerke(self.pfad)]

    def anlegen(self, vermerk: Mapping[str, Any]) -> Dict[str, Any]:
        kanonisch = normalisiere_vermerk(vermerk)
        if kanonisch["kennung"] in self.kennungen():
            raise VermerkFehler(f"kennung bereits vergeben: {kanonisch['kennung']}")
        return self._ledger.append(kanonisch, kanonisch["datum"])

    def pruefen(self) -> Dict[str, Any]:
        """Kette UND Semantik je Zeile pruefen; nichts wird stillschweigend passend gemacht."""
        bericht = verify_chain(self.pfad)
        fehler: List[str] = list(bericht["errors"])
        zaehlung: Dict[str, int] = {}
        gewinne: Dict[str, int] = {}
        seen: Dict[str, int] = {}
        for nummer, payload in enumerate(_lese_vermerke(self.pfad), start=1):
            try:
                kanonisch = normalisiere_vermerk(payload)
            except VermerkFehler as exc:
                fehler.append(f"eintrag {nummer}: SCHEMA_VERLETZT ({exc})")
                continue
            kennung = kanonisch["kennung"]
            if kennung in seen:
                fehler.append(f"eintrag {nummer}: KENNUNG_DOPPELT ({kennung} auch in Eintrag {seen[kennung]})")
            seen[kennung] = nummer
            zaehlung[kanonisch["status"]] = zaehlung.get(kanonisch["status"], 0) + 1
            gewinne[kanonisch["gewinn"]] = gewinne.get(kanonisch["gewinn"], 0) + 1
        return {
            "datei": self.pfad,
            "vermerke": bericht["records_checked"],
            "kette_gueltig": bool(bericht["chain_valid"]),
            "kopf": self.kopf,
            "status_zaehlung": dict(sorted(zaehlung.items())),
            "gewinn_zaehlung": dict(sorted(gewinne.items())),
            "fehler": fehler,
            "gueltig": not fehler,
            "hinweise": list(HINWEISE),
        }

    def markdown(self) -> str:
        """Oeffentliche Sicht als Markdown-Tabelle (keine Zusatzbehauptung)."""
        zeilen = [
            "| Kennung | Datum | Status | Gewinn | Behauptung | Quelle |",
            "|---|---|---|---|---|---|",
        ]
        for payload in _lese_vermerke(self.pfad):
            try:
                v = normalisiere_vermerk(payload)
            except VermerkFehler:
                zeilen.append(
                    f"| {payload.get('kennung', '?')} | ? | SCHEMA_VERLETZT | - | - | - |"
                )
                continue
            behauptung = v["behauptung"].replace("|", "/")
            zeilen.append(
                "| {kennung} | {datum} | {status} | {gewinn} | {behauptung} | {quelle} |".format(
                    kennung=v["kennung"],
                    datum=v["datum"],
                    status=v["status"],
                    gewinn=v["gewinn"],
                    behauptung=behauptung,
                    quelle=v.get("quelle", "-"),
                )
            )
        return "\n".join(zeilen) + "\n"


def _self_check() -> int:
    import tempfile

    with tempfile.TemporaryDirectory() as tmp:
        pfad = str(pathlib.Path(tmp) / "vermerke.jsonl")
        register = OeffentlicheVermerke(pfad)
        register.anlegen(
            {
                "kennung": "self-check-belegt",
                "datum": "2026-12-13T12:00:00+00:00",
                "behauptung": "Selbsttest: BELEGT braucht Quelle und Pruefung",
                "status": BELEGT,
                "quelle": "fixture://self-check",
                "pruefung": "fixture-Pruefung, KEINE reale Messung",
            }
        )
        register.anlegen(
            {
                "kennung": "self-check-offen",
                "datum": "2026-12-13T12:01:00+00:00",
                "behauptung": "Selbsttest: offener Punkt bleibt NICHT_GEPRUEFT",
                "status": NICHT_GEPRUEFT,
            }
        )
        bericht = register.pruefen()
        verweigert = False
        try:
            register.anlegen(
                {
                    "kennung": "self-check-verweigert",
                    "datum": "2026-12-13T12:02:00+00:00",
                    "behauptung": "Selbsttest: BELEGT ohne Quelle muss scheitern",
                    "status": BELEGT,
                }
            )
        except VermerkFehler:
            verweigert = True
        ok = (
            bericht["gueltig"]
            and bericht["vermerke"] == 2
            and bericht["status_zaehlung"].get(BELEGT) == 1
            and verweigert
        )
        print(
            json.dumps(
                {
                    "self_check": "PASS" if ok else "FAIL",
                    "mechanismus": "Register + Hash-Kette + Schema fail-closed",
                    "reale_messreihe": NICHT_GEPRUEFT,
                    "bericht": bericht,
                },
                ensure_ascii=True,
            )
        )
        return 0 if ok else 1


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(
        description="Oeffentliche Vermerke: schluesselloses Behauptungs-/Nachweisregister"
    )
    parser.add_argument("--self-check", action="store_true", help="Fixture im Tempdir, keine realen Daten")
    unter = parser.add_subparsers(dest="befehl")

    p_anlegen = unter.add_parser("anlegen", help="einen Vermerk aufnehmen")
    p_anlegen.add_argument("pfad")
    p_anlegen.add_argument("--kennung", required=True)
    p_anlegen.add_argument("--datum", required=True)
    p_anlegen.add_argument("--behauptung", required=True)
    p_anlegen.add_argument("--status", required=True, choices=sorted(STATUS_WERTE))
    p_anlegen.add_argument("--quelle")
    p_anlegen.add_argument("--pruefung")
    p_anlegen.add_argument("--gewinn", choices=sorted(GEWINN_WERTE))
    p_anlegen.add_argument("--bereich")

    p_pruefen = unter.add_parser("pruefen", help="Kette und Schema pruefen")
    p_pruefen.add_argument("pfad")

    p_export = unter.add_parser("exportieren", help="oeffentliche Markdown-Sicht")
    p_export.add_argument("pfad")

    args = parser.parse_args(argv)
    if args.self_check:
        return _self_check()
    if not args.befehl:
        parser.error("Befehl fehlt (anlegen|pruefen|exportieren) oder --self-check")
    try:
        if args.befehl == "anlegen":
            vermerk = {
                "kennung": args.kennung,
                "datum": args.datum,
                "behauptung": args.behauptung,
                "status": args.status,
                "quelle": args.quelle,
                "pruefung": args.pruefung,
                "gewinn": args.gewinn,
                "bereich": args.bereich,
            }
            register = OeffentlicheVermerke(args.pfad)
            eintrag = register.anlegen({k: v for k, v in vermerk.items() if v is not None})
            print(json.dumps(eintrag, ensure_ascii=True, sort_keys=True))
            return 0
        if args.befehl == "pruefen":
            bericht = OeffentlicheVermerke(args.pfad).pruefen()
            print(json.dumps(bericht, ensure_ascii=True, indent=2, sort_keys=True))
            return 0 if bericht["gueltig"] else 1
        register = OeffentlicheVermerke(args.pfad)
        sys.stdout.write(register.markdown())
        return 0
    except (VermerkFehler, ValueError, OSError) as exc:
        print(json.dumps({"error": str(exc)}, ensure_ascii=True))
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
