#!/usr/bin/env python3
"""
V91-SYSTEM-HEADER (AGATHON-SEALED v2.4)
---------------------------------------------------------------------
STATUS: ACTIVE | VERIFICATION: REQUIRED (CLAIM != EVIDENCE)
AXIOM: Schöpfung dient dem Erhalt, der Regeneration und der Zukunft.
---------------------------------------------------------------------
Modulvertrag-Bridge (Issue #526-Rest): REUSE statt Neubau.

Ein validierter Modulvertrag (controller/module_contracts.py,
Issue #526) wird in die BESTEHENDEN maschinenpruefbaren Vertraege
ueberfuehrt:
- UAS-Record Schema 113.0.0 (controller/uas_record.py) und
- Evidence-Report (controller/evidence_report.py).

KEINE neue universelle Schnittstelle, KEIN zweites Ledger, KEIN
zweiter Status-Kanon. Ungueltige Modulvertraege werden fail-closed
NICHT konvertiert (CLAIM != EVIDENCE, UNKNOWN != PASS).

Ehrliche Grenzen (bewusst):
- BRIDGE != MESSUNG: die Konvertierung transportiert AUFRUFER_ANGABEN,
  sie belegt nichts Reales (SENSOR != ANGABE, FORM != MESSUNG).
- authorization.auth_verified bleibt False: die Form eines Feldes
  erteilt keine Rechte (SYNTAX_ERTEILT_KEINE_BERECHTIGUNG).
- WIRKUNG AUSSEN bleibt UNKNOWN.
"""
from __future__ import annotations

import argparse
import json
import pathlib
import sys
from typing import Any, Dict, List, Optional, Tuple

_HERE = pathlib.Path(__file__).resolve().parent
_ROOT = _HERE.parent
for _p in (str(_ROOT), str(_HERE)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from controller import evidence_report as er  # noqa: E402
from controller import module_contracts as mc  # noqa: E402
from controller import uas_record as uas  # noqa: E402

# Modulstatus (module_contracts) -> Lernblock-Status (evidence_report).
# NICHT VERFUEGBAR ist ein Modulstatus ohne Gegenpart im Lernblock und wird
# ehrlich auf NICHT GEPRÜFT abgebildet (nie auf BELEGT, nie auf PASS).
STATUS_MAP = {
    "BELEGT": "BELEGT",
    "IN ARBEIT": "IN ARBEIT",
    "VORSCHLAG": "VORSCHLAG",
    "UNKNOWN": "UNKNOWN",
    "NICHT VERFUEGBAR": "NICHT GEPRÜFT",
}


def _pruef_domaene(domaene: Any) -> str:
    if domaene not in mc.DOMAENEN:
        raise ValueError(f"domaene {domaene!r} unbekannt (erlaubt: {mc.DOMAENEN})")
    return domaene


def _rollback_objekt(vertrag: Dict[str, Any]) -> Dict[str, Any]:
    """Modulvertrag-Rollback-String -> UAS-113-Objekt {available, procedure}."""
    raw = vertrag.get("rollback")
    text = raw if isinstance(raw, str) and raw.strip() else "NOT_AVAILABLE"
    if text.strip().upper() == "NOT_AVAILABLE":
        return {"available": False, "procedure": "NOT_AVAILABLE (laut Modulvertrag)"}
    return {"available": True, "procedure": text}


def vertrag_zu_evidence_item(vertrag: Dict[str, Any], domaene: str) -> Dict[str, Any]:
    """Ueberfuehrt EINEN Modulvertrag in EIN evidence_report-Item (REUSE)."""
    _pruef_domaene(domaene)
    if not isinstance(vertrag, dict):
        raise ValueError("vertrag muss ein Objekt sein")
    quelle = vertrag.get("quelle") if isinstance(vertrag.get("quelle"), dict) else {}
    ref = quelle.get("referenz")
    evidence = [ref] if isinstance(ref, str) and ref.strip() else []
    status = STATUS_MAP.get(vertrag.get("status"), "NICHT GEPRÜFT")
    pruefung = vertrag.get("naechste_pruefung") if isinstance(vertrag.get("naechste_pruefung"), dict) else {}
    note = (
        f"domaene={domaene}; systemgrenze={vertrag.get('systemgrenze')}; "
        f"rollback={vertrag.get('rollback')}; naechste_pruefung={pruefung.get('schritt')} "
        f"(rolle={pruefung.get('rolle')}, datum={pruefung.get('datum')}); "
        "WIRKUNG AUSSEN UNKNOWN; BRIDGE != MESSUNG; AUFRUFER_ANGABE != BEWEIS"
    )
    claim = f"Modul {vertrag.get('module_id')} ({domaene}): {vertrag.get('ziel')}"
    return {"claim": claim, "status": status, "evidence": evidence, "note": note}


def vertrag_zu_evidence_report(
    vertrag: Dict[str, Any],
    domaene: str,
    producer: str = "v91-modulvertrag-bridge",
    created_at: Optional[str] = None,
    previous_checksum: Optional[str] = None,
) -> Dict[str, Any]:
    """Baut einen vollstaendigen, validierten evidence_report (fail-closed)."""
    item = vertrag_zu_evidence_item(vertrag, domaene)
    subject = f"Modulvertrag {vertrag.get('module_id')} ({domaene})"
    return er.build_report(
        producer=producer,
        subject=subject,
        items=[item],
        created_at=created_at,
        previous_checksum=previous_checksum,
    )


def vertrag_zu_uas_record(
    vertrag: Any,
    domaene: str,
    *,
    action_id: str,
    pr_ref: str,
    vibe_mark: str,
    commit_sha: str,
    ci_overall: str = "PASS",
    head_sha: Optional[str] = None,
    ci_check_names: Tuple[str, ...] = ("audit-checks", "governance-gate", "disarmament-tests"),
    drift_status: str = "NONE",
    heute: str = "2026-12-14",
) -> Tuple[bool, Optional[Dict[str, Any]], List[str]]:
    """Konvertiert einen VALIDIERTEN Modulvertrag in einen UAS-Record 113.0.0.

    Fail-closed: ungueltige Vertraege oder ungueltige Records werden
    NICHT ausgeliefert, sondern mit Befundliste verweigert.
    """
    _pruef_domaene(domaene)
    ok, befunde = mc.validiere_modul(vertrag, domaene, heute=heute)
    if not ok:
        return False, None, ["Modulvertrag ungueltig, keine Konvertierung (fail-closed):"] + befunde
    assert isinstance(vertrag, dict)
    quelle = vertrag.get("quelle") if isinstance(vertrag.get("quelle"), dict) else {}
    ref = quelle.get("referenz")
    evidence = [ref] if isinstance(ref, str) and ref.strip() else []
    messung = vertrag.get("messung") if isinstance(vertrag.get("messung"), dict) else {}
    pruefung = vertrag.get("naechste_pruefung") if isinstance(vertrag.get("naechste_pruefung"), dict) else {}
    checks = [
        {"name": name, "status": "PASS" if ci_overall == "PASS" else "UNKNOWN"}
        for name in ci_check_names
    ]
    ci_checks: Dict[str, Any] = {"overall_status": ci_overall, "checks": checks}
    if head_sha:
        ci_checks["head_sha"] = head_sha
    unknowns = ["WIRKUNG_AUSSEN_UNKNOWN"]
    if vertrag.get("baseline") == "UNKNOWN":
        unknowns.append("BASELINE_UNKNOWN")
    record = {
        "schema_version": "113.0.0",
        "action_id": action_id,
        "cycle_stage": "FEEDBACK",
        "hypothesis": (
            f"{vertrag.get('ziel')} | messung: {messung.get('groesse')} "
            f"[{messung.get('einheit')}] zeitraum={messung.get('zeitraum')}"
        ),
        "pr_and_vibe": {"pr_ref": pr_ref, "vibe_mark": vibe_mark, "commit_sha": commit_sha},
        "ci_checks": ci_checks,
        "drift": {"status": drift_status, "observed_count": 0, "threshold": 1},
        "follow_up_checks": [
            {
                "check_id": f"next-review-{vertrag.get('module_id')}",
                "description": str(pruefung.get("schritt", "")),
                "status": "OPEN",
                "owner": str(pruefung.get("rolle", "")),
            }
        ],
        "evidence": evidence,
        "unknowns": unknowns,
        "origin": {
            "actor_id": str(vertrag.get("module_id")),
            "actor_type": "AGENT",
            "source": "controller/module_contracts.py",
        },
        "authorization": {
            "auth_verified": False,
            "scope": "REPORT_ONLY_NO_ACTION",
            "credential_ref": "KEINE",
        },
        "risk_level": "LOW",
        "rollback": _rollback_objekt(vertrag),
    }
    rok, rerr = uas.validate_record(record)
    if not rok:
        return False, None, ["UAS-Record 113.0.0 ungueltig, keine Auslieferung:"] + rerr
    return True, record, []


def _self_check_fixture() -> Dict[str, Any]:
    return {
        "module_id": "MOD-ENERGIE-SELF",
        "ziel": "Versorgungssicherheit und Wirkungsgrad",
        "systemgrenze": "Hausanschluss V91-Knoten 1",
        "messung": {"groesse": "elektrische Energie", "einheit": "kWh",
                    "definition": "Zaehlerdifferenz", "zeitraum": "2026-12"},
        "quelle": {"referenz": "ledger::zaehler/2026-12", "zeitstempel": "2026-12-14T19:00:00Z",
                   "methode": "Zaehlerablesung", "rohdaten": "ledger::zaehler",
                   "unsicherheit": "+/-0.5%", "grenzen": "keine Pauschalisierung"},
        "status": "UNKNOWN",
        "autorisierung": {"rollen": ["BETREIBER"]},
        "baseline": "UNKNOWN",
        "ergebnis": {"e_gesamt_kwh": 100.0, "e_nutz_kwh": 40.0, "eta": 0.4},
        "nebenwirkungen": {"bekannt": "keine"},
        "rollback": "NOT_AVAILABLE",
        "naechste_pruefung": {"schritt": "echte Zaehlerdaten verbinden",
                              "rolle": "BETREIBER", "datum": "2027-01-31"},
    }


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(
        description="Modulvertrag-Bridge (Issue #526-Rest; REUSE uas_record 113 + evidence_report)"
    )
    parser.add_argument("--self-check", action="store_true",
                        help="synthetischer Fixture-Selbstcheck (SYNTHETIC_TEST_DATA != MESSUNG)")
    args = parser.parse_args(argv)
    if not args.self_check:
        print("usage: --self-check", file=sys.stderr)
        return 2
    vertrag = _self_check_fixture()
    ok, record, befunde = vertrag_zu_uas_record(
        vertrag, "energie", action_id="UAS-MOD-ENERGIE-SELF",
        pr_ref="PR#SELF", vibe_mark="VIBE-SELF", commit_sha="0" * 40,
    )
    report = vertrag_zu_evidence_report(
        vertrag, "energie", created_at="2026-12-14T19:00:00+00:00"
    )
    schlecht_ok, _, schlecht_befunde = vertrag_zu_uas_record(
        dict(vertrag, ergebnis={"e_gesamt_kwh": 100.0, "e_nutz_kwh": 40.0, "eta": 0.9}),
        "energie", action_id="UAS-MOD-ENERGIE-BAD",
        pr_ref="PR#SELF", vibe_mark="VIBE-SELF", commit_sha="0" * 40,
    )
    ergebnis = {
        "mechanismus": "getestet",
        "reale_messung": "NICHT_GEPRUEFT",
        "uas_record_ok": ok,
        "evidence_report_ok": report.get("schema_version") is not None,
        "widerspruch_verweigert": not schlecht_ok and bool(schlecht_befunde),
        "befunde": befunde,
    }
    print(json.dumps(ergebnis, indent=2))
    return 0 if ok and not schlecht_ok and report.get("schema_version") else 1


if __name__ == "__main__":
    raise SystemExit(main())
