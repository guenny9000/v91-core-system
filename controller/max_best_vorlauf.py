"""
V91-SYSTEM-HEADER (AGATHON-SEALED v2.4)
---------------------------------------------------------------------
STATUS: ACTIVE | VERIFICATION: REQUIRED (CLAIM != EVIDENCE)
AXIOM: Schöpfung dient dem Erhalt, der Regeneration und der Zukunft.
---------------------------------------------------------------------
MAX-BEST-Vorlauf: Purge-Audit je Steward-Durchlauf (Betreiber-Direktive
29.11.2026: vor jedem Durchlauf MAX-BEST inkl. global Purge mit
CO2-Ersparnis und weiteren Ressourcen). 'Global' bedeutet hier ehrlich:
ALLE BETREIBER-EIGENEN Repos, NIE fremde Systeme (FREIGABE !=
BERECHTIGUNG Dritter).

Was das Modul TUT (nur messen und melden, nichts loeschen):
- EXAKT-DUPLIKATE: Dateien mit identischem SHA-256 innerhalb UND
  UEBER die gescannten Baeume hinweg (ab Mindestgroesse) -> Purge-
  Kandidat: ein Exemplar behalten, jedes weitere ist redundant
  (Ballast reduzieren, MAX-BEST-Punkt 5/6). Ersparnis = Summe der
  redundanten Bytes.
- GROSSDATEIEN: Dateien ueber der 64-KiB-Regel werden als Ballast
  gemeldet (nur Report; Ersparnis entsteht erst durch tatsaechliche
  Verkleinerung, NICHT durch die Meldung).
- LEERDATEIEN: 0-Byte-Dateien ausser bekannten Platzhalter-Mustern
  (.gitkeep/.keep) -> Purge-Kandidaten.
- CO2: NUR aus einer echten Messreihe (CSV timestamp,value,source_type,
  Baseline vs. Nach-Periode) mit explizitem Emissionsfaktor, ausgewertet
  mit controller/impact.py compute_impact [REUSE, KEINE zweite
  Impact-Logik]. OHNE Messreihe bleibt CO2 NICHT_GEPRUEFT: ungemessene
  CO2-Tonnen wurden vom Betreiber ausdruecklich als ungemessen verworfen
  und werden hier NIE erfunden oder geschaetzt (UNKNOWN != PASS,
  UNGEMESSEN != GESCHAETZT).
- Weitere Ressourcen: Byte- und Kandidaten-Zaehlung je Baum; die
  Speicher-Ersparnis ist eine RECHNUNG ueber vorhandene Dateien, keine
  Behauptung ueber Host-Ressourcen (RECHNUNG != MESSUNG).

Was das Modul NICHT tut:
- Es loescht, verschiebt oder veraendert KEINE Datei. Purge wird je
  Kandidat als PR mit Blick entschieden (ISOLATE_NOT_DESTROY,
  DOCUMENTED != IMPLEMENTED). Ein Purge-Vermerk ist keine Loeschung.
- Kein Netzwerk, keine APIs, keine Fremdsysteme; die Pfade uebergibt
  der Aufrufer (z. B. Steward-Vorlauf mit den vier eigenen Repos).
- Verzeichnis-Traversierung bleibt innerhalb der uebergebenen Wurzeln;
  Symlinks werden NICHT gefolgt (kein Pfad-Escape).

Steward-Anbindung: Morgen- und Abend-Steward rufen diesen Vorlauf vor
jedem Durchlauf auf (Lookup-vor-Bau: Purge-Kandidaten pruefen, dann erst
mergen/bauen). Das Ergebnis ist Report-Evidenz, keine Wirkung:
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

MIN_DUP_BYTES = 64          # Dateien darunter werden nicht als Duplikat gezaehlt
GROSS_KIB = 64              # Repo-Ballast-Regel (64 KiB, vgl. worker.py)
GROSS_BYTES = GROSS_KIB * 1024
PLATZHALTER = frozenset({".gitkeep", ".keep"})

NICHT_GEPRUEFT = "NICHT_GEPRUEFT"


class VorlaufError(ValueError):
    """Ungueltige Eingabe; fail-closed statt stiller Teilnahme."""


def _file_sha256(path: pathlib.Path) -> str:
    digest = hashlib.sha256()
    with open(path, "rb") as fh:
        for block in iter(lambda: fh.read(65536), b""):
            digest.update(block)
    return digest.hexdigest()


def _iter_files(root: pathlib.Path) -> list[pathlib.Path]:
    """Alle regulaeren Dateien unter root; Symlinks werden NIE gefolgt.

    os.walk statt Path.walk: Path.walk gibt es erst ab Python 3.12,
    die CI-Runner sind aelter (Dauerlehre: Runner-Umgebung != Sandbox).
    """
    if not root.is_dir():
        raise VorlaufError(f"kein Verzeichnis: {root}")
    files: list[pathlib.Path] = []
    for current, dirs, names in os.walk(root, followlinks=False):
        dirs[:] = [d for d in dirs if not (pathlib.Path(current) / d).is_symlink()]
        for name in names:
            candidate = pathlib.Path(current) / name
            if candidate.is_file() and not candidate.is_symlink():
                files.append(candidate)
    return files


def scan_tree(root: pathlib.Path, label: str) -> dict[str, Any]:
    """Ein Baum -> Purge-Kandidaten (nur gemessen, nichts geloescht)."""
    if not isinstance(label, str) or not label.strip():
        raise VorlaufError("label muss ein nicht-leerer String sein")
    label = label.strip()
    files = _iter_files(root)
    gesamt_bytes = 0
    leer: list[dict[str, Any]] = []
    gross: list[dict[str, Any]] = []
    hashes: dict[str, list[dict[str, Any]]] = {}
    for path in files:
        size = path.stat().st_size
        gesamt_bytes += size
        rel = str(path.relative_to(root))
        if size == 0:
            if path.name not in PLATZHALTER:
                leer.append({"pfad": rel, "bytes": 0})
            continue
        if size >= MIN_DUP_BYTES:
            hashes.setdefault(_file_sha256(path), []).append(
                {"pfad": rel, "bytes": size}
            )
        if size > GROSS_BYTES:
            gross.append({"pfad": rel, "bytes": size})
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
    """Gesamtreport ueber alle Betreiber-eigenen Baeume.

    baeume: Liste (label, pfad). co2: optional ehrliche Messbilanz aus
    co2_bilanz(); fehlt sie, bleibt die CO2-Ersparnis NICHT_GEPRUEFT.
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
    duplikate: list[dict[str, Any]] = []
    ersparnis = 0
    for sha, eintraege in sorted(global_hashes.items()):
        if len(eintraege) < 2:
            continue
        redundant = eintraege[1:]
        ersparnis += sum(e["bytes"] for e in redundant)
        duplikate.append(
            {
                "sha256": sha,
                "behalte": {"baum": eintraege[0]["baum"], "pfad": eintraege[0]["pfad"]},
                "redundant": redundant,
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
        "schema": "v91.max_best_vorlauf.v1",
        "purge": {
            "modus": "NUR_MELDEN_NICHT_LOESCHEN",
            "duplikat_gruppen_global": duplikate,
            "duplikat_gruppen_anzahl_global": len(duplikate),
            "duplikat_ersparnis_bytes_gesamt": ersparnis,
            "regel": "ein Exemplar je Hash behalten (ISOLATE_NOT_DESTROY), Purge je Kandidat als PR",
        },
        "ressourcen": {
            "speicher_ersparnis_bytes_rechnung": ersparnis,
            "hinweis": "RECHNUNG ueber vorhandene Dateien != Messung auf einem Host",
        },
        "co2": co2_status,
        "baeume": scanned,
    }


def _cli() -> int:
    parser = argparse.ArgumentParser(
        description="MAX-BEST-Vorlauf: Purge-Audit ueber Betreiber-eigene Baeume (nur melden)"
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
