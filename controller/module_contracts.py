"""
V91-SYSTEM-HEADER (AGATHON-SEALED v2.4)
---------------------------------------------------------------------
STATUS: ACTIVE | VERIFICATION: REQUIRED (CLAIM != EVIDENCE)
AXIOM: Schöpfung dient dem Erhalt, der Regeneration und der Zukunft.
---------------------------------------------------------------------
Modulvertraege v91.module_contracts.v1 (Issue #526): pruefbare
Vertraege fuer die drei Modulfelder Energie, Digitaler Betrieb und
Ressourcen/Kreislauf - als schlanke, NUR-LESE Umsetzung ueber die
BESTEHENDEN Bausteine (REUSE statt Neubau, NO_DUPLICATE_SYSTEMS):

- controller/uas_record.py  (V91CycleActionSchema 113.0.0)
- controller/evidence_report.py (EvidenceReport v1)
- v99/filter/source_quality.py (_is_valid_reference)

Jeder Vertrag legt fest: Ziel, Verantwortungs-/Systemgrenze,
Messgroessen (Name, Einheit, Definition), geforderte Datenquellen
und die Autonomie-Grenze. Es entsteht KEINE zweite Taxonomie, kein
zweites Schema, kein Ledger, kein Netzwerk, kein Daemon.

Ehrliche Grenzen (fail-closed):
- VERTRAG != MESSUNG: die Vertraege definieren nur, WAS pruefbar
  waere. Ohne echte Messwerte bleibt jeder Modul-Status
  NICHT GEPRUEFT (UNKNOWN != PASS).
- Ein Modul-Datensatz ohne Evidenz MUSS mindestens einen unknown-
  Eintrag tragen (KEIN_BELEG_BLEIBT_UNBELEGT).
- Nur Stufe HYPOTHESIS: keine EXECUTION/AUTHORIZATION-Felder, kein
  Aktor, keine realen Eingriffe (DETECTION != AUTHORIZATION,
  Allowlist je Aktion bleibt Betreiber-Pflicht).
- Evidenz-Angaben sind strukturell zu pruefende Referenzen, nie
  Wahrheitsbeweise (EVIDENCE_SUPPLIED != EVIDENCE_VALID,
  VALIDATED != INDEPENDENT).
"""
from __future__ import annotations

import json
import sys
from typing import Any

if __package__ in (None, ""):
    import pathlib
    _ROOT = str(pathlib.Path(__file__).resolve().parents[1])
    if _ROOT not in sys.path:
        sys.path.insert(0, _ROOT)

from controller import uas_record
from controller import evidence_report
from v99.filter.source_quality import _is_valid_reference

MODULE_CONTRACTS_VERSION = "v91.module_contracts.v1"
NICHT_GEPRUEFT = "NICHT GEPRÜFT"

# Issue #526: genau die drei beauftragten Modulfelder, kein viertes
# erfunden (NO_DUPLICATE_SYSTEMS: Deckung zu Modulbeispielen-DOC #528
# bleibt begrifflich, hier wird der pruefbare Vertrag gebaut).
_MODULES: dict[str, dict[str, Any]] = {
    "M-ENERGIE": {
        "module_id": "M-ENERGIE",
        "ziel": "Versorgungssicherheit und Wirkungsgrad (Grundversorgung vor Komfort).",
        "systemgrenze": "Eine benannte lokale Energieverbrauchseinheit inkl. Zulauf; Vergleich nur bei gleicher Systemgrenze und vergleichbaren Zeit-/Lastbedingungen.",
        "messgroessen": [
            {"name": "Eingangsenergie", "einheit": "kWh", "definition": "Zaehlerstand Differenz im Zeitfenster, Kalibrierstatus erforderlich."},
            {"name": "Nutzenergie", "einheit": "kWh", "definition": "Zaehlerstand Differenz auf der Nutzseite im selben Zeitfenster."},
            {"name": "eta", "einheit": "dimensionless", "definition": "eta = E_nutz / E_gesamt; Nenner 0 => NICHT GEPRUEFT."},
            {"name": "Ausfallzeit", "einheit": "min", "definition": "Summe gemeldeter Versorgungsunterbrechungen im Zeitfenster."},
        ],
        "datenquellen": ["Energiezaehler/Sensor (Betreiber)", "Messpipeline measurement_ingest/measurement_core"],
        "autonomie_grenze": "Lastanpassung/Umschaltung bleiben Betreiber-autorisiert und getrennt vom Mess-/Bewertungsmodul (DETECTION != AUTHORIZATION).",
    },
    "M-DIGITAL": {
        "module_id": "M-DIGITAL",
        "ziel": "Verfuegbarkeit, Integritaet und Wiederherstellbarkeit des eigenen Betriebs.",
        "systemgrenze": "Die eigenen Repos und CI-Laute; keine fremden Systeme, kein Dauerbetriebsanspruch aus Dokumentation.",
        "messgroessen": [
            {"name": "Dienstverfuegbarkeit", "einheit": "percent", "definition": "verfuegbare Intervalle / Gesamtintervalle im expliziten Zeitfenster; ohne Fenster => NICHT GEPRUEFT."},
            {"name": "Fehlerquote", "einheit": "percent", "definition": "Fehler / Nenner mit Nenner > 0; ohne Nenner => NICHT GEPRUEFT."},
            {"name": "Recovery-Zeit", "einheit": "min", "definition": "GEMESSENE Wiederherstellungszeit aus Restore-Drill-Protokoll (HASH != WORM, TEST != BETRIEB)."},
        ],
        "datenquellen": ["CI check-runs am exakten Head", "Restore-Drill-Protokolle (archive_restore_bilanz)", "Testartefakte"],
        "autonomie_grenze": "Isolation/Wiederherstellung nur innerhalb vorhandener Autorisierung; Beweiserhalt und Rollback-Pfad vor Optimierung (ISOLATE_NOT_DESTROY).",
    },
    "M-RESSOURCEN": {
        "module_id": "M-RESSOURCEN",
        "ziel": "Erhalt, Reparatur, Wiederverwendung und weniger Ausschuss ohne Schadensverlagerung.",
        "systemgrenze": "Ein benannter lokaler Stoff-/Materialstrom inkl. Ein-/Ausgang; keine Einsparung aus nur einer Teilgrenze.",
        "messgroessen": [
            {"name": "Eingangsmenge", "einheit": "kg", "definition": "Wiege-/Mengenangabe je funktionaler Einheit im Zeitfenster."},
            {"name": "Ausgangsmenge", "einheit": "kg", "definition": "Wiege-/Mengenangabe je funktionaler Einheit im selben Zeitfenster."},
            {"name": "Wiederverwendungsquote", "einheit": "percent", "definition": "wiederverwendete Menge / Eingangsmenge; Nenner 0 => NICHT GEPRUEFT."},
            {"name": "Ausschuss", "einheit": "kg", "definition": "Menge, die weder Nutzung noch Wiederverwendung zugefuehrt wurde."},
        ],
        "datenquellen": ["Mengenerfassung vor Ort (Betreiber)", "rebound_verlagerung / autarky_metrics fuer Verlagerungspruefung"],
        "autonomie_grenze": "Bewertung nur mit vollstaendiger Systemgrenze; Verlagerung/Rebound mit vorhandenen Bausteinen pruefen, UNKNOWN bleibt UNKNOWN.",
    },
}


class ModuleContractError(ValueError):
    """Fail-closed Signal fuer ungueltige Modulvertraege (kein stilles Durchwinken)."""


def list_module_ids() -> tuple[str, ...]:
    return tuple(sorted(_MODULES.keys()))


def validate_contract_definitions() -> tuple[bool, list[str]]:
    """Prueft die Vertragdefinitionen selbst (fail-closed, keine stillen Luecken)."""
    errors: list[str] = []
    if not _MODULES:
        errors.append("keine Modulvertraege definiert")
    for module_id, contract in _MODULES.items():
        src = "contract[" + module_id + "]"
        if contract.get("module_id") != module_id:
            errors.append(src + ".module_id passt nicht zum Schluessel")
        for field in ("ziel", "systemgrenze", "autonomie_grenze"):
            value = contract.get(field)
            if not isinstance(value, str) or not value.strip():
                errors.append(src + "." + field + " fehlt oder ist leer")
        messgroessen = contract.get("messgroessen")
        if not isinstance(messgroessen, list) or not messgroessen:
            errors.append(src + ".messgroessen muss eine nicht-leere Liste sein")
            continue
        for idx, mg in enumerate(messgroessen):
            msrc = src + ".messgroessen[" + str(idx) + "]"
            if not isinstance(mg, dict):
                errors.append(msrc + " muss ein Objekt sein")
                continue
            for field in ("name", "einheit", "definition"):
                value = mg.get(field)
                if not isinstance(value, str) or not value.strip():
                    errors.append(msrc + "." + field + " fehlt oder ist leer")
        datenquellen = contract.get("datenquellen")
        if not isinstance(datenquellen, list) or not datenquellen or any(
            not isinstance(x, str) or not x.strip() for x in datenquellen
        ):
            errors.append(src + ".datenquellen muss eine nicht-leere Liste nicht-leerer strings sein")
    return len(errors) == 0, errors


def _require_str_list(value: Any, name: str) -> list[str]:
    if value is None:
        return []
    if not isinstance(value, (list, tuple)) or not all(isinstance(x, str) and x.strip() for x in value):
        raise ModuleContractError(name + " muss eine Liste nicht-leerer strings sein")
    return list(value)


def build_module_record(
    module_id: str,
    action_id: str,
    hypothesis: str,
    evidence: list[str],
    unknowns: list[str],
    pr_ref: str,
    vibe_mark: str,
    commit_sha: str,
    next_free_vibe_mark: str | None = None,
    timestamp_utc: str | None = None,
) -> dict[str, Any]:
    """Baut EINEN schema-konformen UAS-113-Datensatz der Stufe HYPOTHESIS.

    Fail-closed: unbekanntes Modul, ungueltige Evidenz-Referenzen und
    Evidenz-losigkeit ohne unknown-Eintrag werden verweigert. Der
    Datensatz behauptet KEINE Ausfuehrung und KEINE Messung.
    """
    contract = _MODULES.get(module_id)
    if contract is None:
        raise ModuleContractError(
            "unbekannter Modulvertrag: " + repr(module_id) + " (erlaubt: " + ", ".join(list_module_ids()) + ")"
        )
    if not isinstance(action_id, str) or not action_id.strip():
        raise ModuleContractError("action_id muss ein nicht-leerer string sein")
    if not isinstance(hypothesis, str) or not hypothesis.strip():
        raise ModuleContractError("hypothesis muss ein nicht-leerer string sein")
    evidence_items = _require_str_list(evidence, "evidence")
    unknown_items = _require_str_list(unknowns, "unknowns")
    for entry in evidence_items:
        if not _is_valid_reference(entry):
            raise ModuleContractError(
                "EVIDENCE_SUPPLIED != EVIDENCE_VALID: " + repr(entry) +
                " ist keine strukturell gueltige Referenz (URL/DOI/SHA-256/Pfad/citation/ledger_id)"
            )
    if not evidence_items and not unknown_items:
        raise ModuleContractError(
            "KEIN_BELEG_BLEIBT_UNBELEGT: ein Datensatz ohne Evidenz benoetigt mindestens einen unknown-Eintrag"
        )
    origin: dict[str, Any] = {
        "actor_id": "v91-module-contracts",
        "actor_type": "AGENT",
        "source": MODULE_CONTRACTS_VERSION,
    }
    if timestamp_utc is not None:
        if not isinstance(timestamp_utc, str) or not timestamp_utc.strip():
            raise ModuleContractError("timestamp_utc muss nicht-leer sein oder fehlen")
        origin["timestamp_utc"] = timestamp_utc
    record: dict[str, Any] = {
        "schema_version": uas_record.SCHEMA_VERSION_V113,
        "action_id": action_id,
        "cycle_stage": "HYPOTHESIS",
        "hypothesis": hypothesis,
        "origin": origin,
        "risk_level": "LOW",
        "rollback": {
            "available": True,
            "procedure": "Vertragsdatensatz ist nur-lese: er kann verworfen werden, ohne irgendwelche Systeme zu beruehren (ISOLATE_NOT_DESTROY).",
        },
        "pr_and_vibe": {
            "pr_ref": pr_ref,
            "vibe_mark": vibe_mark,
            "commit_sha": commit_sha,
            "next_free_vibe_mark": next_free_vibe_mark,
        },
        "ci_checks": {
            "overall_status": "UNKNOWN",
            "checks": [],
        },
        "drift": {
            "status": "UNKNOWN",
            "observed_count": 0,
            "threshold": 1,
        },
        "follow_up_checks": [
            {
                "check_id": module_id + "-DATENVERBINDUNG",
                "description": "Betreiber verbindet echte Datenquelle: " + "; ".join(contract["datenquellen"]) + " (nur Sebastian; ohne Daten bleibt der Modul-Status NICHT GEPRUEFT).",
                "status": "OPEN",
            }
        ],
        "evidence": evidence_items,
        "unknowns": unknown_items or [
            "Modul-Status NICHT GEPRUEFT: keine realen Messwerte fuer " + module_id + " verbunden (CLAIM != EVIDENCE)."
        ],
    }
    if next_free_vibe_mark is None:
        del record["pr_and_vibe"]["next_free_vibe_mark"]
    ok, errors = uas_record.validate_record(record)
    if not ok:
        raise ModuleContractError("erzeugter Datensatz ist nicht schema-konform: " + "; ".join(errors))
    return record


def build_module_evidence_report(
    module_id: str,
    items: list[dict[str, Any]],
    producer: str,
    created_at: str | None = None,
) -> dict[str, Any]:
    """Baut einen EvidenceReport fuer EINEN Modulvertrag (REUSE, kein zweites Format)."""
    if module_id not in _MODULES:
        raise ModuleContractError(
            "unbekannter Modulvertrag: " + repr(module_id) + " (erlaubt: " + ", ".join(list_module_ids()) + ")"
        )
    try:
        return evidence_report.build_report(
            producer=producer,
            subject="module_contracts:" + module_id,
            items=items,
            created_at=created_at,
        )
    except evidence_report.EvidenceReportError as exc:
        raise ModuleContractError("EvidenceReport fuer " + module_id + " verweigert: " + str(exc)) from exc


def self_check() -> tuple[bool, dict[str, Any]]:
    """Synthetischer Selbsttest aller Vertraege (SYNTHETIC != MESSUNG)."""
    ok_defs, def_errors = validate_contract_definitions()
    modules: dict[str, Any] = {}
    all_ok = ok_defs
    for module_id in list_module_ids():
        entry: dict[str, Any] = {}
        try:
            record = build_module_record(
                module_id=module_id,
                action_id="self-check/" + module_id,
                hypothesis="Synthetischer Selbsttest des Modulvertrags (SYNTHETIC_TEST_DATA).",
                evidence=["ledger::self-check-" + module_id],
                unknowns=[],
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
            report = build_module_evidence_report(
                module_id,
                items=[{"claim": "Selbsttest ausgefuehrt", "status": NICHT_GEPRUEFT}],
                producer=MODULE_CONTRACTS_VERSION,
            )
            report_ok, reason = evidence_report.verify_report(report)
            entry["evidence_report_ok"] = report_ok
            if not report_ok:
                all_ok = False
                entry["evidence_report_reason"] = reason
        except ModuleContractError as exc:
            all_ok = False
            entry["error"] = str(exc)
        entry["reale_messreihe"] = NICHT_GEPRUEFT
        modules[module_id] = entry
    result = {
        "mechanism": "getestet" if all_ok else "fehlerhaft",
        "module_contracts_version": MODULE_CONTRACTS_VERSION,
        "definition_errors": def_errors,
        "modules": modules,
        "reale_messreihe": NICHT_GEPRUEFT,
        "grenze": "SYNTHETIC_TEST_DATA != MESSUNG, VERTRAG != BETRIEB, UNKNOWN != PASS",
    }
    return all_ok, result


def main(argv: list[str] | None = None) -> int:
    import argparse

    parser = argparse.ArgumentParser(
        description="Modulvertraege v91.module_contracts.v1 (Issue #526): pruefbare Vertraege via UAS 113 + EvidenceReport, fail-closed."
    )
    parser.add_argument("--self-check", action="store_true", help="Synthetischer Selbsttest aller Modulvertraege")
    parser.add_argument("--list", action="store_true", help="Modul-IDs auflisten")
    args = parser.parse_args(argv)

    if args.list:
        print(json.dumps({"module_ids": list(list_module_ids())}, ensure_ascii=False))
        return 0
    if args.self_check:
        ok, result = self_check()
        print(json.dumps(result, indent=2, sort_keys=True, ensure_ascii=False))
        # exit 0: Mechanismus geprueft; 2: Definition oder Selbsttest fehlerhaft.
        # Der Exit-Code sagt nichts ueber REALITAET aus (UNKNOWN != PASS).
        return 0 if ok else 2
    parser.print_help()
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
