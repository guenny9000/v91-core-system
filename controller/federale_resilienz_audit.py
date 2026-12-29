#!/usr/bin/env python3
"""
V91-SYSTEM-HEADER (AGATHON-SEALED v2.4)
---------------------------------------------------------------------
STATUS: ACTIVE | VERIFICATION: REQUIRED (CLAIM != EVIDENCE)
AXIOM: Schöpfung dient dem Erhalt, der Regeneration und der Zukunft.
---------------------------------------------------------------------
Federale Resilienz V1.1: deterministisches Szenario- und Evidence-Audit.

Setzt die Betreiber-Vorlage vom 29.12.2026 als pruefbare Datensaetze um:
fuuenf Saeulen plus Querschnitt, zwoelf Pruefungen, Odin-Warnsignale und
eine ausfuehrliche Szenario-Schnittstelle. Es entstehen KEINE harten
PASS-Werte aus Behauptungen. PASS bedeutet ausschliesslich: das
synthetische Szenario erfuellt die Struktur UND alle gelieferten Belege
sind nach dem vorhandenen Evidenzmodul unabhaengig VERIFIZIERT.

Statusprecedence je Pruefung: FAIL > OPEN_DISPUTE > WARN >
NICHT_GEPRUEFT > PASS. Ein technischer Befund kann durch Evidenz nicht
schoen gerechnet werden. Fehlende, nur behauptete oder selbst gepruefte
Evidenz bleibt NICHT_GEPRUEFT. Widerstreitende Belege werden OPEN_DISPUTE.

REUSE_BEFORE_BUILD / NO_DUPLICATE_SYSTEMS:
- evidenz_integritaet_record bleibt alleinverbindlich fuer die
  5-Stufen-Belegklassifikation und Disput-Erkennung.
- appeal_process bleibt alleinverbindlich fuer echte Beschwerde- und
  Review-Lebenszyklusdatensaetze; dieses Modul verwaltet keine Faelle.
- finding_registry bleibt alleinverbindlich fuer Findings/Korrekturen.
- resilience_simulation bleibt alleinverbindlich fuer Ressourcenverbraeuche.
- ratatoskr bleibt alleinverbindlich fuer Informationszustaende/Fencing.
Hier wird nur die neue foederale Pruefebene und Ausfalllogik abgebildet.

Grenzen: deterministisches Modell, kein Netz, kein Daemon, keine echte
Gruppenbeobachtung, keine Finanzermittlung, kein Personenprofiling und
keine automatische Massnahme. SIMULATION != REALRUN, AUDIT != WIRKUNG,
WARNUNG != SCHULD, DETECTION != AUTHORIZATION. Die reale Netzwerk- und
Gesellschaftswirkung bleibt immer NICHT_GEPRUEFT.
"""
from __future__ import annotations

import argparse
import copy
import json
import pathlib
import sys
from collections import Counter
from typing import Any, Mapping

# Direktaufruf auch in isolierten Python-Umgebungen mit safe_path.
_CONTROLLER_DIR = pathlib.Path(__file__).resolve().parent
if str(_CONTROLLER_DIR) not in sys.path:
    sys.path.insert(0, str(_CONTROLLER_DIR))

try:  # Paketkontext
    from .evidenz_integritaet_record import (
        EvidenzFehler,
        STATUS_STRITTIG,
        STATUS_VERIFIZIERT,
        klassifiziere_mit_disput,
    )
except ImportError:  # Direktaufruf aus controller/
    from evidenz_integritaet_record import (
        EvidenzFehler,
        STATUS_STRITTIG,
        STATUS_VERIFIZIERT,
        klassifiziere_mit_disput,
    )

INPUT_SCHEMA = "v91.federale_resilienz_scenario.v1"
OUTPUT_SCHEMA = "v91.federale_resilienz_audit.v1"
DATA_CLASSES = frozenset({"SYNTHETIC_TEST_DATA", "OPERATOR_SUPPLIED_CLAIMS"})
STATUSES = ("PASS", "WARN", "FAIL", "OPEN_DISPUTE", "NICHT_GEPRUEFT")
PILLARS = (
    "EIGENSTAENDIGKEIT",
    "MINDESTRAHMEN",
    "LOSSE_KOORDINATION",
    "KONFLIKTLOESUNG",
    "RESILIENZ",
    "QUERSCHNITT",
)
CHECK_DEFINITIONS = {
    "CHK-01": ("Ausfallsicherheit", "RESILIENZ"),
    "CHK-02": ("Unabhaengigkeit", "EIGENSTAENDIGKEIT"),
    "CHK-03": ("Faktenqualitaet", "MINDESTRAHMEN"),
    "CHK-04": ("Konfliktfaehigkeit", "KONFLIKTLOESUNG"),
    "CHK-05": ("Missbrauchsschutz", "MINDESTRAHMEN"),
    "CHK-06": ("Vielfalt", "QUERSCHNITT"),
    "CHK-07": ("Lokale Arbeitsfaehigkeit", "RESILIENZ"),
    "CHK-08": ("Wiederherstellung", "RESILIENZ"),
    "CHK-09": ("Offene Schnittstellen", "LOSSE_KOORDINATION"),
    "CHK-10": ("Unabhaengige Datenquellen", "EIGENSTAENDIGKEIT"),
    "CHK-11": ("Geregelte Trennung", "KONFLIKTLOESUNG"),
    "CHK-12": ("Warn- und Datenschutz", "QUERSCHNITT"),
}
LIMITS = (
    "SIMULATION != REALRUN",
    "AUDIT != WIRKUNG",
    "PASS == NUR Szenario- und Belegstruktur, nie reale Resilienz",
    "WARNUNG != SCHULD",
    "DETECTION != AUTHORIZATION",
    "KEINE_AUTOMATISCHEN_MASSNAHMEN",
    "REAL_WORLD_EFFECT == NICHT_GEPRUEFT",
)


class FederaleResilienzError(ValueError):
    """Fail-closed Fehler bei ungueltiger Szenario- oder Belegstruktur."""


def _object(value: Any, name: str) -> dict[str, Any]:
    if not isinstance(value, dict):
        raise FederaleResilienzError(name + ": Objekt erwartet")
    return value


def _fields(obj: Mapping[str, Any], required: set[str], optional: set[str], name: str) -> None:
    missing = sorted(required - set(obj))
    unknown = sorted(set(obj) - required - optional)
    if missing:
        raise FederaleResilienzError(name + ": Pflichtfelder fehlen: " + ",".join(missing))
    if unknown:
        raise FederaleResilienzError(name + ": unbekannte Felder: " + ",".join(unknown))


def _text(value: Any, name: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise FederaleResilienzError(name + ": nicht-leerer Text erwartet")
    if value != value.strip():
        raise FederaleResilienzError(name + ": umschliessende Leerzeichen unzulaessig")
    return value


def _strings(value: Any, name: str, allow_empty: bool = False) -> list[str]:
    if not isinstance(value, list) or (not allow_empty and not value):
        raise FederaleResilienzError(name + ": Liste erwartet" + ("" if allow_empty else " (nicht leer)"))
    result = [_text(item, name + "[]") for item in value]
    if len(set(result)) != len(result):
        raise FederaleResilienzError(name + ": Duplikate unzulaessig")
    return result


def _bool(value: Any, name: str) -> bool:
    if type(value) is not bool:
        raise FederaleResilienzError(name + ": echtes Boolean erwartet")
    return value


def _tri_state(value: Any, name: str) -> bool | str:
    if type(value) is bool or value == "UNKNOWN":
        return value
    raise FederaleResilienzError(name + ": true, false oder UNKNOWN erwartet")


def _failure(value: Any, name: str) -> dict[str, list[str]]:
    obj = _object(value, name)
    _fields(obj, {"group_ids", "shared_dependencies"}, set(), name)
    return {
        "group_ids": _strings(obj["group_ids"], name + ".group_ids", True),
        "shared_dependencies": _strings(obj["shared_dependencies"], name + ".shared_dependencies", True),
    }


def validate_scenario(scenario: Any) -> dict[str, Any]:
    """Validiert strikt und gibt eine unveraenderte tiefe Kopie zurueck."""
    obj = _object(scenario, "scenario")
    required = {
        "schema", "scenario_id", "data_class", "groups", "data_sources",
        "open_interfaces", "required_capabilities", "min_remaining_groups",
        "failure", "conflict_process", "odin", "checks",
    }
    _fields(obj, required, {"separation"}, "scenario")
    if obj["schema"] != INPUT_SCHEMA:
        raise FederaleResilienzError("scenario.schema: unbekannt")
    _text(obj["scenario_id"], "scenario.scenario_id")
    if not isinstance(obj["data_class"], str) or obj["data_class"] not in DATA_CLASSES:
        raise FederaleResilienzError("scenario.data_class: nur SYNTHETIC_TEST_DATA oder OPERATOR_SUPPLIED_CLAIMS")

    groups_raw = obj["groups"]
    if not isinstance(groups_raw, list) or len(groups_raw) < 2:
        raise FederaleResilienzError("scenario.groups: mindestens zwei Gruppen erwartet")
    group_fields = {
        "group_id", "decision_owner", "capabilities", "shared_dependencies",
        "interface", "data_source_ids", "small_initiative", "participation",
        "backup_available", "recovery_tested", "funding_visibility",
    }
    groups: list[dict[str, Any]] = []
    seen_groups: set[str] = set()
    all_dependencies: set[str] = set()
    for index, raw in enumerate(groups_raw):
        name = "scenario.groups[%d]" % index
        group = _object(raw, name)
        _fields(group, group_fields, set(), name)
        group_id = _text(group["group_id"], name + ".group_id")
        if group_id in seen_groups:
            raise FederaleResilienzError("scenario.groups: doppelte group_id " + group_id)
        seen_groups.add(group_id)
        capabilities = _strings(group["capabilities"], name + ".capabilities")
        dependencies = _strings(group["shared_dependencies"], name + ".shared_dependencies", True)
        all_dependencies.update(dependencies)
        source_ids = _strings(group["data_source_ids"], name + ".data_source_ids", True)
        participation = group["participation"]
        if not isinstance(participation, str) or participation not in {"FULL", "LIMITED", "EXCLUDED"}:
            raise FederaleResilienzError(name + ".participation: unbekannt")
        funding = group["funding_visibility"]
        if not isinstance(funding, str) or funding not in {"PUBLIC", "RESTRICTED", "UNKNOWN"}:
            raise FederaleResilienzError(name + ".funding_visibility: unbekannt")
        groups.append({
            "group_id": group_id,
            "decision_owner": _text(group["decision_owner"], name + ".decision_owner"),
            "capabilities": capabilities,
            "shared_dependencies": dependencies,
            "interface": _text(group["interface"], name + ".interface"),
            "data_source_ids": source_ids,
            "small_initiative": _bool(group["small_initiative"], name + ".small_initiative"),
            "participation": participation,
            "backup_available": _tri_state(group["backup_available"], name + ".backup_available"),
            "recovery_tested": _tri_state(group["recovery_tested"], name + ".recovery_tested"),
            "funding_visibility": funding,
        })

    sources_raw = _object(obj["data_sources"], "scenario.data_sources")
    sources: dict[str, dict[str, str]] = {}
    for source_id, raw in sources_raw.items():
        name = "scenario.data_sources." + str(source_id)
        source = _object(raw, name)
        _fields(source, {"owner"}, set(), name)
        sources[_text(source_id, name)] = {"owner": _text(source["owner"], name + ".owner")}
    for group in groups:
        unknown_sources = sorted(set(group["data_source_ids"]) - set(sources))
        if unknown_sources:
            raise FederaleResilienzError("scenario.groups: unbekannte Datenquellen: " + ",".join(unknown_sources))

    open_interfaces = _strings(obj["open_interfaces"], "scenario.open_interfaces")
    required_capabilities = _strings(obj["required_capabilities"], "scenario.required_capabilities")
    minimum = obj["min_remaining_groups"]
    if type(minimum) is not int or not 1 <= minimum <= len(groups):
        raise FederaleResilienzError("scenario.min_remaining_groups: Ganzzahl in [1, Gruppenanzahl] erwartet")

    failure = _failure(obj["failure"], "scenario.failure")
    separation = _failure(obj["separation"], "scenario.separation") if "separation" in obj else None
    for name, item in (("failure", failure), ("separation", separation)):
        if item is None:
            continue
        unknown_groups = sorted(set(item["group_ids"]) - seen_groups)
        unknown_dependencies = sorted(set(item["shared_dependencies"]) - all_dependencies)
        if unknown_groups:
            raise FederaleResilienzError("scenario." + name + ": unbekannte Gruppen: " + ",".join(unknown_groups))
        if unknown_dependencies:
            raise FederaleResilienzError("scenario." + name + ": unbekannte Shared Dependencies: " + ",".join(unknown_dependencies))

    conflict = _object(obj["conflict_process"], "scenario.conflict_process")
    conflict_fields = {
        "objection_possible", "independent_mediation", "decisions_documented",
        "separation_regulated", "coercion_used",
    }
    _fields(conflict, conflict_fields, set(), "scenario.conflict_process")
    for field in conflict_fields:
        _bool(conflict[field], "scenario.conflict_process." + field)

    odin = _object(obj["odin"], "scenario.odin")
    odin_fields = {
        "organization_level_only", "personal_profiles", "purpose_limited",
        "human_review_required", "automated_measures",
    }
    _fields(odin, odin_fields, set(), "scenario.odin")
    for field in odin_fields:
        _bool(odin[field], "scenario.odin." + field)

    checks = _object(obj["checks"], "scenario.checks")
    unknown_checks = sorted(set(checks) - set(CHECK_DEFINITIONS))
    if unknown_checks:
        raise FederaleResilienzError("scenario.checks: unbekannte IDs: " + ",".join(unknown_checks))
    for check_id, raw in checks.items():
        name = "scenario.checks." + check_id
        check = _object(raw, name)
        _fields(check, {"evidence"}, set(), name)
        if not isinstance(check["evidence"], list):
            raise FederaleResilienzError(name + ".evidence: Liste erwartet")

    return copy.deepcopy(obj)


def _simulate_failure(groups: list[dict[str, Any]], required_capabilities: list[str],
                      minimum: int, failure: Mapping[str, Any]) -> dict[str, Any]:
    failed_groups = set(failure["group_ids"])
    failed_dependencies = set(failure["shared_dependencies"])
    remaining = [g for g in groups if g["group_id"] not in failed_groups]
    operational = [
        g for g in remaining
        if not (set(g["shared_dependencies"]) & failed_dependencies)
    ]
    blocked = [g["group_id"] for g in remaining if g not in operational]
    available = sorted({cap for g in operational for cap in g["capabilities"]})
    missing = sorted(set(required_capabilities) - set(available))
    local_work = [g["group_id"] for g in operational if "local_work" in g["capabilities"]]
    operational_ids = [g["group_id"] for g in operational]
    return {
        "failed_group_ids": sorted(failed_groups),
        "failed_shared_dependencies": sorted(failed_dependencies),
        "remaining_group_ids": [g["group_id"] for g in remaining],
        "dependency_blocked_group_ids": sorted(blocked),
        "operational_group_ids": operational_ids,
        "available_capabilities": available,
        "missing_capabilities": missing,
        "minimum_remaining_groups": minimum,
        "network_operational": len(operational_ids) >= minimum and not missing,
        "local_work_group_ids": local_work,
        "local_work_complete": bool(operational_ids) and len(local_work) == len(operational_ids),
    }


def simulate_outage(scenario: Any) -> dict[str, Any]:
    """Oeffentlicher deterministischer Ausfall-Drill fuer das failure-Szenario."""
    obj = validate_scenario(scenario)
    return _simulate_failure(
        obj["groups"], obj["required_capabilities"],
        obj["min_remaining_groups"], obj["failure"],
    )


def _technical(status: str, observed: Any, expected: str) -> dict[str, Any]:
    if status not in STATUSES:
        raise FederaleResilienzError("interner ungueltiger Technik-Status")
    return {"technical_status": status, "observed": observed, "expected": expected}


def _source_owners(group: Mapping[str, Any], sources: Mapping[str, Any]) -> set[str]:
    return {sources[source_id]["owner"] for source_id in group["data_source_ids"]}


def _technical_checks(obj: Mapping[str, Any], failure_report: Mapping[str, Any],
                      separation_report: Mapping[str, Any] | None) -> dict[str, dict[str, Any]]:
    groups = obj["groups"]
    sources = obj["data_sources"]
    owners = {g["decision_owner"] for g in groups}
    source_owners = {s["owner"] for s in sources.values()}
    common_dependencies = set.intersection(
        *(set(g["shared_dependencies"]) for g in groups)
    ) if groups else set()
    centralized = len(owners) == 1
    single_source_owner = len(source_owners) == 1
    owner_for_all = bool(groups) and bool(set.intersection(
        *(_source_owners(g, sources) for g in groups)
    ))

    independence_observed = {
        "decision_owners": sorted(owners),
        "centralized_decision": centralized,
        "common_dependencies": sorted(common_dependencies),
        "single_data_source_owner": single_source_owner,
    }
    independence_status = "WARN" if centralized or common_dependencies or single_source_owner else "PASS"

    groups_without_sources = [g["group_id"] for g in groups if not g["data_source_ids"]]
    conflict = obj["conflict_process"]
    conflict_ok = (
        conflict["objection_possible"] and conflict["independent_mediation"]
        and conflict["decisions_documented"] and not conflict["coercion_used"]
    )
    funding_counts = Counter(g["funding_visibility"] for g in groups)
    if funding_counts["UNKNOWN"]:
        funding_status = "NICHT_GEPRUEFT"
    elif funding_counts["RESTRICTED"]:
        funding_status = "WARN"
    else:
        funding_status = "PASS"

    small = [g for g in groups if g["small_initiative"]]
    excluded = [g["group_id"] for g in small if g["participation"] == "EXCLUDED"]
    limited = [g["group_id"] for g in small if g["participation"] == "LIMITED"]
    closed_interfaces = [g["group_id"] for g in groups if g["interface"] not in obj["open_interfaces"]]
    if excluded:
        diversity_status = "FAIL"
    elif not small or limited or closed_interfaces or len(owners) < 2:
        diversity_status = "WARN"
    else:
        diversity_status = "PASS"

    recovery_values = [g[field] for g in groups for field in ("backup_available", "recovery_tested")]
    if any(value == "UNKNOWN" for value in recovery_values):
        recovery_status = "NICHT_GEPRUEFT"
    elif any(value is False for value in recovery_values):
        recovery_status = "FAIL"
    else:
        recovery_status = "PASS"

    source_diversity = {
        group["group_id"]: sorted(_source_owners(group, sources))
        for group in groups
    }
    thin_source_groups = [g["group_id"] for g in groups if len(_source_owners(g, sources)) < 2]
    source_status = "WARN" if thin_source_groups or single_source_owner or owner_for_all else "PASS"

    if separation_report is None:
        separation_status = "NICHT_GEPRUEFT"
        separation_observed = {"separation_scenario": None, "separation_regulated": conflict["separation_regulated"]}
    else:
        separation_status = "PASS" if conflict["separation_regulated"] and separation_report["network_operational"] else "FAIL"
        separation_observed = separation_report

    odin = obj["odin"]
    privacy_ok = (
        odin["organization_level_only"] and not odin["personal_profiles"]
        and odin["purpose_limited"] and odin["human_review_required"]
        and not odin["automated_measures"]
    )

    return {
        "CHK-01": _technical(
            "PASS" if failure_report["network_operational"] else "FAIL",
            failure_report,
            "Nach dem Ausfall bleiben die Mindest-Gruppenzahl und alle required_capabilities verfuegbar.",
        ),
        "CHK-02": _technical(
            independence_status, independence_observed,
            "Keine zentrale Entscheidungskontrolle, gemeinsame Abhaengigkeit oder Datenquellen-Monopolstellung.",
        ),
        "CHK-03": _technical(
            "FAIL" if groups_without_sources else "PASS",
            {"groups_without_sources": groups_without_sources},
            "Jede Gruppe verweist auf Quellen; die Belegqualitaet kommt aus dem Evidenzmodul.",
        ),
        "CHK-04": _technical(
            "PASS" if conflict_ok else "FAIL", dict(conflict),
            "Widerspruch, unabhaengige Vermittlung, dokumentierte Entscheidungen und kein Zwang.",
        ),
        "CHK-05": _technical(
            funding_status, dict(sorted(funding_counts.items())),
            "Finanzierung oeffentlich und Beleglage geklaert; UNKNOWN wird nicht als verborgene Finanzierung gewertet.",
        ),
        "CHK-06": _technical(
            diversity_status,
            {"small_initiatives": [g["group_id"] for g in small], "excluded": excluded,
             "limited": limited, "closed_interfaces": closed_interfaces},
            "Kleine Initiativen sind tatsaechlich beteiligt und nicht verdraengt.",
        ),
        "CHK-07": _technical(
            "PASS" if failure_report["local_work_complete"] else "FAIL",
            {"local_work_group_ids": failure_report["local_work_group_ids"],
             "operational_group_ids": failure_report["operational_group_ids"]},
            "Jede betriebsbereite Restgruppe kann local_work ohne zentrale Freigabe ausfuehren.",
        ),
        "CHK-08": _technical(
            recovery_status,
            {g["group_id"]: {"backup_available": g["backup_available"], "recovery_tested": g["recovery_tested"]}
             for g in groups},
            "Backup vorhanden und Restore getestet; UNKNOWN bleibt offen.",
        ),
        "CHK-09": _technical(
            "FAIL" if closed_interfaces else "PASS",
            {"closed_interfaces": closed_interfaces, "open_interfaces": obj["open_interfaces"]},
            "Alle Gruppen nutzen eine ausdruecklich als offen deklarierte Schnittstelle.",
        ),
        "CHK-10": _technical(
            source_status,
            {"owners_per_group": source_diversity, "thin_source_groups": thin_source_groups,
             "single_owner_for_all": owner_for_all},
            "Mindestens zwei Quelleninhaber je Gruppe, kein Inhaber dominiert alle Gruppen.",
        ),
        "CHK-11": _technical(
            separation_status, separation_observed,
            "Trennung ist geregelt und das Restnetz bleibt im Szenario arbeitsfaehig.",
        ),
        "CHK-12": _technical(
            "PASS" if privacy_ok else "FAIL", dict(odin),
            "Nur Organisationsebene, Zweckbindung, Mensch-prueft, keine Profile und keine automatischen Massnahmen.",
        ),
    }


def _classify_evidence(records: Any) -> tuple[str, list[dict[str, Any]]]:
    if not isinstance(records, list):
        raise FederaleResilienzError("evidence: Liste erwartet")
    if not records:
        return "NICHT_GEPRUEFT", []
    try:
        classified = klassifiziere_mit_disput(records)
    except EvidenzFehler as exc:
        raise FederaleResilienzError("evidence: " + str(exc)) from exc
    statuses = [item.get("status") for item in classified]
    if STATUS_STRITTIG in statuses:
        status = "OPEN_DISPUTE"
    elif statuses and all(item == STATUS_VERIFIZIERT for item in statuses):
        status = "PASS"
    else:
        status = "NICHT_GEPRUEFT"
    slim = [
        {"quelle": item.get("quelle"), "status": item.get("status"), "grund": item.get("grund")}
        for item in classified
    ]
    return status, slim


def _combine(technical_status: str, evidence_status: str) -> str:
    if technical_status == "FAIL":
        return "FAIL"
    if evidence_status == "OPEN_DISPUTE":
        return "OPEN_DISPUTE"
    if technical_status == "WARN":
        return "WARN"
    if technical_status == "NICHT_GEPRUEFT" or evidence_status != "PASS":
        return "NICHT_GEPRUEFT"
    return "PASS"


def _warning(warning_id: str, warning_type: str, pillar: str, status: str,
             observed: Any, expected: str, evidence_status: str,
             evidence: list[dict[str, Any]], mode: str) -> dict[str, Any]:
    return {
        "id": warning_id,
        "record_type": "WARNUNG",
        "warning_type": warning_type,
        "pillar": pillar,
        "evidence_type": "UNABHAENGIGE_REPRODUZIERBARE_EVIDENZ",
        "evidence_status": evidence_status,
        "evidence": evidence,
        "verification_mode": mode,
        "status": status,
        "status_scope": "NUR_SZENARIO_UND_BELEGSTRUKTUR",
        "observed": observed,
        "expected": expected,
        "action": "NUR_MENSCHLICHE_PRUEFUNG_KEINE_AUTOMATISCHE_MASSNAHME",
        "real_world_effect": "NICHT_GEPRUEFT",
        "limits": list(LIMITS),
    }


def audit_scenario(scenario: Any) -> dict[str, Any]:
    """Prueft alle zwoelf Kriterien und erzeugt Pruef-/Warn-Datensaetze."""
    obj = validate_scenario(scenario)
    failure_report = _simulate_failure(
        obj["groups"], obj["required_capabilities"],
        obj["min_remaining_groups"], obj["failure"],
    )
    separation_report = None
    if "separation" in obj:
        separation_report = _simulate_failure(
            obj["groups"], obj["required_capabilities"],
            obj["min_remaining_groups"], obj["separation"],
        )
    technical = _technical_checks(obj, failure_report, separation_report)
    mode = (
        "SYNTHETIC_SIMULATION_PLUS_EVIDENCE"
        if obj["data_class"] == "SYNTHETIC_TEST_DATA"
        else "OPERATOR_CLAIMS_PLUS_EVIDENCE"
    )
    checks: list[dict[str, Any]] = []
    by_id: dict[str, dict[str, Any]] = {}
    for check_id, (name, pillar) in CHECK_DEFINITIONS.items():
        config = obj["checks"].get(check_id, {"evidence": []})
        evidence_status, evidence = _classify_evidence(config["evidence"])
        tech = technical[check_id]
        status = _combine(tech["technical_status"], evidence_status)
        record = {
            "id": check_id,
            "record_type": "PRUEFUNG",
            "name": name,
            "pillar": pillar,
            "criterion": tech["expected"],
            "evidence_type": "UNABHAENGIGE_REPRODUZIERBARE_EVIDENZ",
            "evidence_status": evidence_status,
            "evidence": evidence,
            "verification_mode": mode,
            "status": status,
            "status_scope": "NUR_SZENARIO_UND_BELEGSTRUKTUR",
            "technical_status": tech["technical_status"],
            "observed": tech["observed"],
            "expected": tech["expected"],
            "real_world_effect": "NICHT_GEPRUEFT",
            "limits": list(LIMITS),
        }
        checks.append(record)
        by_id[check_id] = record

    warnings: list[dict[str, Any]] = []
    independence_observed = technical["CHK-02"]["observed"]
    if technical["CHK-02"]["technical_status"] == "WARN":
        related = by_id["CHK-02"]
        warnings.append(_warning(
            "ODIN-POWER-001", "MACHTKONZENTRATION", "QUERSCHNITT",
            "OPEN_DISPUTE" if related["evidence_status"] == "OPEN_DISPUTE" else "WARN",
            independence_observed, "Eigenstaendige Entscheidungen und verstreute Datenquellen.",
            related["evidence_status"], related["evidence"], mode,
        ))
    small_not_full = [
        g["group_id"] for g in obj["groups"]
        if g["small_initiative"] and g["participation"] != "FULL"
    ]
    if small_not_full:
        related = by_id["CHK-06"]
        warnings.append(_warning(
            "ODIN-EXCLUSION-001", "AUSGRENZUNGSRISIKO", "QUERSCHNITT",
            "OPEN_DISPUTE" if related["evidence_status"] == "OPEN_DISPUTE" else "WARN",
            {"small_initiatives_not_full": small_not_full},
            "Kleine Initiativen haben volle Beteiligung.",
            related["evidence_status"], related["evidence"], mode,
        ))
    funding_not_public = [
        g["group_id"] for g in obj["groups"] if g["funding_visibility"] != "PUBLIC"
    ]
    related = by_id["CHK-05"]
    if funding_not_public or related["status"] != "PASS":
        if related["status"] == "OPEN_DISPUTE":
            warning_status = "OPEN_DISPUTE"
        elif related["status"] == "NICHT_GEPRUEFT":
            warning_status = "NICHT_GEPRUEFT"
        else:
            warning_status = "WARN"
        warnings.append(_warning(
            "ODIN-FUNDING-001", "FINANZTRANSPARENZ_NICHT_GEPRUEFT", "MINDESTRAHMEN",
            warning_status,
            {"groups_not_public": funding_not_public, "check_status": related["status"]},
            "Sichtbare Finanzierung und geklaerte Beleglage; keine Schuldzuweisung aus fehlenden Daten.",
            related["evidence_status"], related["evidence"], mode,
        ))

    counts = {status: 0 for status in STATUSES}
    warning_counts = {status: 0 for status in STATUSES}
    for record in checks:
        counts[record["status"]] += 1
    for record in warnings:
        warning_counts[record["status"]] += 1
    all_records = checks + warnings
    if any(r["status"] == "FAIL" for r in checks):
        overall = "FAIL"
    elif any(r["status"] == "OPEN_DISPUTE" for r in all_records):
        overall = "OPEN_DISPUTE"
    elif any(r["status"] == "WARN" for r in all_records):
        overall = "WARN"
    elif any(r["status"] == "NICHT_GEPRUEFT" for r in all_records):
        overall = "NICHT_GEPRUEFT"
    else:
        overall = "PASS_STRUCTURAL_ONLY"

    return {
        "schema": OUTPUT_SCHEMA,
        "scenario_id": obj["scenario_id"],
        "scenario_class": obj["data_class"],
        "overall_status": overall,
        "real_world_effect": "NICHT_GEPRUEFT",
        "checks": checks,
        "warnings": warnings,
        "summary": {
            "checks_total": len(checks),
            "warnings_total": len(warnings),
            "checks_by_status": counts,
            "warnings_by_status": warning_counts,
        },
        "limits": list(LIMITS),
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Federale Resilienz V1.1: Offline-Szenario- und Evidence-Audit"
    )
    parser.add_argument("--scenario", required=True, help="Szenario-JSON (kein Netzzugriff)")
    parser.add_argument("--output", help="Optional: zusaetzlich JSON-Ergebnisdatei schreiben")
    args = parser.parse_args(argv)
    try:
        path = pathlib.Path(args.scenario)
        scenario = json.loads(path.read_text(encoding="utf-8"))
        report = audit_scenario(scenario)
        rendered = json.dumps(report, ensure_ascii=True, indent=2, sort_keys=True) + "\n"
        if args.output:
            pathlib.Path(args.output).write_text(rendered, encoding="utf-8")
    except (OSError, UnicodeDecodeError, json.JSONDecodeError, FederaleResilienzError) as exc:
        print(json.dumps({"status": "EINGABEFEHLER", "error": str(exc)}, ensure_ascii=True), file=sys.stderr)
        return 2
    print(rendered, end="")
    return 0 if report["overall_status"] == "PASS_STRUCTURAL_ONLY" else 1


if __name__ == "__main__":
    raise SystemExit(main())
