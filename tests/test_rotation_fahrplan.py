"""
V91-SYSTEM-HEADER (AGATHON-SEALED v2.4)
---------------------------------------------------------------------
STATUS: ACTIVE | VERIFICATION: REQUIRED (CLAIM != EVIDENCE)
AXIOM: Schöpfung dient dem Erhalt, der Regeneration und der Zukunft.
---------------------------------------------------------------------
Tests fuer den Rotations-Fahrplan (REUSE v99/security/key_rotation).
Alle Adapter sind lokale Fakes (offline, deterministisch); kein Netz,
kein echter Provider, keine echten Credentials (SCRIPTED != RUNNING).
"""
from __future__ import annotations

import inspect
import json
import subprocess
import sys
import tempfile
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "controller"))

import rotation_fahrplan as rf


class FakeProvider:
    def __init__(self, status="HEALTHY", create=True, validate=True, revoke=True):
        self.status = status
        self.create_ok = create
        self.validate_ok = validate
        self.revoke_ok = revoke
        self.calls = []

    def check_status(self):
        self.calls.append("check_status")
        return self.status

    def create_replacement(self):
        self.calls.append("create_replacement")
        return "new-secret" if self.create_ok else ""

    def validate(self, secret):
        self.calls.append("validate")
        return self.validate_ok

    def revoke_old(self):
        self.calls.append("revoke_old")
        return self.revoke_ok


class FakeStore:
    def __init__(self, activate=True):
        self.activate_ok = activate
        self.stored = []

    def store(self, name, value):
        self.stored.append((name, value))

    def activate(self, name):
        return self.activate_ok


NOW = datetime(2026, 11, 29, 12, 0, 0, tzinfo=timezone.utc)


def _state(*keys):
    return {"keys": list(keys)}


def _key(name="github-main", provider="github", **extra):
    record = {"name": name, "provider": provider}
    record.update(extra)
    return record


_STATE_COUNTER = {"n": 0}

def _write_state(tmp_path, state):
    _STATE_COUNTER["n"] += 1
    path = tmp_path / f"state-{_STATE_COUNTER['n']}.json"
    path.write_text(json.dumps(state), encoding="utf-8")
    return path


def test_assess_ok_due_overdue_and_unknown():
    ok = rf.assess_key(_key(last_rotated_at="2026-11-01T00:00:00+00:00", max_age_days=90),
                       now=NOW, lead_days=7)
    due = rf.assess_key(_key(last_rotated_at="2026-10-01T00:00:00+00:00", max_age_days=60),
                        now=NOW, lead_days=7)
    overdue = rf.assess_key(_key(last_rotated_at="2026-10-01T00:00:00+00:00", max_age_days=30),
                            now=NOW, lead_days=7)
    unknown = rf.assess_key(_key(), now=NOW, lead_days=7)
    assert ok["status"] == rf.STATUS_OK
    assert due["status"] == rf.STATUS_DUE
    assert overdue["status"] == rf.STATUS_OVERDUE
    assert unknown["status"] == rf.STATUS_UNKNOWN and unknown["days_until_due_raw"] is None
    assert due["days_until_due_raw"] < 7 and due["days_until_due_raw"] >= 0


def test_assess_fail_closed_on_bad_input():
    for bad in (
        _key(last_rotated_at="nonsense", max_age_days=30),
        _key(last_rotated_at="2026-11-01T00:00:00", max_age_days=30),  # no offset
        _key(last_rotated_at="2026-11-01T00:00:00+00:00", max_age_days=True),
    ):
        try:
            rf.assess_key(bad, now=NOW, lead_days=7)
            raised = False
        except rf.FahrplanError:
            raised = True
        assert raised


def test_load_state_validates_fail_closed(tmp_path):
    good = _write_state(tmp_path, _state(_key(last_rotated_at="2026-11-01T00:00:00+00:00",
                                               max_age_days=90)))
    assert rf.load_state(good)["keys"][0]["name"] == "github-main"
    bad_cases = (
        {"keys": []},
        {"nokeys": 1},
        {"keys": [_key(name="bad name!")]},
        {"keys": [_key(), _key()]},  # duplicate
        {"keys": [_key(max_age_days=0)]},
        {"keys": [_key(max_age_days=99999)]},
        {"keys": [_key(last_rotated_at="not-a-date", max_age_days=30)]},
    )
    for state in bad_cases:
        path = _write_state(tmp_path, state)
        try:
            rf.load_state(path)
            raised = False
        except rf.FahrplanError:
            raised = True
        assert raised
    try:
        rf.load_state(tmp_path / "missing.json")
        raised = False
    except rf.FahrplanError:
        raised = True
    assert raised


def test_plan_counts_and_determinism():
    state = _state(
        _key(name="a", last_rotated_at="2026-11-01T00:00:00+00:00", max_age_days=90),
        _key(name="b", last_rotated_at="2026-10-01T00:00:00+00:00", max_age_days=60),
        _key(name="c", last_rotated_at="2026-10-01T00:00:00+00:00", max_age_days=30),
        _key(name="d"),
    )
    report1 = rf.plan(state, now=NOW, lead_days=7)
    report2 = rf.plan(state, now=NOW, lead_days=7)
    assert report1["counts"] == {"OK": 1, "DUE": 1, "OVERDUE": 1, "UNKNOWN": 1}
    assert json.dumps(report1, sort_keys=True) == json.dumps(report2, sort_keys=True)
    assert report1["schema"] == "v91.rotation_fahrplan.v1"


def test_rotation_without_approval_touches_nothing():
    provider = FakeProvider()
    store = FakeStore()
    state = _state(_key(last_rotated_at="2026-10-01T00:00:00+00:00", max_age_days=30))
    result = rf.run_rotation(state, name="github-main", provider_adapter=provider,
                            secret_store=store, approved=False, now=NOW)
    assert result == rf.RESULT_APPROVAL_REQUIRED
    assert provider.calls == [] and store.stored == []
    assert state["keys"][0]["last_rotated_at"] == "2026-10-01T00:00:00+00:00"


def test_rotation_with_approval_delegates_and_stamps_only_on_success():
    provider = FakeProvider()
    store = FakeStore()
    state = _state(_key(last_rotated_at="2026-10-01T00:00:00+00:00", max_age_days=30))
    result = rf.run_rotation(state, name="github-main", provider_adapter=provider,
                             secret_store=store, approved=True, now=NOW)
    assert result == rf.RESULT_ROTATED
    assert ("github-main", "new-secret") in store.stored
    assert provider.calls == ["check_status", "create_replacement", "validate", "revoke_old"]
    assert state["keys"][0]["last_rotated_at"] == NOW.isoformat()


def test_rotation_failures_keep_old_stamp():
    for provider, store, expected in (
        (FakeProvider(status="BROKEN"), FakeStore(), "PROVIDER_NOT_HEALTHY"),
        (FakeProvider(create=False), FakeStore(), "CREATION_FAILED"),
        (FakeProvider(validate=False), FakeStore(), "VALIDATION_FAILED"),
        (FakeProvider(), FakeStore(activate=False), "ACTIVATION_FAILED_OLD_KEY_RETAINED"),
        (FakeProvider(revoke=False), FakeStore(), rf.RESULT_PENDING),
    ):
        state = _state(_key(last_rotated_at="2026-10-01T00:00:00+00:00", max_age_days=30))
        result = rf.run_rotation(state, name="github-main", provider_adapter=provider,
                                 secret_store=store, approved=True, now=NOW)
        assert result == expected, expected
        assert state["keys"][0]["last_rotated_at"] == "2026-10-01T00:00:00+00:00"


def test_run_rotation_rejects_unknown_key_and_bad_name():
    state = _state(_key())
    try:
        rf.run_rotation(state, name="nope", provider_adapter=FakeProvider(),
                        secret_store=FakeStore(), approved=True)
        raised = False
    except rf.FahrplanError:
        raised = True
    assert raised
    try:
        rf.run_rotation(state, name="bad name!", provider_adapter=FakeProvider(),
                        secret_store=FakeStore(), approved=True)
        raised = False
    except rf.FahrplanError:
        raised = True
    assert raised
    # approved ohne Adapter bleibt fail-closed
    try:
        rf.run_rotation(state, name="github-main", provider_adapter=None,
                        secret_store=None, approved=True)
        raised = False
    except rf.FahrplanError:
        raised = True
    assert raised


def test_cli_plan_exit_codes(tmp_path):
    clean = _write_state(tmp_path, _state(
        _key(last_rotated_at="2026-11-01T00:00:00+00:00", max_age_days=90)))
    urgent = _write_state(tmp_path, _state(
        _key(last_rotated_at="2026-10-01T00:00:00+00:00", max_age_days=30)))
    broken = tmp_path / "broken.json"
    broken.write_text("{nope", encoding="utf-8")
    env = {**__import__("os").environ, "PYTHONPATH": str(ROOT)}
    def run(args):
        return subprocess.run([sys.executable, str(ROOT / "controller" / "rotation_fahrplan.py")] + args,
                              capture_output=True, text=True, env=env, cwd=str(ROOT))
    result = run(["--state", str(clean)])
    assert result.returncode == 0 and '"status": "OK"' in result.stdout
    result = run(["--state", str(urgent)])
    assert result.returncode == 1 and "OVERDUE" in result.stdout
    result = run(["--state", str(broken)])
    assert result.returncode == 2 and "FAHRPLAN_ERROR" in result.stderr
    result = run(["--state", str(urgent), "--rotate", "github-main"])
    assert result.returncode == 1 and "APPROVAL_REQUIRED" in result.stdout
    result = run(["--state", str(urgent), "--rotate", "github-main", "--approved"])
    assert result.returncode == 1 and "NO_ADAPTER" in result.stdout and "nothing rotated" in result.stdout


def test_module_contains_no_network_primitives():
    source = inspect.getsource(rf)
    for forbidden in ("import socket", "import requests", "urllib", "eval(", "exec(", "__import__"):
        assert forbidden not in source, f"forbidden primitive: {forbidden}"


def test_hint_marks_plan_not_vollzug():
    report = rf.plan(_state(_key()), now=NOW)
    assert "PLAN != VOLLZUG" in report["hint"]
    assert report["counts"][rf.STATUS_UNKNOWN] == 1  # UNKNOWN != PASS
