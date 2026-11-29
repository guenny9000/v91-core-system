"""
V91-SYSTEM-HEADER (AGATHON-SEALED v2.4)
---------------------------------------------------------------------
STATUS: ACTIVE | VERIFICATION: REQUIRED (CLAIM != EVIDENCE)
AXIOM: Schöpfung dient dem Erhalt, der Regeneration und der Zukunft.
---------------------------------------------------------------------
Rotations-Fahrplan: Fristen-Ueberwachung und Freigabe-Ablauf fuer
Schluesselrotation. REUSE (NO_DUPLICATE_SYSTEMS): Der eigentliche
Rotations-Vertrag bleibt ALLEIN in v99/security/key_rotation.py
(rotate_key: Freigabe-Zwang, Widerruf erst nach activate, alter
Schluessel bleibt bei jedem Fehlschlag unangetastet). Dieses Modul
fuegt NUR hinzu: Fristen-Bewertung (OK/DUE/OVERDUE/UNKNOWN),
deterministischen Plan-Bericht und die Verkabelung State -> Vertrags-
Aufruf mit injizierten Adaptern (offline testbar, kein Netz).

Ehrliche Grenzen (bindend):
- PLAN != VOLLZUG: Der Bericht plant und meldet, er dreht nichts.
- KEIN DAEMON (SCRIPTED != INSTALLED): Nichts hier rotiert von selbst;
  der Office-Agent (oder der Betreiber) ruft den Fahrplan auf.
- STATE != WAHRHEIT: last_rotated_at ist eine Betreiber-/Agenten-
  ANGABE in einer lokalen Datei, nicht gegen einen Provider geprueft
  (ANGABE != NACHWEIS, UNKNOWN != PASS).
- ECHTE PROVIDER-CREDENTIALS bleiben Operator-Arbeit (#239-Rotation
  NUR_BETREIBER, SELECTION != ROTATION aus provider_rotation.py):
  Dieses Modul ruft NUR vom Aufrufer injizierte Adapter auf und
  beruehrt keine fremden Konten.
- Ohne ausdrueckliche Freigabe (approved=True) geschieht NICHTS
  (FREIGABE != BERECHTIGUNG, REQUEST != AUTHORIZATION).
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from v99.security.key_rotation import rotate_key

STATUS_OK = "OK"
STATUS_DUE = "DUE"
STATUS_OVERDUE = "OVERDUE"
STATUS_UNKNOWN = "UNKNOWN"
RESULT_APPROVAL_REQUIRED = "APPROVAL_REQUIRED"
RESULT_ROTATED = "ROTATION_SUCCESSFUL"
RESULT_PENDING = "OLD_KEY_REVOCATION_PENDING"

_KEY_NAME_RE = re.compile(r"^[A-Za-z0-9_.-]{1,64}$")
MAX_AGE_DAYS_MIN = 1
MAX_AGE_DAYS_MAX = 3650
LEAD_DAYS_MIN = 0
LEAD_DAYS_MAX = 365


class FahrplanError(RuntimeError):
    """Eingabe unbrauchbar; fail-closed, kein erfundener Status."""


def _parse_utc(value: Any, field: str) -> datetime:
    if not isinstance(value, str) or not value:
        raise FahrplanError(f"{field} must be an ISO-8601 UTC string.")
    try:
        parsed = datetime.fromisoformat(value)
    except ValueError as exc:
        raise FahrplanError(f"{field} is not ISO-8601.") from exc
    if parsed.tzinfo is None:
        raise FahrplanError(f"{field} must carry a UTC offset.")
    return parsed.astimezone(timezone.utc)


def _validate_key_record(record: Any, index: int) -> dict[str, Any]:
    if not isinstance(record, dict):
        raise FahrplanError(f"keys[{index}] must be an object.")
    name = record.get("name")
    if not isinstance(name, str) or not _KEY_NAME_RE.match(name):
        raise FahrplanError(f"keys[{index}].name invalid (1-64 of A-Za-z0-9_.-).")
    provider = record.get("provider")
    if not isinstance(provider, str) or not provider:
        raise FahrplanError(f"keys[{index}].provider must be a non-empty string.")
    if "max_age_days" in record:
        max_age = record["max_age_days"]
        if not isinstance(max_age, int) or isinstance(max_age, bool):
            raise FahrplanError(f"keys[{index}].max_age_days must be an int.")
        if not (MAX_AGE_DAYS_MIN <= max_age <= MAX_AGE_DAYS_MAX):
            raise FahrplanError(f"keys[{index}].max_age_days out of range.")
    if "last_rotated_at" in record:
        _parse_utc(record["last_rotated_at"], f"keys[{index}].last_rotated_at")
    return record


def load_state(path: str | Path) -> dict[str, Any]:
    """Fahrplan-State laden und fail-closed validieren."""
    file_path = Path(path)
    if not file_path.is_file():
        raise FahrplanError(f"state file not found: {file_path}")
    try:
        raw = file_path.read_text(encoding="utf-8")
        state = json.loads(raw)
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise FahrplanError(f"state file unreadable: {exc}") from exc
    if not isinstance(state, dict) or not isinstance(state.get("keys"), list):
        raise FahrplanError("state must be an object with a 'keys' array.")
    if not state["keys"]:
        raise FahrplanError("state.keys must not be empty.")
    seen: set[str] = set()
    for index, record in enumerate(state["keys"]):
        _validate_key_record(record, index)
        if record["name"] in seen:
            raise FahrplanError(f"duplicate key name: {record['name']}")
        seen.add(record["name"])
    return state


def _validate_lead_days(lead_days: int) -> None:
    if not isinstance(lead_days, int) or isinstance(lead_days, bool):
        raise FahrplanError("lead_days must be an int.")
    if not (LEAD_DAYS_MIN <= lead_days <= LEAD_DAYS_MAX):
        raise FahrplanError("lead_days out of range.")


def assess_key(record: dict[str, Any], *, now: datetime, lead_days: int) -> dict[str, Any]:
    """EINEN Schluessel bewerten. Fehlende Angaben bleiben UNKNOWN."""
    _validate_lead_days(lead_days)
    if "max_age_days" in record:
        max_age = record["max_age_days"]
        if not isinstance(max_age, int) or isinstance(max_age, bool):
            raise FahrplanError("max_age_days must be an int.")
        if not (MAX_AGE_DAYS_MIN <= max_age <= MAX_AGE_DAYS_MAX):
            raise FahrplanError("max_age_days out of range.")
    entry: dict[str, Any] = {
        "name": record["name"],
        "provider": record["provider"],
        "status": STATUS_UNKNOWN,
        "days_until_due_raw": None,
        "reason": "last_rotated_at or max_age_days missing (UNKNOWN != PASS)",
    }
    if "last_rotated_at" not in record or "max_age_days" not in record:
        return entry
    last = _parse_utc(record["last_rotated_at"], "last_rotated_at")
    due_at = last + timedelta(days=record["max_age_days"])
    days_raw = round((due_at - now.astimezone(timezone.utc)).total_seconds() / 86400.0, 2)
    entry["days_until_due_raw"] = days_raw
    if days_raw < 0:
        entry["status"] = STATUS_OVERDUE
        entry["reason"] = "due date is in the past (Angabe, nicht gegen Provider geprueft)"
    elif days_raw <= lead_days:
        entry["status"] = STATUS_DUE
        entry["reason"] = f"due within {lead_days} days lead window"
    else:
        entry["status"] = STATUS_OK
        entry["reason"] = "inside max age (Angabe, nicht gegen Provider geprueft)"
    return entry


def plan(state: dict[str, Any], *, now: datetime, lead_days: int = 7) -> dict[str, Any]:
    """Deterministischer Fahrplan-Bericht ueber alle Schluessel."""
    _validate_lead_days(lead_days)
    entries = [assess_key(record, now=now, lead_days=lead_days) for record in state["keys"]]
    counts = {STATUS_OK: 0, STATUS_DUE: 0, STATUS_OVERDUE: 0, STATUS_UNKNOWN: 0}
    for entry in entries:
        counts[entry["status"]] += 1
    return {
        "schema": "v91.rotation_fahrplan.v1",
        "generated_at": now.astimezone(timezone.utc).isoformat(),
        "lead_days": lead_days,
        "counts": counts,
        "keys": entries,
        "hint": "PLAN != VOLLZUG: rotation requires explicit approval and an injected provider adapter",
    }


def run_rotation(
    state: dict[str, Any],
    *,
    name: str,
    provider_adapter: Any,
    secret_store: Any,
    approved: bool = False,
    now: datetime | None = None,
) -> str:
    """Freigabe-Ablauf fuer EINEN Schluessel; delegiert an rotate_key.

    Ohne approved passiert NICHTS (kein Adapter-Aufruf, keine State-
    Aenderung). Der Rotations-Vertrag selbst (Widerruf erst nach
    activate, alter Schluessel bei Fehlschlag unangetastet) bleibt
    allein in v99/security/key_rotation.py.
    """
    if not isinstance(name, str) or not _KEY_NAME_RE.match(name):
        raise FahrplanError("name invalid (1-64 of A-Za-z0-9_.-).")
    record = next((r for r in state["keys"] if r.get("name") == name), None)
    if record is None:
        raise FahrplanError(f"unknown key: {name}")
    if not approved:
        return RESULT_APPROVAL_REQUIRED
    if provider_adapter is None or secret_store is None:
        raise FahrplanError("provider_adapter and secret_store must be injected by the caller.")
    result = rotate_key(provider_adapter, secret_store, name, approved=True)
    if result == RESULT_ROTATED:
        stamp = (now or datetime.now(timezone.utc)).astimezone(timezone.utc)
        record["last_rotated_at"] = stamp.isoformat()
    # PENDING und jeder Fehlschlag aendern last_rotated_at NICHT:
    # nur ein belegter Erfolg zaehlt als rotiert (CLAIM != EVIDENCE).
    return result


def _cli() -> int:
    parser = argparse.ArgumentParser(description="V91 Rotations-Fahrplan (PLAN != VOLLZUG)")
    parser.add_argument("--state", required=True, help="path to state JSON")
    parser.add_argument("--lead-days", type=int, default=7)
    parser.add_argument("--rotate", help="key name to rotate (requires --approved and injected adapter code)")
    parser.add_argument("--approved", action="store_true", help="explicit approval for ONE rotation")
    parser.add_argument("--report", help="write plan JSON to this path")
    args = parser.parse_args()
    try:
        state = load_state(args.state)
        now = datetime.now(timezone.utc)
        if args.rotate:
            print("NOTE: CLI rotation requires a caller-injected provider adapter; "
                  "the CLI reports the plan and refuses silent rotations (PLAN != VOLLZUG).")
            if args.rotate not in {r["name"] for r in state["keys"]}:
                raise FahrplanError(f"unknown key: {args.rotate}")
            if args.approved:
                print("APPROVAL_PRESENT_BUT_NO_ADAPTER: no provider adapter in CLI mode; "
                      "nothing rotated (SCRIPTED != INSTALLED).")
            else:
                print("APPROVAL_REQUIRED: nothing rotated.")
            report = plan(state, now=now, lead_days=args.lead_days)
            print(json.dumps(report, sort_keys=True, indent=2))
            return 1
        report = plan(state, now=now, lead_days=args.lead_days)
        text = json.dumps(report, sort_keys=True, indent=2)
        print(text)
        if args.report:
            Path(args.report).write_text(text + "\n", encoding="utf-8")
        over = report["counts"][STATUS_OVERDUE]
        due = report["counts"][STATUS_DUE]
        return 0 if (over == 0 and due == 0) else 1
    except FahrplanError as exc:
        print(f"FAHRPLAN_ERROR: {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(_cli())
