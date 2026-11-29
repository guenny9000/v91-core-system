"""
V91-SYSTEM-HEADER (AGATHON-SEALED v2.4)
---------------------------------------------------------------------
STATUS: ACTIVE | VERIFICATION: REQUIRED (CLAIM != EVIDENCE)
AXIOM: Schöpfung dient dem Erhalt, der Regeneration und der Zukunft.
---------------------------------------------------------------------
MAX-BEST-Vorlauf: Purge-Audit-Inventur (Betreiber-Direktive 29.11.2026
plus Genauigkeits-Korrektur Issues #649/#650, gleicher Tag):
vor jedem Durchlauf MAX-BEST inkl. global Purge mit CO2-Ersparnis und
weiteren Ressourcen. 'Global' bedeutet hier ehrlich: ALLE
BETREIBER-EIGENEN Repos, NIE fremde Systeme (FREIGABE !=
BERECHTIGUNG Dritter).

Was das Modul TUT (nur messen und melden, nichts loeschen):
- IDENTICAL_CONTENT_CANDIDATE: Dateien mit identischem SHA-256
  innerhalb UND UEBER die gescannten Baeume hinweg (ab
  Mindestgroesse) sind KANDIDATEN, kein Redundanz-Nachweis.
  Identischer Inhalt allein beweist keine sichere Entbehrlichkeit
  (Issue #649): legitime Gruende sind getrennte Offline-/Deploy-Pakete,
  Fixtures/Testdaten/vendorte Inhalte, Lizenz-/Hinweisdateien,
  Backup-/Recovery-/Aufbewahrungskopien, absichtliche Redundanz
  fuer Verfuegbarkeit und Notfallbetrieb.
- OBERGRENZE LOGISCH: die Byte-Summe ist eine obere rechnerische
  Grenze ueber LOGISCHE Dateigroessen (st_size), keine Host- oder
  Datentrager-Ersparnis. Hardlinks, Deduplizierung, Sparse Files und
  Dateisystem-Kompression koennen bewirken, dass das Entfernen eines
  logischen Pfads gar keinen physischen Speicher freigibt.
  Physische Ersparnis bleibt NICHT_GEPRUEFT; nichts wird geloescht,
  also ist auch die realisierte Ersparnis NICHT_GEPRUEFT.
- GROSSDATEIEN (> 64 KiB) und LEERDATEIEN (0 B ohne .gitkeep/.keep)
  sind PRUEFHINWEISE (Triage-Signal), KEIN Nutzlosigkeitsnachweis
  und kein automatischer Abfall (Issue #649).
- CO2: NUR aus einer echten Messreihe (CSV timestamp,value,
  source_type, Baseline vs. Nach-Periode) mit explizitem
  Emissionsfaktor, ausgewertet mit controller/impact.py
  compute_impact [REUSE, KEINE zweite Impact-Logik]. OHNE Messreihe
  bleibt CO2 NICHT_GEPRUEFT: ungemessene CO2-Tonnen wurden vom
  Betreiber ausdruecklich als ungemessen verworfen und werden hier
  NIE erfunden oder geschaetzt (UNKNOWN != PASS,
  UNGEMESSEN != GESCHAETZT).

Was das Modul NICHT tut:
- Es loescht, verschiebt oder veraendert KEINE Datei. Unsichere
  Faelle bleiben UNKNOWN; niemals automatisch loeschen oder
  verschieben. Vor JEDES Loesch-Empfehlung gehoert die Pruefliste
  (Pfadrolle, Referenzen, Build-/Installationsmanifest, Eigentuemer,
  Kritikalitaet, Lizenz, Backup-/Retention-Funktion, Hardlink-/
  Dateisystem-Verhalten, Wiederherstellung). Purge je Kandidat
  bleibt separat autorisiert und rueckrollbar (ISOLATE_NOT_DESTROY,
  DOCUMENTED != IMPLEMENTED, MASSNAHME != MELDUNG).
- Kein Netzwerk, keine APIs, keine Fremdsysteme; die Pfade uebergibt
  der Aufrufer. Kein Zugriff auf private Repos ohne ausdruecklich
  begrenzten read-only Zugriff des Betreibers (Issue #650).
- Verzeichnis-Traversierung bleibt innerhalb der uebergebenen
  Wurzeln; Symlinks werden NICHT gefolgt (kein Pfad-Escape).
  Berechtigungs-/Lesefehler werden fail-closed laut propagiert
  (VorlaufError), nie still uebersprungen.

Ausfuehrungs-Status (ehrlich, Issue #650):
- Der getaktete Routine-Workflow (.github/workflows/
  v91_routine_check.yml) ruft seit PR zu #650 EINEN read-only
  Inventur-Scan des ausgecheckten Core-Baums auf (Ergebnis =
  Inventurwerte im Job-Log, KEINE Speicher-Ersparnis-Behauptung).
- Eine globale Mehr-Repository-Inventur ist NICHT getaktet
  angebunden; sie bleibt je Steward-Lauf/manuellem Aufruf und muss
  je Lauf belegt werden (GEPLANT != AUSGEFUEHRT,
  SCRIPTED != INSTALLED).
- Steward-Bezug: die Betreiber-Prompts der Steward-Laefe ordnen den
  Vorlauf an; Ausfuehrung und Ergebnis sind je Lauf zu belegen.
  Das Ergebnis ist Report-Evidenz, keine Wirkung:
  WIRKUNG AUSSEN != REGISTRIEREN INNEN.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import pathlib
import sys
from typing import Any

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))

try:  # Paket-Import (Tests/CI starten ab Wurzel)
    from controller.impact import compute_impact, load_csv
except ImportError:  # Skript-Modus: python controller/max_best_vorlauf.py
    from impact import compute_impact, load_csv  # type: ignore

MIN_DUP_BYTES = 64          # Dateien darunter werden nicht als Kandidat gezaehlt
GROSS_KIB = 64              # Triage-Regel (64 KiB, vgl. worker.py)
GROSS_BYTES = GROSS_KIB * 1024
PLATZHALTER = frozenset({".gitkeep", ".keep"})

NICHT_GEPRUEFT = "NICHT_GEPRUEFT"
KANDIDAT_STATUS = "IDENTICAL_CONTENT_CANDIDATE"
SCHEMA_VERSION = "v91.max_best_vorlauf.v2"

LEGITIME_GRUENDE = (
    "getrennte Offline-/Deploy-Pakete, portable Installationen, unabhaengige Auslieferung",
    "Fixtures, Testdaten, vendorte Inhalte, Lizenz-/Hinweisdateien",
    "Backup-, Recovery-, Snapshot- oder Aufbewahrungskopien",
    "absichtliche Redundanz fuer Verfuegbarkeit und Notfallbetrieb",
)

PRUEFLISTE_VOR_LOESCH_EMPFEHLUNG = (
    "Pfadrolle",
    "Referenzen",
    "Build-/Installationsmanifest",
    "Eigentuemer",
    "Kritikalitaet",
    "Lizenz",
    "Backup-/Retention-Funktion",
    "Hardlink-/Dateisystem-Verhalten",
    "Wiederherstellung",
)


class VorlaufError(ValueError):
    """Ungueltige Eingabe oder Lesefehler; fail-closed statt stiller Teilnahme."""


def _file_sha256(path: pathlib.Path) -> str:
    try:
        digest = hashlib.sha256()
        with open(path, "rb") as fh:
            for block in iter(lambda: fh.read(65536), b""):
                digest.update(block)
        return digest.hexdigest()
    except OSError as exc:
        raise VorlaufError(f"nicht lesbar (fail-closed): {path}: {exc}") from exc


def _iter_files(root: pathlib.Path) -> list[pathlib.Path]:
    """Alle regulaeren Dateien unter root; Symlinks werden NIE gefolgt.

    os.walk statt Path.walk: Path.walk gibt es erst ab Python 3.12,
    die CI-Runner sind aelter (Dauerlehre: Runner-Umgebung != Sandbox).
    Berechtigungsfehler werden fail-closed propagiert (VorlaufError).
    """
    if not root.is_dir():
        raise VorlaufError(f"kein Verzeichnis: {root}")
    files: list[pathlib.Path] = []
    for current, dirs, names in os.walk(root, followlinks=False):
        dirs[:] = [d for d in dirs if not (pathlib.Path(current) / d).is_symlink()]
        for name in names:
            candidate = pathlib.Path(current) / name
            if candidate.is_symlink():
                continue
            try:
                if candidate.is_file():
                    files.append(candidate)
            except OSError as exc:
                raise VorlaufError(
                    f"nicht pruefbar (fail-closed): {candidate}: {exc}"
                ) from exc
    return files


def scan_tree(root: pathlib.Path, label: str) -> dict[str, Any]:
    """Ein Baum -> Inventur (nur gemessen, nichts geloescht).

    Grossdateien und Leerdateien sind PRUEFHINWEISE (Triage), kein
    Nutzlosigkeitsnachweis (Issue #649).
    """
    if not isinstance(label, str) or not label.strip():
        raise VorlaufError("label muss ein nicht-leerer String sein")
    label = label.strip()
    files = _iter_files(root)
    gesamt_bytes = 0
    leer: list[dict[str, Any]] = []
    gross: list[dict[str, Any]] = []
    hashes: dict[str, list[dict[str, Any]]] = {}
    for path in files:
        try:
            size = path.stat().st_size
        except OSError as exc:
            raise VorlaufError(f"nicht stat-bar (fail-closed): {path}: {exc}") from exc
        gesamt_bytes += size
        rel = str(path.relative_to(root))
        if size == 0:
            if path.name not in PLATZHALTER:
                leer.append({"pfad": rel, "bytes": 0, "hinweis": "PRUEFHINWEIS_LEERDATEI"})
            continue
        if size >= MIN_DUP_BYTES:
            hashes.setdefault(_file_sha256(path), []).append(
                {"pfad": rel, "bytes": size}
            )
        if size > GROSS_BYTES:
            gross.append({"pfad": rel, "bytes": size, "hinweis": "PRUEFHINWEIS_GROSSDATEI_TRIAGE"})
    return {
        "label": label,
        "dateien": len(files),
        "gesamt_bytes": gesamt_bytes,
        "hash_map": hashes,
        "leerdateien": leer,
        "leerdateien_anzahl": len(leer),
        "grossdateien": gross,
        "grossdateien_anzahl": len(gross),
    }


def co2_bilanz(
    csv_baseline: str | pathlib.Path,
    csv_after: str | pathlib.Path,
    measure: str,
    unit: str,
    co2_factor_kg_per_unit: float,
    co2_source: str,
    higher_is_worse: bool = True,
) -> dict[str, Any]:
    """CO2-Ersparnis NUR aus echter Messreihe (REUSE controller/impact).

    Ohne Messreihe wird diese Funktion gar nicht erst aufgerufen; der
    Default-Report bleibt NICHT_GEPRUEFT. Ein Emissionsfaktor ohne
    Quelle wird abgelehnt (compute_impact-Regel, hier nicht dupliziert).
    """
    ergebnis = compute_impact(
        measure=measure,
        baseline_rows=load_csv(str(csv_baseline)),
        after_rows=load_csv(str(csv_after)),
        unit=unit,
        co2_factor_kg_per_unit=co2_factor_kg_per_unit,
        higher_is_worse=higher_is_worse,
        co2_source=co2_source,
    )
    return {"messweg": "controller/impact.compute_impact", "ergebnis": ergebnis}


def vorlauf_report(
    baeume: list[tuple[str, str]],
    co2: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Gesamtreport ueber alle Betreiber-eigenen Baeume (Inventur, #649/#650).

    baeume: Liste (label, pfad). co2: optional ehrliche Messbilanz aus
    co2_bilanz(); fehlt sie, bleibt die CO2-Ersparnis NICHT_GEPRUEFT.

    IDENTISCHER INHALT IST EIN KANDIDAT, KEIN REDUNDANZ-NACHWEIS.
    Alle Byte-Summen sind OBERGRENZEN ueber logische Dateigroessen;
    physische und realisierte Ersparnis bleiben NICHT_GEPRUEFT, weil
    nichts geloescht wird und logischer Pfad != physischer Block ist.
    """
    if not isinstance(baeume, list) or not baeume:
        raise VorlaufError("baeume muss eine nicht-leere Liste (label, pfad) sein")
    scanned = []
    global_hashes: dict[str, list[dict[str, Any]]] = {}
    for eintrag in baeume:
        if not isinstance(eintrag, (list, tuple)) or len(eintrag) != 2:
            raise VorlaufError("jeder Baum-Eintrag ist (label, pfad)")
        label, pfad = eintrag
        tree = scan_tree(pathlib.Path(pfad), label)
        scanned.append(tree)
        # GLOBAL: gleiche Inhalte auch UEBER Baumgrenzen hinweg zaehlen
        for sha, eintraege in tree["hash_map"].items():
            for e in eintraege:
                global_hashes.setdefault(sha, []).append(
                    {"baum": tree["label"], "pfad": e["pfad"], "bytes": e["bytes"]}
                )
    kandidaten: list[dict[str, Any]] = []
    logisch_obergrenze = 0
    for sha, eintraege in sorted(global_hashes.items()):
        if len(eintraege) < 2:
            continue
        logisch_obergrenze += sum(e["bytes"] for e in eintraege[1:])
        kandidaten.append(
            {
                "sha256": sha,
                "bewertung": KANDIDAT_STATUS,
                "vorkommen": eintraege,
                "vorkommen_anzahl": len(eintraege),
            }
        )
    if co2 is None:
        co2_status = {
            "status": NICHT_GEPRUEFT,
            "grund": "keine Messreihe mit Emissionsfaktor uebergeben; UNGEMESSEN != GESCHAETZT",
        }
    else:
        co2_status = co2
    return {
        "schema": SCHEMA_VERSION,
        "ausfuehrung": {
            "modus": "READ_ONLY_INVENTUR",
            "geloeschte_dateien": 0,
            "getaktete_anbindung": "nur Core-Baum-Scan im Routine-Workflow (Issue #650); Mehr-Repo-Inventur je Lauf belegen",
            "realisierte_ersparnis_bytes": NICHT_GEPRUEFT,
            "grund_realisiert": "nichts geloescht oder verschoben; NICHT AUSGEFUEHRT != PASS",
        },
        "kandidaten": {
            "identical_content_kandidaten_global": kandidaten,
            "identical_content_kandidaten_anzahl_global": len(kandidaten),
            "identische_inhalte_bytes_logisch_obergrenze": logisch_obergrenze,
            "bewertung": KANDIDAT_STATUS,
            "legitime_gruende_identischer_dateien": list(LEGITIME_GRUENDE),
            "pruefliste_vor_loesch_empfehlung": list(PRUEFLISTE_VOR_LOESCH_EMPFEHLUNG),
            "regel": "identischer Inhalt ist ein PRUEFHINWEIS, KEIN Redundanz-Nachweis; "
                     "unsichere Faelle bleiben UNKNOWN; jede Massnahme separat "
                     "autorisiert und rueckrollbar",
        },
        "ressourcen": {
            "identische_inhalte_bytes_logisch_obergrenze": logisch_obergrenze,
            "physische_speicher_ersparnis": {
                "status": NICHT_GEPRUEFT,
                "grund": "logische Bytes (st_size) != physischer Block; Hardlinks, "
                         "Deduplizierung, Sparse Files, Dateisystem-Kompression "
                         "koennen jede Speicherfreigabe verhindern",
            },
            "hinweis": "OBERGRENZE ueber logische Dateigroessen; RECHNUNG != MESSUNG",
        },
        "co2": co2_status,
        "baeume": scanned,
    }


def _cli() -> int:
    parser = argparse.ArgumentParser(
        description="MAX-BEST-Vorlauf: Purge-Audit-Inventur ueber Betreiber-eigene Baeume (nur melden)"
    )
    parser.add_argument(
        "--baum", action="append", default=[],
        help="label=pfad, mehrfach angebbar (z. B. core=/pfad/zum/repo)",
    )
    parser.add_argument("--json-ausgabe", action="store_true")
    args = parser.parse_args()
    if not args.baum:
        print("FEHLER: mindestens ein --baum label=pfad noetig", file=sys.stderr)
        return 2
    baeume: list[tuple[str, str]] = []
    for eintrag in args.baum:
        if "=" not in eintrag:
            print(f"FEHLER: --baum braucht label=pfad ({eintrag!r})", file=sys.stderr)
            return 2
        label, pfad = eintrag.split("=", 1)
        baeume.append((label, pfad))
    try:
        report = vorlauf_report(baeume)
    except VorlaufError as exc:
        print(f"FEHLER: {exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=True, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(_cli())
