"""Pinnende Tests fuer SECURITY.md (Security-Policy, Issue #581-Umfeld)."""
from __future__ import annotations

import re
from pathlib import Path

DOC = Path(__file__).resolve().parents[1] / "SECURITY.md"


def _text() -> str:
    return DOC.read_text(encoding="utf-8")


def _norm() -> str:
    return re.sub(r"\s+", " ", _text())


def test_doc_exists_and_is_ascii_pure() -> None:
    _text().encode("ascii")


def test_no_credentials_rule() -> None:
    t = _norm()
    assert "Keine Zugangsdaten" in t
    assert "Tokens" in t


def test_rotation_rule_not_just_delete() -> None:
    t = _norm()
    assert "widerrufen und rotieren" in t
    assert "nicht nur im" in t
    assert "#239" in t


def test_fail_closed_rule() -> None:
    t = _norm()
    assert "niemals zu einem Merge" in t
    assert "UNKNOWN != PASS" in t


def test_private_reporting_and_betreiber_gate() -> None:
    t = _norm()
    assert "private vulnerability" in t
    assert "Betreiber-Aufgabe" in t


def test_references_existing_files() -> None:
    t = _text()
    assert "docs/V91-GLOBAL-DISARMAMENT-AND-SPACE-SECURITY.md" in t
    assert ".github/workflows/v91_security_baseline.yml" in t
