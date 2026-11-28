"""
V91-SYSTEM-HEADER (AGATHON-SEALED v2.4)
---------------------------------------------------------------------
STATUS: ACTIVE | VERIFICATION: REQUIRED (CLAIM != EVIDENCE)
AXIOM: Schöpfung dient dem Erhalt, der Regeneration und der Zukunft.
---------------------------------------------------------------------
Fremdbeitrag-Audit: Konsistenz- und Vollstaendigkeits-Hinweise fuer
TEXT-Beitraege (z. B. andere KI-Agenten), aufgenommen aus einem
Fremd-Entwurf 28.11.2026 (siehe docs/V91-FREMDBEITRAG-AUDIT-PRUEFER.md).

Was dieses Werkzeug leistet (HINWEISE, keine Beweise):
- ANKUENDIGUNGS-LUECKE: Text kuendigt Code/Werkzeug an, ohne einen
  Codeblock zu enthalten (Heuristik ueber Markerwoerter).
- TABELLEN-ZEILEN-RECHNUNG: In Markdown-Tabellen MIT erkannter
  Konvention (Spalten Ausgang/Start/Alt + Veraenderung/Delta + Neu/
  Ende) wird je Datenzeile nachgerechnet, ob Ausgang + Veraenderung
  = Neu aufgeht (deutsche und englische Zahlenformate).

Was bewusst KORRIGIERT wurde gegenueber dem Fremd-Entwurf (offengelegt):
- Der Entwurf war NICHT LAUFFAEHIG (`from _future_ import annotations`,
  `if _name_ == "_main_"`); hier korrekt als `__future__`/`__name__`.
- Der Entwurf deutete JEDE Tabellenzeile mit >= 4 Zellen blind als
  "Start + Delta = Neu" (Spaltenposition 2/3/4) und haette dadurch
  False Positives auf beliebigen Zahlentabellen erzeugt (z. B. Gini/
  Governance/Stress-Reihen). Hier: Zeilen werden NUR gerechnet, wenn
  der Tabellen-Header die Konvention explizit nennt; ohne passenden
  Header gibt es KEINEN Fund (Schweigen != Fehler, HEURISTIK !=
  BEWEIS).
- Einheitenblinde Toleranz: Der Entwurf nutzte fix 0.05 absolut.
  Hier: Toleranz = max(0.05 absolut, 0.5 % relativ), dokumentiert als
  Rundungs-Heuristik (RUNDUNG != FEHLER).

Vertrag (fail-closed, REUSE des Scan-Musters wie secret_scan.py):
- Exit 0 = keine Hinweis-Funde; Exit 1 = Hinweis-Funde (Liste auf
  stdout); Exit 2 = Eingabefehler (Datei fehlt, nicht lesbar, leer).
- KEINE zweite Scan-Engine-Welt: Funde werden gemeldet, niemals
  geloescht oder versteckt; --self-check fuer synthetische Fixtures.
- KEIN Netz, kein Daemon, kein Schreibzugriff: das Werkzeug liest
  genau EINE Textdatei und schreibt nichts (SYNTHETISCH != MESSUNG;
  LINT != WAHRHEIT).

Ehrliche Grenzen (bewusst, keine Luecken):
- HINWEIS != BEWEIS: Jeder Fund ist ein Pruef-HINWEIS fuer den
  Steward-Blick, KEINE automatische Verurteilung des Beitrags.
- SCAN != GUARANTEE: nur die bekannten Muster werden geprueft; ein
  PASS ist KEIN Qualitaetsnachweis.
- Spaltensummen-Checks (z. B. Verteilungs-Summe gegen Abzug) und die
  revisionssichere Fortschreibung der Pruefergebnisse in einen
  Ledger bleiben OFFEN (Fremd-Entwurf wollte beides sofort koppeln;
  V91 dokumentiert Pruefergebnisse in Steward-Laufen in PRs und
  Aenderungslog, bis der Koppel-Baustein einzeln geprueft ist).
- Der fremde Haushalts-Zahlenkontext (150,9 Mrd.) ist NICHT beige-
  bracht; alle damit gerechneten Beispiele sind SYNTHETISCH und
  NICHT_GEPRUEFT (BEHAUPTET != BELEGT).
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional

EXIT_OK = 0
EXIT_FINDINGS = 1
EXIT_INPUT_ERROR = 2

# Markerwoerter fuer eine Code-/Werkzeug-Ankuendigung (Heuristik).
# Korrektur gegenueber dem Fremd-Entwurf: zusammengesetzte Woerter
# (z. B. "Pruefwerkzeug") muessen matchen; Einzelformen allein taten es
# nicht. HEURISTIK != BEWEIS.
ANKUENDIGUNG_PATTERN = re.compile(
    r"\b(?:hier ist(?: ein| ein echtes)?|im folgenden|bereitgestellt?:)"
    r"[^.!?\n]{0,120}\b(?:code|skripts?|werkzeuge?|pruef\w*|tools?)\b",
    re.IGNORECASE,
)
# Tabellen-Konvention: Ausgang + Veraenderung + Neu (Header, je Spalte).
START_HEADER = re.compile(r"^(ausgang|start|alt(?:er)?|bestand|alter wert)\b", re.IGNORECASE)
DELTA_HEADER = re.compile(r"^(?:(?:veraenderung|veranderung|delta|differenz)\b|\+/-)", re.IGNORECASE)
NEU_HEADER = re.compile(r"^(neu(?:er wert)?|ende|ergebnis|summe)\b", re.IGNORECASE)

ABS_TOLERANZ = 0.05
REL_TOLERANZ_ANTEIL = 0.005


def parse_german_number(raw: str) -> Optional[float]:
    """Deutsche/englische Zahlentexte parsen; None wenn keine Zahl."""
    cleaned = re.sub(r"[^\d,.\-+]", "", raw)
    if not cleaned or not any(ch.isdigit() for ch in cleaned):
        return None
    if "," in cleaned and "." in cleaned:
        cleaned = cleaned.replace(".", "").replace(",", ".")
    elif "," in cleaned:
        cleaned = cleaned.replace(",", ".")
    try:
        return float(cleaned)
    except ValueError:
        return None


def _toleranz_ok(erwartet: float, gegeben: float) -> bool:
    toleranz = max(ABS_TOLERANZ, abs(erwartet) * REL_TOLERANZ_ANTEIL)
    return abs(erwartet - gegeben) <= toleranz


def find_ankuendigungsluecken(text: str) -> List[str]:
    """Hinweis, wenn Code/Werkzeug angekuendigt wird, aber kein Codeblock da ist."""
    funde: List[str] = []
    if ANKUENDIGUNG_PATTERN.search(text) and "```" not in text:
        funde.append(
            "[ANKUENDIGUNGS-LUECKE] Text kuendigt Code/Werkzeug an, "
            "enthaelt aber keinen Codeblock (HINWEIS != BEWEIS)."
        )
    return funde


def _tabellen_bloecke(text: str) -> List[List[str]]:
    """Aufeinanderfolgende |-Zeilen als Tabellenbloecke sammeln."""
    bloecke: List[List[str]] = []
    aktuell: List[str] = []
    for zeile in text.splitlines():
        if zeile.strip().startswith("|"):
            aktuell.append(zeile.strip())
        else:
            if aktuell:
                bloecke.append(aktuell)
                aktuell = []
    if aktuell:
        bloecke.append(aktuell)
    return bloecke


def _spalten(zeile: str) -> List[str]:
    return [zelle.strip() for zelle in zeile.strip().strip("|").split("|")]


def _ist_trennlinie(zellen: List[str]) -> bool:
    return len(zellen) > 0 and all(set(z) <= {"-", ":", " "} for z in zellen)


def find_tabellen_rechenluecken(text: str) -> List[str]:
    """Zeilenrechnung NUR bei erkannter Header-Konvention.

    Ohne passenden Header wird die Tabelle NICHT gerechnet: Eine blind
    positionsbasierte Pruefung (Fremd-Entwurf) haette auf beliebigen
    Zahlentabellen False Positives erzeugt. Schweigen != Fehler.
    """
    funde: List[str] = []
    for block in _tabellen_bloecke(text):
        if len(block) < 2:
            continue
        kopf = _spalten(block[0])
        if _ist_trennlinie(kopf):
            continue
        indizes = None
        for offset in range(len(kopf) - 2):
            if (
                START_HEADER.match(kopf[offset])
                and DELTA_HEADER.match(kopf[offset + 1])
                and NEU_HEADER.match(kopf[offset + 2])
            ):
                indizes = (offset, offset + 1, offset + 2)
                break
        if indizes is None:
            continue
        i_start, i_delta, i_neu = indizes
        for nummer, zeile in enumerate(block[1:], start=2):
            zellen = _spalten(zeile)
            if _ist_trennlinie(zellen) or len(zellen) <= i_neu:
                continue
            start = parse_german_number(zellen[i_start])
            delta = parse_german_number(zellen[i_delta])
            neu = parse_german_number(zellen[i_neu])
            if start is None or delta is None or neu is None:
                continue
            erwartet = round(start + delta, 4)
            if not _toleranz_ok(erwartet, neu):
                funde.append(
                    f"[RECHEN-HINWEIS] Tabelle, Zeile {nummer}: "
                    f"{start} + ({delta}) = {erwartet}, angegeben ist {neu} "
                    f"(RUNDUNG != FEHLER, HINWEIS != BEWEIS)."
                )
    return funde


def audit_text(text: str) -> Dict[str, Any]:
    """Alle Hinweis-Funde eines Textes sammeln (fail-closed bei Eingabefehlern)."""
    if not isinstance(text, str) or not text.strip():
        raise ValueError("audit_text: text must be a non-empty string (fail-closed)")
    funde = find_ankuendigungsluecken(text) + find_tabellen_rechenluecken(text)
    return {
        "befunde": funde,
        "anzahl": len(funde),
        "urteil": "PASS" if not funde else "HINWEISE",
        "grenze": "HINWEIS != BEWEIS, SCAN != GARANTIE",
    }


def _self_check() -> int:
    """Synthetischer Selbsttest (SYNTHETISCH != MESSUNG)."""
    lueckentext = (
        "Hier ist ein echtes Pruefwerkzeug fuer KI-Antworten.\n"
        "| Position | Ausgang | Veraenderung | Neu |\n"
        "|---|---|---|---|\n"
        "| Energie | 10,0 | +3,0 | 14,0 |\n"
    )
    sauber = (
        "Text ohne Ankuendigung.\n"
        "| Staat | Gini | Governance | Stress |\n"
        "|---|---|---|---|\n"
        "| Beispiel | 0.60 | 8.0 | 0.88 |\n"
    )
    ergebnis = {
        "luecke_gefunden": len(audit_text(lueckentext)["befunde"]) == 2,
        "sauber_pass": audit_text(sauber)["anzahl"] == 0,
        "grenze": "HINWEIS != BEWEIS",
    }
    ok = ergebnis["luecke_gefunden"] and ergebnis["sauber_pass"]
    print(json.dumps({"self_check": "PASS" if ok else "FEHLER", **ergebnis}, indent=2))
    return EXIT_OK if ok else EXIT_FINDINGS


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(
        description="V91 Fremdbeitrag-Audit: Hinweise auf Ankuendigungs- und Rechenluecken in Texten (REAL > TEXT)"
    )
    parser.add_argument("datei", nargs="?", type=Path, help="Pfad zur Text-/Markdown-Datei")
    parser.add_argument("--self-check", action="store_true", help="synthetischer Selbsttest (SYNTHETISCH != MESSUNG)")
    args = parser.parse_args(argv)
    if args.self_check:
        return _self_check()
    if args.datei is None:
        print("Nutzung: controller/fremdbeitrag_audit.py DATEI | --self-check", file=sys.stderr)
        return EXIT_INPUT_ERROR
    if not args.datei.is_file():
        print(f"Eingabefehler: Datei nicht gefunden: {args.datei}", file=sys.stderr)
        return EXIT_INPUT_ERROR
    try:
        text = args.datei.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as exc:
        print(f"Eingabefehler: {exc}", file=sys.stderr)
        return EXIT_INPUT_ERROR
    try:
        ergebnis = audit_text(text)
    except ValueError as exc:
        print(f"Eingabefehler: {exc}", file=sys.stderr)
        return EXIT_INPUT_ERROR
    if ergebnis["anzahl"] == 0:
        print("PASS: Keine Ankuendigungs- oder Rechen-Hinweise gefunden (SCAN != GARANTIE).")
        return EXIT_OK
    print(f"HINWEISE ({ergebnis['anzahl']} Befunde, HINWEIS != BEWEIS):")
    for befund in ergebnis["befunde"]:
        print(f" - {befund}")
    return EXIT_FINDINGS


if __name__ == "__main__":
    raise SystemExit(main())
