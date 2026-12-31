"""Pins for the CI-Fail-Reporter workflow (31.12.2026).

Stewards cannot read CI logs through the API, so a red pipeline was only
visible by trial (the 31.12. morning run lost about an hour to a transient
red head). The reporter workflow posts failed job names and URLs as a PR
comment. These pins keep it minimal, safe and idempotent.
ASCII only, stdlib only, no network.
"""
import re
from pathlib import Path

WF = Path(".github/workflows/ci-fail-report.yml")
DOC = Path("docs/V91-CI-FAIL-REPORTER-2026-12-31.md")


def _text(p):
    assert p.exists(), f"fehlt: {p}"
    t = p.read_text(encoding="utf-8")
    t.encode("ascii")
    return t


def test_workflow_exists_ascii_and_triggers_on_completed_runs():
    t = _text(WF)
    assert "workflow_run:" in t
    assert "types: [completed]" in t
    assert '"v91 Audit Pipeline"' in t


def test_only_failure_conclusion_is_reported():
    t = _text(WF)
    assert "github.event.workflow_run.conclusion == 'failure'" in t


def test_minimal_permissions_no_write_all():
    t = _text(WF)
    assert "pull-requests: write" in t
    assert "contents: read" in t
    assert "write-all" not in t


def test_no_third_party_actions_only_gh_cli():
    t = _text(WF)
    assert not re.search(r"^\s*uses:", t, re.M)


def test_token_from_secrets_only_and_no_log_download():
    t = _text(WF)
    assert "secrets.GITHUB_TOKEN" in t
    assert "/logs" not in t
    assert "gh pr comment" in t


def test_idempotency_marker_present():
    t = _text(WF)
    assert "CI-Fail-Report Run-ID" in t
    assert "grep -qF" in t


def test_no_secret_like_literals():
    t = _text(WF)
    assert not re.search(r"ghp_[A-Za-z0-9]{20,}", t)
    assert "BEGIN" not in t


def test_doc_exists_ascii_and_states_safety_rule():
    t = _text(DOC)
    assert "CI-Fail-Reporter" in t
    assert "workflow_run" in t
    assert "Log-Inhalte" in t
