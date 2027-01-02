"""
V91-SYSTEM-HEADER (AGATHON-SEALED v2.4)
---------------------------------------------------------------------
STATUS: ACTIVE | VERIFICATION: REQUIRED (CLAIM != EVIDENCE)
AXIOM: Schöpfung dient dem Erhalt, der Regeneration und der Zukunft.
---------------------------------------------------------------------
Modulvertrag-Export v91.module_contract_export.v1 (Issue #526-Rest):
ERGAENZUNG zum Bestandsvalidator controller/module_contracts.py
(NICHT dessen Ersatz; NO_DUPLICATE_SYSTEMS). Der Bestand prueft die
FORM der Nachweisbloecke; dieses Modul exportiert einen bereits
GUELTIG geprueften Nachweisblock als maschinenpruefbaren Uebergabe-
vertrag (Issue #526: uas_record Schema 113.0.0 + evidence_report v1):

- export_modul_record(): validierter Block -> UAS-113-Datensatz der
  Stufe HYPOTHESIS (nur-lese, kein authorization-Feld, kein Aktor)
- export_modul_evidence_report(): validierter Block -> EvidenceReport
  (subject module_contracts_export:<module_id>, Status REUSE aus
  evidence_report; NICHT VERFUEGBAR wird als UNKNOWN gemeldet)

Fail-closed:
- Ein Nachweisblock, der validiere_modul/validiere_nachweisblock
  nicht besteht, wird NICHT exportiert (FORM != MESSUNG, aber
  schlechte FORM ist schon gar kein Vertrag).
- BELEGT ohne quelle.referenz kommt gar nicht bis hierher; im
  UAS-Record wird BELEGT zur Evidenz, alles andere bleibt unknown
  (KEIN_BELEG_BLEIBT_UNBELEGT).
- Kein Netz, kein Daemon, kein Schreibzugriff; METADATEN sind
  AUFRUFER_ANGABEN, nie GitHub-verifiziert.

Ehrliche Grenzen:
- EXPORT != MESSUNG: der Export uebersetzt Angeben in eine Form, er
  misst nichts Reales (SENSOR != ANGABE, VERTRAG != BETRIEB).
- Nur Stufe HYPOTHESIS: keine Ausfuehrung, keine Autorisierung,
  reale Eingriffe bleiben Allowlist-pflichtig je Aktion.
"""
from __future__ import annotations

import json
import pathlib
import sys
from typing import Any, Dict, Optional, Tuple

_REPO_WURZEL = str(pathlib.Path(__file__).resolve().parent.parent)
if _REPO_WURZEL not in sys.path:
    sys.path.insert(0, _REPO_WURZEL)

import module_contracts  # noqa: E402  (Bestandsvalidator, gleiche Ebene)
import uas_record  # noqa: E402
import evidence_report  # noqa: E402

EXPORT_VERSION = "v91.module_contract_export.v1"

# Status-Bruecke Modulvertrag -> EvidenceReport (keine zweite
# Status-Welt; NICHT VERFUEGBAR ist im EvidenceReport nicht
# definiert und wird ehrlich als UNKNOWN gemeldet, never erfunden).
_REPORT_STATUS_BRUECKE = {"NICHT VERFUEGBAR": "UNKNOWN"}


class ModuleContractExportError(ValueError):
    """Fail-closed Signal: ungueltiger Block wird nicht exportiert."""


def _pruefe_block(nachweisblock: Any, domaene: Optional[str], heute: str) -> None:
    if domaene is None:
        ok, befunde = module_contracts.validiere_nachweisblock(nachweisblock)
    else:
        ok, befunde = module_contracts.validiere_modul(nachweisblock, domaene, heute=heute)
    if not ok:
        raise ModuleContractExportError(
            "Nachweisblock nicht gueltig, Export verweigert (fail-closed): " + "; ".join(befunde)
        )


def export_modul_record(
    nachweisblock: Dict[str, Any],
    domaene: str,
    action_id: str,
    hypothesis: str,
    pr_ref: str,
    vibe_mark: str,
    commit_sha: str,
    next_free_vibe_mark: Optional[str] = None,
    timestamp_utc: Optional[str] = None,
    heute: str = "2026-11-28",
) -> Dict[str, Any]:
    """Exportiert EINEN gueltigen Nachweisblock als UAS-113-Datensatz (Stufe HYPOTHESIS)."""
    _pruefe_block(nachweisblock, domaene, heute)
    if not isinstance(action_id, str) or not action_id.strip():
        raise ModuleContractExportError("action_id muss ein nicht-leerer string sein")
    if not isinstance(hypothesis, str) or not hypothesis.strip():
        raise ModuleContractExportError("hypothesis muss ein nicht-leerer string sein")

    status = nachweisblock["status"]
    quelle_ref = (nachweisblock.get("quelle") or {}).get("referenz")
    evidence: list[str] = [quelle_ref] if status == "BELEGT" else []
    unknowns: list[str] = [] if status == "BELEGT" else [
        "Modul-Status " + status + ": keine belegte Messung, bleibt unbelegt (CLAIM != EVIDENCE)."
    ]

    rollback_angabe = nachweisblock.get("rollback") or "NOT_AVAILABLE"
    origin: Dict[str, Any] = {
        "actor_id": "v91-module-contract-export",
        "actor_type": "AGENT",
        "source": EXPORT_VERSION,
    }
    if timestamp_utc is not None:
        if not isinstance(timestamp_utc, str) or not timestamp_utc.strip():
            raise ModuleContractExportError("timestamp_utc muss nicht-leer sein oder fehlen")
        origin["timestamp_utc"] = timestamp_utc

    pruefung = nachweisblock.get("naechste_pruefung") or {}
    follow_up: Dict[str, Any] = {
        "check_id": str(nachweisblock.get("module_id", "MOD")) + "-NEXTPRUEFUNG",
        "description": (
            "Naechste Pruefung: " + str(pruefung.get("schritt", "")) +
            " (Rolle: " + str(pruefung.get("rolle", "")) +
            ", Datum: " + str(pruefung.get("datum", "UNKNOWN")) + ")"
        ),
        "status": "OPEN",
    }
    if isinstance(pruefung.get("owner"), str) and pruefung["owner"].strip():
        follow_up["owner"] = pruefung["owner"]

    record: Dict[str, Any] = {
        "schema_version": uas_record.SCHEMA_VERSION_V113,
        "action_id": action_id,
        "cycle_stage": "HYPOTHESIS",
        "hypothesis": hypothesis,
        "origin": origin,
        "risk_level": "LOW",
        "rollback": {
            "available": rollback_angabe.strip() != "NOT_AVAILABLE",
            "procedure": rollback_angabe,
        },
        "pr_and_vibe": {
            "pr_ref": pr_ref,
            "vibe_mark": vibe_mark,
            "commit_sha": commit_sha,
            "next_free_vibe_mark": next_free_vibe_mark,
        },
        "ci_checks": {"overall_status": "UNKNOWN", "checks": []},
        "drift": {"status": "UNKNOWN", "observed_count": 0, "threshold": 1},
        "follow_up_checks": [follow_up],
        "evidence": evidence,
        "unknowns": unknowns,
    }
    if next_free_vibe_mark is None:
        del record["pr_and_vibe"]["next_free_vibe_mark"]
    ok, errors = uas_record.validate_record(record)
    if not ok:
        raise ModuleContractExportError(
            "erzeugter UAS-Datensatz ist nicht schema-konform: " + "; ".join(errors)
        )
    return record


def export_modul_evidence_report(
    nachweisblock: Dict[str, Any],
    producer: str,
    created_at: Optional[str] = None,
) -> Dict[str, Any]:
    """Exportiert EINEN gueltigen Nachweisblock als EvidenceReport (REUSE, kein zweites Format)."""
    _pruefe_block(nachweisblock, None, "2026-11-28")
    status = nachweisblock["status"]
    report_status = _REPORT_STATUS_BRUECKE.get(status, status)
    if report_status not in evidence_report.VALID_STATUSES:
        raise ModuleContractExportError(
            "Status " + repr(status) + " ist nicht in die EvidenceReport-Taxonomie uebersetzbar"
        )
    messung = nachweisblock.get("messung") or {}
    quelle_ref = (nachweisblock.get("quelle") or {}).get("referenz")
    item: Dict[str, Any] = {
        "claim": (
            str(nachweisblock.get("module_id", "MOD")) + ": " +
            str(messung.get("groesse", "Messgroesse")) + " (" + str(messung.get("zeitraum", "UNKNOWN")) + ")"
        ),
        "status": report_status,
        "note": "Ziel: " + str(nachweisblock.get("ziel", "UNKNOWN")) +
                "; Systemgrenze: " + str(nachweisblock.get("systemgrenze", "UNKNOWN")),
    }
    if status == "BELEGT" and isinstance(quelle_ref, str) and quelle_ref.strip():
        item["evidence"] = [quelle_ref]
    try:
        return evidence_report.build_report(
            producer=producer,
            subject="module_contracts_export:" + str(nachweisblock.get("module_id", "MOD")),
            items=[item],
            created_at=created_at,
        )
    except evidence_report.EvidenceReportError as exc:
        raise ModuleContractExportError("EvidenceReport verweigert: " + str(exc)) from exc


def _fixture(domaene: str) -> Dict[str, Any]:
    """Gueltiger SYNTHETIC_TEST_DATA-Nachweisblock je Domaene (keine reale Messung)."""
    basis: Dict[str, Any] = {
        "module_id": "MOD-" + domaene.upper() + "-EXPORT",
        "ziel": "Autarkie foerdern, ehrlich messen",
        "systemgrenze": "V91-Testknoten SYNTHETIC",
        "messung": {"groesse": "Beispielgroesse", "einheit": "kWh",
                    "definition": "Zaehlerdifferenz", "zeitraum": "2026-11"},
        "quelle": {"referenz": "synthetic/2026-11.jsonl", "zeitstempel": "2026-11-28T22:00Z",
                   "methode": "SYNTHETIC_TEST_DATA-Verfahren", "rohdaten": "none",
                   "unsicherheit": "UNKNOWN", "grenzen": "keine Pauschalisierung"},
        "status": "UNKNOWN",
        "autorisierung": {"rollen": ["BETREIBER"]},
        "baseline": "UNKNOWN",
        "nebenwirkungen": {"bekannt": "keine"},
        "rollback": "NOT_AVAILABLE",
        "naechste_pruefung": {"schritt": "echte Datenquelle verbinden (Betreiber)",
                              "rolle": "BETREIBER", "datum": "2099-01-01"},
    }
    if domaene == "energie":
        basis["ergebnis"] = {"e_gesamt_kwh": 100.0, "e_nutz_kwh": 40.0, "eta": 0.4}
    elif domaene == "digital":
        basis["ergebnis"] = {"fehlerquote": 0.02, "fehlerquote_nenner": 50,
                             "verfuegbarkeit": 0.99, "zeitfenster": "2026-11"}
    else:
        basis["ergebnis"] = {"wiederverwendungsquote": 0.5, "ausschuss": 1.0}
    return basis


def self_check() -> Tuple[bool, Dict[str, Any]]:
    """Synthetischer Selbsttest des Exports ueber alle drei Domaenen (SYNTHETIC != MESSUNG)."""
    domaenen: Dict[str, Any] = {}
    all_ok = True
    for domaene in module_contracts.DOMAENEN:
        entry: Dict[str, Any] = {}
        try:
            record = export_modul_record(
                nachweisblock=_fixture(domaene),
                domaene=domaene,
                action_id="self-check/" + domaene,
                hypothesis="Synthetischer Selbsttest des Modulvertrag-Exports (SYNTHETIC_TEST_DATA).",
                pr_ref="self-check",
                vibe_mark="self-check",
                commit_sha="0" * 40,
            )
            valid, errors = uas_record.validate_record(record)
            entry["record_schema_konform"] = valid
            if not valid:
                all_ok = False
                entry["errors"] = errors
            entry["cycle_stage"] = record["cycle_stage"]
            report = export_modul_evidence_report(_fixture(domaene), producer=EXPORT_VERSION)
            report_ok, reason = evidence_report.verify_report(report)
            entry["evidence_report_ok"] = report_ok
            if not report_ok:
                all_ok = False
                entry["evidence_report_reason"] = reason
        except ModuleContractExportError as exc:
            all_ok = False
            entry["error"] = str(exc)
        entry["reale_messung"] = "NICHT_GEPRUEFT"
        domaenen[domaene] = entry
    result = {
        "mechanismus": "getestet" if all_ok else "fehlerhaft",
        "export_version": EXPORT_VERSION,
        "domaenen": domaenen,
        "reale_messung": "NICHT_GEPRUEFT",
        "grenze": "SYNTHETIC_TEST_DATA != MESSUNG, EXPORT != MESSUNG, VERTRAG != BETRIEB",
    }
    return all_ok, result


def main(argv: Optional[list[str]] = None) -> int:
    import argparse

    parser = argparse.ArgumentParser(
        description="Modulvertrag-Export (Issue #526-Rest): UAS-113 + EvidenceReport aus validierten Nachweisbloecken, fail-closed."
    )
    parser.add_argument("--self-check", action="store_true", help="Synthetischer Selbsttest des Exports")
    args = parser.parse_args(argv)
    if args.self_check:
        ok, result = self_check()
        print(json.dumps(result, indent=2, sort_keys=True, ensure_ascii=False))
        # exit 0: Mechanismus geprueft; 2: Fehler. UNKNOWN != PASS: der
        # Exit-Code sagt nichts ueber die REALITAET aus.
        return 0 if ok else 2
    parser.print_help()
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
