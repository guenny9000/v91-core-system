#!/usr/bin/env python3
"""
V91-SYSTEM-HEADER (AGATHON-SEALED v2.4)
---------------------------------------------------------------------
STATUS: ACTIVE | VERIFICATION: REQUIRED (CLAIM != EVIDENCE)
AXIOM: Schöpfung dient dem Erhalt, der Regeneration und der Zukunft.
---------------------------------------------------------------------
Daily report assembler (Tagesbericht-Standard, docs/V91-TAGESBERICHT-
STANDARD.md, PR #130): renders an A/B/C daily report fail-closed.

STANDARDSKRIPTE != BERICHTSBETRIEB: this module ASSEMBLES a report
from supplied artifacts when called; it runs no timer, no daemon and
claims no operating state (SCRIPTED != INSTALLED).

Fail-closed rules (UNKNOWN != PASS, CLAIM != EVIDENCE):

1. Teil A (global) and Teil B (local) entries pass ONLY with claim,
   source and date; anything else is REJECTED and collected, never
   silently dropped. An empty Teil A/B is honest and valid.
2. Teil C shows ONLY the checks that were supplied, each with its
   own head SHA. A check against a different SHA than the current
   repo head is marked STALE_HEAD, evidence for an older state.
3. CI status is GREEN only if every check is 'success' AND matches
   the current head. No checks supplied means UNKNOWN, never GREEN.
3a. GREEN additionally requires that NO check carries unknown_notes:
    visible UNKNOWN fields demote the status to AMBER, never GREEN.
4. The report labels itself: generated_by a script, no operating
   claims. No part of this report may be presented as a running
   system's output.
5. Teil D (WIRKUNG, Realrun) entries pass ONLY with claim, source,
   date AND ballast_abbau (WIRKUNG VOR AKTIVITAET, Wirk-Vertrag des
   REGIONAL-RESILIENCE-MONITORs, Abschnitt 7); wirk_id is an optional
   EvidenceReport reference, never a second data structure. An empty
   Teil D is honest UNKNOWN (REALRUN_UNKNOWN != REALRUN_PASS) and
   REQUIRES exactly one named checkable operator step (baseline or
   measurement point, Betreiber-Auftrag 28.11.2026). Oberste Norm:
   docs/V91-VERFASSUNG-RESSOURCENSCHUTZ.md V163.0.0 (Zero-Degradation,
   PR #652) - Teil D is checked against this constitution;
   NORM != IST (no global master daemon claims).
"""

from __future__ import annotations

ALLOWED_CHECK_CONCLUSIONS = ("success", "failure", "skipped", "cancelled")


class DailyReportError(Exception):
    """Raised when the report input is malformed."""


def _entry_ok(entry) -> bool:
    if not isinstance(entry, dict):
        return False
    for key in ("claim", "source", "date"):
        value = entry.get(key)
        if not isinstance(value, str) or not value.strip():
            return False
    return True


WIRK_ID_MUSTER = "V91-WIRK-"


def _wirk_id_ok(value) -> bool:
    """wirk_id ist NUR eine gueltige EvidenceReport-Referenz im
    dokumentierten Format V91-WIRK-NNNN (Ziffern, Kanon:
    docs/V91-GLOBAL-LOKAL-MANDAT.md Abschnitt 2). Jede andere
    Angabe ist keine Referenz, sondern eine Behauptung, und wird
    abgelehnt (KEINE_FIKTIVEN_NACHWEISE, CLAIM != EVIDENCE)."""
    if not isinstance(value, str):
        return False
    normalized = value.strip()
    ziffern = normalized[len(WIRK_ID_MUSTER):]
    return (normalized.startswith(WIRK_ID_MUSTER)
            and bool(ziffern)
            and all(c in "0123456789" for c in ziffern))


def _wirkung_ok(entry) -> bool:
    """Teil-D-Wirkungseintrag: claim/source/date PLUS ballast_abbau.

    WIRKUNG VOR AKTIVITAET (Wirk-Vertrag, REGIONAL-RESILIENCE-MONITOR
    Abschnitt 7): keine Massnahme ohne benannten
    Ballast-Abbau. Ein Eintrag ohne ballast_abbau ist keine Wirkung,
    sondern Aktivitaet, und wird REJECTED (fail-closed, nie still
    gedroppt). wirk_id (V91-WIRK-NNNN) ist eine optionale Referenz
    auf einen EvidenceReport-Datensatz - KEINE zweite Datenstruktur
    (NO_DUPLICATE_SYSTEMS); das dokumentierte Format wird geprueft,
    eine ungueltige Angabe ist KEINE Referenz (fail-closed).
    """
    if not _entry_ok(entry):
        return False
    ballast = entry.get("ballast_abbau")
    if not isinstance(ballast, str) or not ballast.strip():
        return False
    wirk_id = entry.get("wirk_id")
    if wirk_id is not None and not _wirk_id_ok(wirk_id):
        return False
    zero_deg = entry.get("zero_degradation")
    if zero_deg is not None and (not isinstance(zero_deg, str) or not zero_deg.strip()):
        return False
    return True


VERFASSUNG_NORM = {
    "dokument": "docs/V91-VERFASSUNG-RESSOURCENSCHUTZ.md",
    "version": "V163.0.0",
    "mandat": "Zero-Degradation",
    "rang": "OBERSTE NORM (PR #652)",
    "geltung": "NORM != IST",
}


def _operator_schritt_ok(value) -> bool:
    """Ein Operator-Schritt ist EIN konkreter pruefbarer Schritt.

    Betreiber-Auftrag 28.11./02.12. (REALRUN-WIRKUNG): Wenn Teil D
    keine belegbaren Wirkungen enthaelt, bleibt der Status ehrlich
    UNKNOWN (REALRUN_UNKNOWN != REALRUN_PASS) UND der Bericht benennt
    EINEN konkreten naechsten pruefbaren Operator-Schritt (Baseline
    oder Messpunkt). Ein Bericht ohne Wirkung und ohne Schritt ist
    unvollstaendig, kein ehrlicher Zustand (fail-closed).
    """
    return isinstance(value, str) and bool(value.strip())


def _check_ok(check) -> bool:
    if not isinstance(check, dict):
        return False
    name = check.get("name")
    head = check.get("head_sha")
    conclusion = check.get("conclusion")
    if not isinstance(name, str) or not name.strip():
        return False
    if not isinstance(head, str) or not head.strip():
        return False
    if conclusion not in ALLOWED_CHECK_CONCLUSIONS:
        return False
    unknown_notes = check.get("unknown_notes")
    if unknown_notes is not None and not (isinstance(unknown_notes, list) and all(
            isinstance(note, str) and note.strip() for note in unknown_notes)):
        return False
    return True


def assemble_daily_report(data) -> dict:
    """Assemble an honest A/B/C daily report. Fail closed."""
    if not isinstance(data, dict):
        raise DailyReportError("data must be a dict")

    violations: list[str] = []
    report_id = data.get("report_id")
    date = data.get("date")
    if not isinstance(report_id, str) or not report_id.strip():
        violations.append("report:report_id_missing")
    if not isinstance(date, str) or not date.strip():
        violations.append("report:date_missing")

    repo_head = data.get("repo_head_sha")
    if not isinstance(repo_head, str) or not repo_head.strip():
        violations.append("report:repo_head_sha_missing")

    teil_a_accepted: list[dict] = []
    for idx, entry in enumerate(data.get("global_entries", []) or []):
        if _entry_ok(entry):
            teil_a_accepted.append(
                {
                    "claim": entry["claim"].strip(),
                    "source": entry["source"].strip(),
                    "date": entry["date"].strip(),
                }
            )
        else:
            violations.append("teil_a:entry_rejected_no_claim_source_date:" + str(idx))

    teil_b_accepted: list[dict] = []
    for idx, entry in enumerate(data.get("local_entries", []) or []):
        if _entry_ok(entry):
            teil_b_accepted.append(
                {
                    "claim": entry["claim"].strip(),
                    "source": entry["source"].strip(),
                    "date": entry["date"].strip(),
                }
            )
        else:
            violations.append("teil_b:entry_rejected_no_claim_source_date:" + str(idx))

    next_step = data.get("local_next_step")
    if next_step is not None and (
        not isinstance(next_step, str) or not next_step.strip()
    ):
        violations.append("teil_b:empty_next_step_supplied")

    # Teil D: WIRKUNG (Realrun) - echte Welt-Verbesserung nur mit
    # belegtem Ballast-Abbau; ohne Eintraege bleibt der Status ehrlich
    # UNKNOWN (REALRUN_UNKNOWN != REALRUN_PASS; kein Behauptungsbetrieb).
    teil_d_accepted: list[dict] = []
    for idx, entry in enumerate(data.get("impact_entries", []) or []):
        # Formatpruefung VOR dem Verdikt: eine ungueltige wirk_id ist
        # KEINE EvidenceReport-Referenz und wird gesondert sichtbar
        # (nie still gedroppt, KEINE_FIKTIVEN_NACHWEISE).
        if isinstance(entry, dict):
            wirk_id = entry.get("wirk_id")
            if wirk_id is not None and not _wirk_id_ok(wirk_id):
                violations.append("teil_d:wirk_id_format_invalid:" + str(idx))
        if _wirkung_ok(entry):
            rendered = {
                "claim": entry["claim"].strip(),
                "source": entry["source"].strip(),
                "date": entry["date"].strip(),
                "ballast_abbau": entry["ballast_abbau"].strip(),
            }
            if entry.get("wirk_id"):
                rendered["wirk_id"] = entry["wirk_id"].strip()
            if entry.get("zero_degradation"):
                rendered["zero_degradation"] = entry["zero_degradation"].strip()
            teil_d_accepted.append(rendered)
        else:
            violations.append(
                "teil_d:wirkung_rejected_no_claim_source_date_ballast:" + str(idx)
            )
    realrun_status = "BELEGT" if teil_d_accepted else "UNKNOWN"

    # Betreiber-Auftrag REALRUN-WIRKUNG: bei UNKNOWN bleibt Teil D nur
    # dann ein vollstaendiger Bericht, wenn EIN konkreter pruefbarer
    # Operator-Schritt (Baseline/Messpunkt) benannt wird. Ein leerer
    # oder fehlender Schritt ist ein fail-closed Verstoess, kein PASS.
    operator_schritt = data.get("wirkung_operator_schritt")
    if operator_schritt is not None and not _operator_schritt_ok(operator_schritt):
        violations.append("teil_d:empty_operator_schritt_supplied")
        operator_schritt = None
    if realrun_status == "UNKNOWN" and operator_schritt is None:
        violations.append("teil_d:operator_schritt_fehlt_bei_realrun_unknown")

    checks_rendered: list[dict] = []
    for idx, check in enumerate(data.get("checks", []) or []):
        if not _check_ok(check):
            violations.append("teil_c:malformed_check:" + str(idx))
            continue
        rendered = {
            "name": check["name"].strip(),
            "head_sha": check["head_sha"].strip(),
            "conclusion": check["conclusion"],
        }
        unknown_notes = check.get("unknown_notes")
        if isinstance(unknown_notes, list) and unknown_notes:
            rendered["unknown_notes"] = [n for n in unknown_notes if isinstance(n, str) and n.strip()]
        if (
            isinstance(repo_head, str)
            and repo_head.strip()
            and rendered["head_sha"] != repo_head.strip()
        ):
            rendered["head_match"] = False
            rendered["stale_head"] = True
        else:
            rendered["head_match"] = True
            rendered["stale_head"] = False
        checks_rendered.append(rendered)

    if not checks_rendered:
        ci_status = "UNKNOWN"
    else:
        all_green = all(
            chk["conclusion"] == "success" and not chk["stale_head"]
            for chk in checks_rendered
        )
        has_unknown_notes = any(chk.get("unknown_notes") for chk in checks_rendered)
        if all_green and has_unknown_notes:
            ci_status = "AMBER"  # lokale Checks ok, aber UNKNOWN-Felder bleiben offen
        elif all_green:
            ci_status = "GREEN"
        else:
            ci_status = "RED"

    result = {
        "report_id": report_id if isinstance(report_id, str) else None,
        "date": date if isinstance(date, str) else None,
        "generated_by": (
            "controller.daily_report (SKRIPT != BETRIEB, kein laufender "
            "Berichtsbetrieb, SCRIPTED != INSTALLED)"
        ),
        "teil_a_global": teil_a_accepted,
        "teil_b_local": {
            "entries": teil_b_accepted,
            "next_step": next_step if isinstance(next_step, str) else None,
        },
        "teil_d_wirkung": {
            "entries": teil_d_accepted,
            "realrun_status": realrun_status,
            "operator_naechster_schritt": (
                operator_schritt.strip()
                if isinstance(operator_schritt, str) else None
            ),
            "verfassung": dict(VERFASSUNG_NORM),
            "hinweis": (
                "WIRKUNG VOR AKTIVITAET: Eintraege nur mit claim, source, "
                "date UND ballast_abbau; wirk_id referenziert optional einen "
                "EvidenceReport (keine zweite Datenstruktur). Ohne Eintraege "
                "bleibt der Status UNKNOWN (REALRUN_UNKNOWN != REALRUN_PASS) "
                "und EIN pruefbarer Operator-Schritt (Baseline/Messpunkt) "
                "ist Pflicht. Oberste Norm: Verfassung Ressourcenschutz "
                "V163.0.0 (Zero-Degradation-Mandat, PR #652); NORM != IST, "
                "kein globales Master-Daemon-Behaupten."
            ),
        },
        "teil_c_technical": {
            "repo_head_sha": repo_head if isinstance(repo_head, str) else None,
            "checks": checks_rendered,
            "ci_status": ci_status,
        },
        "violations": violations,
    }
    return result
