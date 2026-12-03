"""Tests for the opt-in strict receipt quorum path.

All verifiers are deterministic fakes. No provider API, network, credentials,
or execution bridge is used.
"""
from __future__ import annotations

import hashlib

import pytest

from controller.crypto_receipts import generate_signing_keypair
from controller.quorum_ledger import build_signed_vote
from controller.review_receipt import (
    VerifiedIndependence,
    build_review_receipt,
    evaluate_verified_ledger_reviews,
)

DIGEST = "a" * 64
POLICY = "policy-test-v1"
EPOCH = 4
NOW = 10_000


def make_world(names=("a", "b")):
    agents = {}
    records = []
    receipts = []
    public_keys = {}
    for index, name in enumerate(names, start=1):
        private_key, public_key = generate_signing_keypair()
        public_keys[name] = public_key
        vote = build_signed_vote(
            name, DIGEST, EPOCH, index, True, NOW, POLICY, private_key
        )
        receipt = build_review_receipt(
            vote,
            provider="untrusted-disclosure-" + name,
            model="untrusted-model-label",
            stance="APPROVE",
            rationale="checked",
            evidence=["https://evidence.example/" + name],
            private_key=private_key,
        )
        agents[name] = (private_key, public_key, vote, receipt)
        records.append(vote)
        receipts.append(receipt)
    return agents, records, receipts, public_keys


def run_strict(records, receipts, public_keys, groups, resolver=None, verifier=None):
    def independence(receipt, claimant_public_key):
        if verifier is not None:
            return verifier(receipt, claimant_public_key)
        group_id = groups[receipt["agent_id"]]
        verifier_fingerprint = hashlib.sha256(
            ("independent-verifier:" + group_id).encode()
        ).hexdigest()
        return VerifiedIndependence(
            group_id=group_id,
            verifier_key_fingerprint=verifier_fingerprint,
            attestation_ref="https://attest.example/" + group_id,
        )

    def evidence(evidence_ref, receipt):
        if resolver is not None:
            return resolver(evidence_ref, receipt)
        return evidence_ref.startswith("https://evidence.example/")

    return evaluate_verified_ledger_reviews(
        records,
        receipts,
        public_keys,
        proposal_digest=DIGEST,
        epoch=EPOCH,
        now=NOW,
        expected_policy_version=POLICY,
        min_sequence_by_agent={name: 0 for name in public_keys},
        independence_verifier=independence,
        evidence_resolver=evidence,
    )


def test_two_verified_independent_groups_approve():
    _, records, receipts, keys = make_world()
    result = run_strict(records, receipts, keys, {"a": "host-a:model-a", "b": "host-b:model-b"})
    assert result["decision"] == "APPROVED_FOR_DOCUMENTATION"
    assert len(result["approved_sources"]) == 2
    assert result["authorization"].startswith("NONE")


def test_same_verified_group_counts_only_once():
    _, records, receipts, keys = make_world()
    result = run_strict(records, receipts, keys, {"a": "same-runtime", "b": "same-runtime"})
    assert result["decision"] == "NO_QUORUM"
    assert len(result["approved_sources"]) == 1


def test_one_bad_evidence_item_voids_the_entire_group():
    _, records, receipts, keys = make_world(("a", "b", "c"))
    receipts[1]["evidence"] = ["https://evidence.example/bad"]
    # Re-sign the modified disclosure so the test isolates resolver behavior.
    from controller.review_receipt import build_review_receipt
    receipts[1] = build_review_receipt(
        records[1], provider="provider-b", model="model-b", stance="APPROVE",
        rationale="checked", evidence=["https://evidence.example/bad"],
        private_key=_[0]["b"][0],
    )
    result = run_strict(
        records, receipts, keys,
        {"a": "shared-group", "b": "shared-group", "c": "other-group"},
        resolver=lambda ref, receipt: not ref.endswith("/bad"),
    )
    assert result["decision"] == "NO_QUORUM"
    assert "shared-group" in result["unknown_independence_groups"]
    assert len(result["approved_sources"]) == 1


@pytest.mark.parametrize("bad_result", [None, "ok", 1, object()])
def test_evidence_resolver_must_return_exact_true(bad_result):
    _, records, receipts, keys = make_world()
    result = run_strict(
        records, receipts, keys, {"a": "group-a", "b": "group-b"},
        resolver=lambda _ref, _receipt: bad_result,
    )
    assert result["decision"] == "NO_QUORUM"
    assert result["approved_sources"] == []


def test_evidence_resolver_exception_fails_closed():
    _, records, receipts, keys = make_world()

    def broken(_ref, _receipt):
        raise OSError("resolver unavailable")

    result = run_strict(records, receipts, keys, {"a": "group-a", "b": "group-b"}, resolver=broken)
    assert result["decision"] == "NO_QUORUM"


def test_self_verification_is_rejected():
    _, records, receipts, keys = make_world()

    def self_verifier(receipt, public_key):
        return VerifiedIndependence(
            group_id="claimed-" + receipt["agent_id"],
            verifier_key_fingerprint=hashlib.sha256(public_key).hexdigest(),
            attestation_ref="https://attest.example/self",
        )

    result = run_strict(
        records, receipts, keys, {"a": "group-a", "b": "group-b"},
        verifier=self_verifier,
    )
    assert result["decision"] == "NO_QUORUM"
    assert any("self-verification is forbidden" in item for item in result["invalid_reasons"])


def test_order_invariance_including_grouped_receipts():
    _, records, receipts, keys = make_world(("a", "b", "c"))
    groups = {"a": "group-a", "b": "group-a", "c": "group-c"}
    forward = run_strict(records, receipts, keys, groups)
    backward = run_strict(list(reversed(records)), list(reversed(receipts)), keys, groups)
    assert forward == backward


def test_conflicting_stances_void_the_whole_verified_group():
    agents, records, receipts, keys = make_world(("a", "b"))
    from controller.review_receipt import build_review_receipt
    private_b, _, vote_b, _ = agents["b"]
    records[1] = build_signed_vote(
        "b", DIGEST, EPOCH, 2, False, NOW, POLICY, private_b
    )
    receipts[1] = build_review_receipt(
        records[1], provider="provider-b", model="model-b", stance="REJECT",
        rationale="checked", evidence=["https://evidence.example/b"],
        private_key=private_b,
    )
    result = run_strict(records, receipts, keys, {"a": "shared", "b": "shared"})
    assert result["decision"] == "NO_QUORUM"
    assert result["voided_independence_groups"] == ["shared"]


def test_missing_verifier_is_configuration_failure():
    _, records, receipts, keys = make_world()
    with pytest.raises(Exception):
        evaluate_verified_ledger_reviews(
            records, receipts, keys,
            proposal_digest=DIGEST, epoch=EPOCH, now=NOW,
            expected_policy_version=POLICY,
            min_sequence_by_agent={"a": 0, "b": 0},
            independence_verifier=None,
            evidence_resolver=lambda _ref, _receipt: True,
        )
