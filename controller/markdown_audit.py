"""
V91-SYSTEM-HEADER (AGATHON-SEALED v2.4)
---------------------------------------------------------------------
STATUS: ACTIVE | VERIFICATION: REQUIRED (CLAIM != EVIDENCE)
AXIOM: Schöpfung dient dem Erhalt, der Regeneration und der Zukunft.
---------------------------------------------------------------------
Fremdbericht-Markdown-Audit: deckt Behauptungs- vs. Beleg-Luecken in
Markdown-Texten (z. B. Ausgaben anderer Modelle) als BEFUNDE auf.
Ursprung: Betreiber-Relay eines Fremd-Entwurfs (28.11.2026), am
Bestand nachgemessen und als tragfaehiger Kern umgebaut.
HEURISTIK != WAHRHEIT: Findings sind Hinweise, keine Beweise;
UNKNOWN bleibt UNKNOWN; PASS != BELEG; LINT != WAHRHEIT.
stdlib-only, fail-closed, ohne Wirkung ueber den eigenen Rechner
hinaus. Richtlinie: docs/AXIOM_HEADER.md, docs/V91-MARKDOWN-AUDIT.md
"""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

# Explizite Ankundigungssignale fuer Code/Werkzeug. BEWUSST enger als
# im Fremd-Entwurf (dort loesten generische Woerter wie "bereitstellen"
# falsch-positive Befunde aus): verlangt wird ein Ankundigungsausdruck
# in Kombination mit einem Code-/Werkzeugbegriff im Nahbereich.
ANNOUNCE_RE = re.compile(
    r"(hier ist|hier kommt|anbei|im folgenden|unten findest)"
    r".{0,80}(code|skript|werkzeug|pruefer|prüfer|cli|tool)",
    re.IGNORECASE | re.DOTALL,
)

# Negations-Guard (28.11.2026): Ein Disclaimer ist KEINE Ankuendigung.
# Beiselfall docs/V91-REGIONAL-RESILIENCE-MONITOR.md Zeile 3 (#641-Lauf,
# False Positive des eigenen Werkzeugs): "Nichts hier ist [IMPLEMENTIERT]
# ... solange kein Code, keine Messdaten und keine verantwortlichen
# Stellen existieren." verneint die Ankuendigung explizit. Grenze:
# Eine Negation in einer NACHBARzeile bleibt ungeprueft offen.
NEGATION_RE = re.compile(
    r"nichts hier|solange kein|kein (?:echter |fertiger |laufender )?"
    r"(?:code|skript|werkzeug|pruefer|prüfer|cli|tool)"
    r"|nicht implementiert|keine ankuendigung",
    re.IGNORECASE,
)

SUM_LABELS = ("summe", "gesamt", "total", "sum")

DELTA_KOPF_TOKENS = ("veraenderung", "veranderung", "delta", "differenz",
                     "aenderung", "\u00e4nderung")
START_KOPF_EXAKT = ("ausgang", "start", "alt", "bestand")
NEU_KOPF_EXAKT = ("neu", "ende", "ergebnis", "neuwert")

# UNBELEGTE_ZAHL (Quellenpflicht-Check, 28.11.2026): Mrd./Mio.-Betrags-
# signale in EUR; Kontext gilt pro Zeile UND ueber die Kopfzeile des
# zugehoerigen Tabellenblocks (z. B. Jahreszahl oder Quellenspalte im
# Kopf). BEWUSST enger Signalbegriff als im Fremd-Entwurf: nur explizit
# EUR/Euro-markierte Mrd./Mio.-Betragszellen, keine nackten Zahlen.
BETRAG_RE = re.compile(
    r"\b\d+(?:[.,]\d+)?\s*(?:Mrd\.?|Mio\.?)\s*(?:EUR|Euro|€)",
    re.IGNORECASE,
)
QUELLEN_KONTEXT_RE = re.compile(
    r"(?:\b(?:19|20)\d{2}\b|haushalt|quelle|bericht|sipri|statista|budget|etat)",
    re.IGNORECASE,
)


def _kopfzelle_norm(cell: str) -> str:
    return cell.lower().strip().strip("*")


def _ist_start_kopf(cell: str) -> bool:
    c = _kopfzelle_norm(cell)
    return c in START_KOPF_EXAKT or re.fullmatch(r"\d{4}", c) is not None


def _ist_delta_kopf(cell: str) -> bool:
    c = _kopfzelle_norm(cell)
    return any(t in c for t in DELTA_KOPF_TOKENS)


def _ist_neu_kopf(cell: str) -> bool:
    c = _kopfzelle_norm(cell)
    return c in NEU_KOPF_EXAKT or re.fullmatch(r"\d{4}", c) is not None


def _delta_spalte(kopf: list) -> int | None:
    """Sucht die Delta-Spalte einer Kopfzeile (Konvention LAYOUT).

    Gilt als gerechnet: Kopf[j-1] start-artig (ausgang/start/alt/
    bestand oder Jahreszahl), Kopf[j] delta-artig (Veraenderung/
    Delta/Differenz/Aenderung), Kopf[j+1] neu-artig (neu/ende/
    ergebnis oder Jahreszahl). Ohne diese Konvention ist das
    Spaltenlayout UNBEKANNT und die Zeile bleibt NICHT GEPRUEFT
    (LAYOUT != ANNAHME; Schweigen != Fehler).
    """
    for j in range(1, len(kopf) - 1):
        if (_ist_delta_kopf(kopf[j]) and _ist_start_kopf(kopf[j - 1])
                and _ist_neu_kopf(kopf[j + 1])):
            return j
    return None



def parse_german_number(raw: str) -> float | None:
    """Deutsche Zahlenformate: Komma = Dezimal, Punkt = Tausender.

    '150,9' -> 150.9; '1.234,56' -> 1234.56; '15' -> 15.0.
    Nur-Punkt-Formate bleiben unveraendert ('1.234' -> 1.234,
    dokumentierte Annahme, kein Raten). Nicht-numeric -> None.
    """
    cleaned = re.sub(r"[^0-9,.\-+]", "", raw)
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


def _finding(rule: str, detail: str) -> dict:
    return {"rule": rule, "detail": detail}


def _split_row_cells(s: str) -> list:
    """Zellen-Split einer Tabellenzeile, der escapte Pipes respektiert.

    Markdown erlaubt '\\|' als literalen Pipe IN einer Zelle. Ein
    naives split('|') zerreisst solche Zellen und verschiebt alle
    Folge-Spalten (Fremd-Runde 3, 28.11.2026). Rand-Pipes erzeugen
    leere Randzellen und werden entfernt; '\\|' wird zurueck-
    substituiert.
    """
    cells = re.split(r"(?<!\\)\|", s)
    if cells and cells[0].strip() == "":
        cells = cells[1:]
    if cells and cells[-1].strip() == "":
        cells = cells[:-1]
    return [c.replace("\\|", "|").strip() for c in cells]


def _table_cell_rows(text: str) -> list:
    """Liefert Tabellen-Bloecke als Listen von (zeile_nr, cells).

    Zusammenhaengende |-Zeilen bilden einen Block; Trennlinien
    (nur '-', ':', Leerzeichen) werden uebersprungen, blockieren
    den Zusammenhang aber nicht.
    """
    raw_rows = []
    for no, line in enumerate(text.splitlines(), start=1):
        s = line.strip()
        if s.startswith("|") and s.endswith("|") and len(s) > 2:
            raw_rows.append((no, s))
    blocks: list = []
    for no, s in raw_rows:
        if blocks and no == blocks[-1][-1][0] + 1:
            blocks[-1].append((no, s))
        else:
            blocks.append([(no, s)])
    result = []
    for block in blocks:
        cells_rows = []
        for no, s in block:
            cells = _split_row_cells(s)
            if all(set(c) <= set("-: ") for c in cells):
                continue
            cells_rows.append((no, cells))
        if len(cells_rows) >= 2:
            result.append(cells_rows)
    return result


def _effektive_toleranz(toleranz: float, relativ_anteil: float, expected: float) -> float:
    """Effektive Vergleichstoleranz: max(absolut, relativ * |expected|).

    RUNDUNG != FEHLER: Bei grossen Betraegen ist eine fixe absolute
    Toleranz strenger als jede Rundung der Eingabewerte und wuerde
    korrekt gerundete Tabellen als Rechenfehler melden (False Positive).
    Die relative Komponente (Standard 0.5 %) bleibt einheitenoffen und
    damit ehrlich: grosse Betrunden grosszuegiger, kleine exakt.
    HEURISTIK != WAHRHEIT.
    """
    return max(toleranz, relativ_anteil * abs(expected))


def audit_text(text: str, toleranz: float = 0.05, relativ_anteil: float = 0.0005) -> list:
    """Prueft Markdown-Text, liefert Liste von BEFUND-Dicts.

    Regeln (HEURISTIK != WAHRHEIT, FINDING != BEWEIS):
      CODE_ANGEKUENDIGT_OHNE_BLOCK - Text kuendigt Code/Werkzeug an,
        enthaelt aber keinen Codeblock (```).
      ZEILEN_RECHENFEHLER - Tabellenzeile, deren KOPFZEILE die
        Konvention Ausgang/Delta/Neu nennt (start-artig | delta-artig
        | neu-artig; Jahreszahlen gelten als start-/neu-artig):
        Ausgang + Veraenderung != Endwert, positionrelativ zur
        Delta-Spalte. Tabellen ohne diese Kopfkonvention (Wachstums-,
        Marktanteils-, Multiplikations-Layout) sowie Prozentzellen
        bleiben NICHT GEPRUEFT (kein Befund, kein PASS); Summenzeilen
        werden ausgenommen.
      SUMMENZEILE_ABWICHUNG - Zeile mit Label Summe/Gesamt/Total
        weicht von der Summe der numerischen Werte derselben Spalte
        ab. Spalten mit nicht-numerischen Datenzellen bleiben
        NICHT GEPRUEFT (kein Befund, kein PASS).
      UMSCHICHTUNGSSUMME - Bei Misch-Tabellen (mind. ein Abzug UND
        mind. eine Erhoehung in der Delta-Spalte der Kopfkonvention)
        weicht die Delta-Summe von ~ 0 ab (Abzug nicht vollstaendig
        verteilt). Hinweischarakter, kein Beweis (HEURISTIK !=
        WAHRHEIT); reine Wachstums- oder Abbau-Tabellen bleiben
        NICHT GEPRUEFT.
      UNBELEGTE_ZAHL - Mrd./Mio.-EUR-Betragssignal ohne Jahr-/
        Haushalts-/Quellen-Kontext in derselben Zeile ODER im Kopf
        des zugehoerigen Tabellenblocks. Hinweis auf fehlende
        Belegpflicht-Erfuellung, kein Falschheitsbeweis.

    Kopfzeilen-Annahme: die ERSTE Datenzeile je Tabellenblock gilt
    als Kopfzeile (Markdown-Konvention: Kopf, Trennlinie, Daten) und
    wird weder gerechnet noch summiert. HEURISTIK != WAHRHEIT.

    toleranz < 0 oder relativ_anteil < 0 => ValueError (fail-closed,
    kein stillschweigendes Weichwerden der Pruefung).

    Relative Rundungstoleranz (ZUSATZ, 28.11.2026): Verglichen wird
    gegen max(toleranz, relativ_anteil * |erwarteter Wert|), Standard
    relativ_anteil = 0.005 (0.5 %). Grund: fix 0.05 absolut ist bei
    grossen Betraegen einheitenblind strenger als jede Rundung der
    Eingabewerte (RUNDUNG != FEHLER); relativ_anteil = 0 stellt das
    alte Verhalten exakt wieder her.
    """
    if toleranz < 0:
        raise ValueError("toleranz muss >= 0 sein")
    if relativ_anteil < 0:
        raise ValueError("relativ_anteil muss >= 0 sein")
    findings: list = []

    # 1. Ankundigung von Code/Werkzeug ohne tatsaechlichen Codeblock.
    # Negations-Guard: Ein Match auf einer Zeile, die die Ankuendigung
    # explizit verneint (Disclaimer), bleibt NICHT GEPRUEFT
    # (Schweigen != Fehler, BEHAUPTET != BELEGT, aber Verneintes !=
    # Behauptet). Befund nennt die Zeilennummer (Nachpruefbarkeit).
    if "```" not in text:
        zeilen = text.splitlines()
        for m in ANNOUNCE_RE.finditer(text):
            zeile_nr = text.count("\n", 0, m.start())
            zeile = zeilen[zeile_nr] if zeile_nr < len(zeilen) else ""
            if NEGATION_RE.search(zeile) or NEGATION_RE.search(m.group(0)):
                continue
            findings.append(_finding(
                "CODE_ANGEKUENDIGT_OHNE_BLOCK",
                "Zeile %d kuendigt Code/Werkzeug an, aber kein Codeblock "
                "im Text." % (zeile_nr + 1),
            ))
            break

    # 2. Zeilen-Rechenpruefung (Ausgang + Delta = Neu), positionrelativ
    # zur Delta-Spalte der KOPFZEILE (LAYOUT-Praezisierung 28.11.2026).
    # Kopfzeile (erste Zeile je Block) liefert die Konvention und wird
    # nicht gerechnet. Ohne erkennbare Ausgang/Delta/Neu-Konvention
    # (z. B. Wachstums-, Marktanteils- oder Multiplikations-Layout)
    # bleibt die Zeile NICHT GEPRUEFT: positionsblindes Rechnen ueber
    # zwei beliebige Nachbarspalten erzeugt False Positives
    # (LAYOUT != ANNAHME; Schweigen != Fehler). Prozentzellen werden
    # nicht addiert: ein prozentuales Delta (+12,3%) ist keine
    # absolute Veraenderung (PROZENT != ABSOLUT).
    for cells_rows in _table_cell_rows(text):
        delta_idx = _delta_spalte(cells_rows[0][1])
        if delta_idx is None:
            continue
        deltas: list = []
        for no, cells in cells_rows[1:]:
            if len(cells) <= delta_idx + 1:
                continue
            if cells[0].lower().rstrip(":").lstrip("*") in SUM_LABELS:
                continue
            raw = (cells[delta_idx - 1], cells[delta_idx],
                   cells[delta_idx + 1])
            if any("%" in c for c in raw):
                continue
            nums = [parse_german_number(c) for c in raw]
            if not all(n is not None for n in nums):
                continue
            start, delta, end = nums  # type: ignore[misc]
            deltas.append(delta)
            expected = round(start + delta, 2)
            if abs(expected - end) > _effektive_toleranz(toleranz, relativ_anteil, expected):
                findings.append(_finding(
                    "ZEILEN_RECHENFEHLER",
                    "Tabellenzeile %d '%s': %s + (%s) = %s, angegeben %s"
                    % (no, cells[0], start, delta, expected, end),
                ))
        # UMSCHICHTUNGSSUMME (28.11.2026): Bei Misch-Tabellen (mind.
        # ein Abzug UND mind. eine Erhoehung in der Delta-Spalte) ist
        # die erwartete Konvention 'Abzug wird vollstaendig verteilt',
        # d. h. Delta-Summe ~ 0. Betreiber-Beiselfall 150,9:
        # -15,1 + 5 + 4 + 3 + 2 = -1,1 (Luecke, kein Rundungsfehler).
        # Reine Wachstums- oder reine Abbau-Tabellen (alle Deltas gleiche
        # Richtung) bleiben NICHT GEPRUEFT (LAYOUT != ANNAHME).
        if (len(deltas) >= 2
                and any(d < 0 for d in deltas)
                and any(d > 0 for d in deltas)):
            summe = round(sum(deltas), 2)
            if abs(summe) > _effektive_toleranz(toleranz, relativ_anteil, 0.0):
                findings.append(_finding(
                    "UMSCHICHTUNGSSUMME",
                    "Delta-Summe = %s (bei vollstaendiger Umschichtung "
                    "erwartet ~ 0; Hinweis, kein Beweis; Einzelwerte: %s)"
                    % (summe, deltas),
                ))

    # 3. Summenzeilen-Spaltenpruefung (unabhaengig von der Kopf-
    # konvention; Kopfzeile wird nicht summiert, Markdown-Konvention).
    for cells_rows in _table_cell_rows(text):
        for sum_no, cells in cells_rows[1:]:
            if cells[0].lower().rstrip(":").lstrip("*") not in SUM_LABELS:
                continue
            for col in range(1, len(cells)):
                total = parse_german_number(cells[col])
                if total is None:
                    continue
                values = []
                unklar = False
                for other_no, other in cells_rows[1:]:
                    if other_no == sum_no or col >= len(other):
                        continue
                    v = parse_german_number(other[col])
                    if v is None:
                        unklar = True
                        break
                    values.append(v)
                if unklar or not values:
                    continue
                expected = round(sum(values), 2)
                if abs(expected - total) > _effektive_toleranz(toleranz, relativ_anteil, expected):
                    findings.append(_finding(
                        "SUMMENZEILE_ABWICHUNG",
                        "Tabellenzeile %d Spalte %d: Summe der Werte = %s, "
                        "angegeben %s" % (sum_no, col, expected, total),
                    ))

    # 4. Quellenpflicht-Check fuer Mrd./Mio.-EUR-Betragszellen
    # (UNBELEGTE_ZAHL, 28.11.2026): Ein Betragssignal ohne Jahr-/
    # Haushalts-/Quellen-Kontext in derselben Zeile ODER in der
    # Kopfzeile des zugehoerigen Tabellenblocks ist ein BEFUND-
    # Hinweis (HEURISTIK != WAHRHEIT: Kontext in einer NACHBARN Zeile
    # wird nicht angerechnet; Schweigen != Beleg, aber auch
    # Befund != Beweis der Unwahrheit).
    kopf_je_zeile: dict = {}
    for cells_rows in _table_cell_rows(text):
        kopf_text = " | ".join(cells_rows[0][1])
        for no, _cells in cells_rows:
            kopf_je_zeile[no] = kopf_text
    for no, line in enumerate(text.splitlines(), start=1):
        if not BETRAG_RE.search(line):
            continue
        kontext = line + "\n" + kopf_je_zeile.get(no, "")
        if not QUELLEN_KONTEXT_RE.search(kontext):
            findings.append(_finding(
                "UNBELEGTE_ZAHL",
                "Zeile %d: Mrd./Mio.-EUR-Betrag ohne Jahr-/Haushalts-/"
                "Quellenbezug in Zeile oder Tabellenkopf: '%s'"
                % (no, line.strip()[:120]),
            ))
    return findings


def _drucke_befunde(findings: list) -> None:
    for f in findings:
        print("  - %s: %s" % (f["rule"], f["detail"]))


def main(argv: list | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Fremdbericht-Markdown-Audit "
        "(Behauptungs- vs. Beleg-Luecken; HEURISTIK != WAHRHEIT)"
    )
    parser.add_argument(
        "datei", type=Path, nargs="?", default=None,
        help="Pfad zur Markdown-Datei (oder --check-dir statt Einzeldatei)",
    )
    parser.add_argument(
        "--toleranz", type=float, default=0.05,
        help="Zulaessige absolute Abweichung (>= 0, Standard 0.05)",
    )
    parser.add_argument(
        "--toleranz-relativ", type=float, default=0.0005,
        help="Relativer Rundungsanteil (>= 0, Standard 0.005; "
        "effektiv max(absolut, relativ * |erwartet|); 0 = nur absolut)",
    )
    parser.add_argument(
        "--check-dir", type=Path, default=None,
        help="Prueft stattdessen rekursiv alle *.md eines Ordners "
        "(Befunde je Datei; deterministisch sortiert)",
    )
    args = parser.parse_args(argv)

    if args.toleranz < 0 or args.toleranz_relativ < 0:
        print("INPUT_ERROR: toleranz und toleranz-relativ muessen >= 0 sein")
        return 2
    if args.check_dir is not None and args.datei is not None:
        print("INPUT_ERROR: entweder datei ODER --check-dir, nicht beides")
        return 2
    if args.check_dir is None and args.datei is None:
        print("INPUT_ERROR: bitte eine Datei oder --check-dir angeben")
        return 2

    if args.check_dir is not None:
        if not args.check_dir.is_dir():
            print("INPUT_ERROR: Ordner nicht gefunden: %s" % args.check_dir)
            return 2
        dateien = sorted(args.check_dir.rglob("*.md"))
        if not dateien:
            print("INPUT_ERROR: keine .md-Dateien in: %s" % args.check_dir)
            return 2
        gesamt = 0
        lesefehler = 0
        for datei in dateien:
            try:
                text = datei.read_text(encoding="utf-8")
            except (OSError, UnicodeDecodeError):
                print("INPUT_ERROR: Datei nicht lesbar: %s" % datei)
                lesefehler += 1
                continue
            befunde = audit_text(
                text, toleranz=args.toleranz,
                relativ_anteil=args.toleranz_relativ,
            )
            gesamt += len(befunde)
            if befunde:
                print("FAIL %s: %d Befunde" % (datei, len(befunde)))
                _drucke_befunde(befunde)
            else:
                print("PASS %s: 0 Befunde (UNKNOWN != PASS)" % datei)
        if lesefehler:
            print("CHECK-DIR: %d Dateien, %d Befunde, %d Lesefehler"
                  % (len(dateien), gesamt, lesefehler))
            return 2
        print("CHECK-DIR: %d Dateien, %d Befunde; nicht gepruefte "
              "Bereiche bleiben UNKNOWN (HEURISTIK != WAHRHEIT, "
              "PASS != BELEG, UNKNOWN != PASS)"
              % (len(dateien), gesamt))
        return 1 if gesamt else 0

    assert args.datei is not None
    if not args.datei.is_file():
        print("INPUT_ERROR: Datei nicht gefunden: %s" % args.datei)
        return 2
    try:
        text = args.datei.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        print("INPUT_ERROR: Datei nicht lesbar: %s" % args.datei)
        return 2

    findings = audit_text(
        text, toleranz=args.toleranz, relativ_anteil=args.toleranz_relativ
    )
    if not findings:
        print("PASS: 0 Befunde; nicht gepruefte Bereiche bleiben "
              "UNKNOWN (HEURISTIK != WAHRHEIT, PASS != BELEG, "
              "UNKNOWN != PASS)")
        return 0
    print("FAIL: %d Befunde" % len(findings))
    _drucke_befunde(findings)
    return 1


if __name__ == "__main__":
    sys.exit(main())
