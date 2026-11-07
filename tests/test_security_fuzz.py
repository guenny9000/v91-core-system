"""Unit tests for Continuous Security Fuzzing & Hardening Harness (Phase 7)."""
import pytest

from controller.security_fuzz import (
    fuzz_crypto_signatures,
    fuzz_lease_lock_fencing,
    fuzz_resource_admission_boundaries,
    run_full_security_fuzz,
)


def test_fuzz_crypto_signatures():
    report = fuzz_crypto_signatures(iterations=20)
    assert report["status"] == "PASSED"
    assert report["passed"] >= 1
    assert report["refused"] == 40  # 20 corrupt sigs + 20 corrupt keys


def test_fuzz_lease_lock_fencing():
    report = fuzz_lease_lock_fencing(iterations=20)
    assert report["status"] == "PASSED"
    assert report["refused"] == 20


def test_fuzz_resource_admission_boundaries():
    report = fuzz_resource_admission_boundaries(iterations=20)
    assert report["status"] == "PASSED"
    assert report["refused"] == 40


def test_run_full_security_fuzz():
    report = run_full_security_fuzz(iterations_per_category=10)
    assert report["verdict"] == "VERIFIED_SECURE"
    assert report["fail_closed"] is True
    assert "crypto_signatures" in report["details"]
    assert "lease_fencing" in report["details"]
    assert "resource_admission" in report["details"]
