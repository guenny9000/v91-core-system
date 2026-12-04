"""Tests for the Betreiber verifier registry (trust clamp on the V2 quorum path).

All verifiers and resolvers are deterministic fakes (SYNTHETIC_TEST_DATA).
No network, no provider API, no credentials. Files only via tempfile.
The fakes prove the CLAMP, not real independence (CLAIM != EVIDENCE).
"""
from __future__ import annotations

import hashlib
import json
import os

from controller.crypto_receipts import generate_signing_keypair
from controller.quorum_ledger import build_signed_vote
from controller.review_receipt import (
    VerifiedIndependence,
    build_review_receipt,
)
from controller.verified_quorum_trust import (
    BetreiberVerifierRegistry,
    VerifierTrustError,
    evaluate_betreiber_verified_ledger_reviews,
)

DIGEST = "b" * 64
POLICY = "policy-test-v1"
EPOCH = 5
NOW = 20_000

FAKE_VERIFIER_KEY_SEEDS = ("verifier-alpha", "verifier-beta")


def _fingerprint(seed: str) -> str:
    return hashlib.sha256(("verifier-key:" + seed).encode()).hexdigest()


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
            provider="disclosure-" + name,
            model="model-" + name,
            stance="APPROVE",
            rationale="checked",
            evidence=["https://evidence.example/" + name],
            private_key=private_key,
        )
        agents[name] = (private_key, public_key, vote, receipt)
        records.append(vote)
        receipts.append(receipt)
    return agents, records, receipts, public_keys


def make_verifier(groups, fingerprint_by_agent, attestation_seed="attest"):
    def independence(receipt, claimant_public_key):
        group_id = groups[receipt["agent_id"]]
        return VerifiedIndependence(
            group_id=group_id,
            verifier_key_fingerprint=fingerprint_by_agent[receipt["agent_id"]],
            attestation_ref="https://attest.example/" + attestation_seed,
        )

    return independence


def run_betreiber(records, receipts, public_keys, groups, fingerprints, resolver=None):
    fingerprint_by_agent = {
        name: _fingerprint(FAKE_VERIFIER_KEY_SEEDS[0] if i == 0 else FAKE_VERIFIER_KEY_SEEDS[1])
        for i, name in enumerate(public_keys)
    }
    verifier = make_verifier(groups, fingerprint_by_agent)
    return evaluate_betreiber_verified_ledger_reviews(
        records,
        receipts,
        public_keys,
        proposal_digest=DIGEST,
        epoch=EPOCH,
        now=NOW,
        expected_policy_version=POLICY,
        min_sequence_by_agent={name: 0 for name in public_keys},
        independence_verifier=verifier,
        evidence_resolver=resolver or (lambda ref, receipt: ref.startswith("https://evidence.example/")),
        verifier_registry=BetreiberVerifierRegistry.from_fingerprints(fingerprints),
    )


def test_empty_registry_fails_closed():
    try:
        BetreiberVerifierRegistry.from_fingerprints([])
    except VerifierTrustError:
        return
    raise AssertionError("empty registry must fail closed")


def test_malformed_fingerprint_rejected():
    try:
        BetreiberVerifierRegistry.from_fingerprints(["z" * 64])
    except VerifierTrustError:
        return
    raise AssertionError("malformed fingerprint must fail closed")


def test_config_file_roundtrip_and_fail_closed():
    import tempfile

    good = [_fingerprint(seed) for seed in FAKE_VERIFIER_KEY_SEEDS]
    with tempfile.TemporaryDirectory() as tmp:
        path = os.path.join(tmp, "registry.json")
        with open(path, "w", encoding="utf-8") as handle:
            json.dump({"verifier_key_fingerprints": good}, handle)
        registry = BetreiberVerifierRegistry.from_config_file(path)
        assert registry.fingerprints == frozenset(good)
        empty_path = os.path.join(tmp, "empty.json")
        with open(empty_path, "w", encoding="utf-8") as handle:
            json.dump({"verifier_key_fingerprints": []}, handle)
        try:
            BetreiberVerifierRegistry.from_config_file(empty_path)
        except VerifierTrustError:
            return
    raise AssertionError("empty config file must fail closed")


def test_registered_verifiers_reach_quorum():
    fingerprints = [_fingerprint(seed) for seed in FAKE_VERIFIER_KEY_SEEDS]
    _, records, receipts, keys = make_world()
    result = run_betreiber(
        records, receipts, keys,
        {"a": "host-a:model-a", "b": "host-b:model-b"},
        fingerprints,
    )
    assert result["decision"] == "APPROVED_FOR_DOCUMENTATION"
    assert len(result["approved_sources"]) == 2
    assert result["authorization"].startswith("NONE")
    trust = result["trust"]
    assert trust["proofs_accepted"] == 2
    assert trust["proofs_rejected_unregistered"] == 0
    assert trust["registry_fingerprints"] == sorted(fingerprints)


def test_unregistered_verifier_yields_no_quorum():
    # Both attestations are vouched by fingerprints the operator never registered.
    fingerprints = [_fingerprint("some-other-verifier")]
    _, records, receipts, keys = make_world()
    result = run_betreiber(
        records, receipts, keys,
        {"a": "host-a:model-a", "b": "host-b:model-b"},
        fingerprints,
    )
    assert result["decision"] == "NO_QUORUM"
    assert result["approved_sources"] == []
    assert result["trust"]["proofs_rejected_unregistered"] == 2


def test_mixed_registration_stays_no_quorum():
    # Only one of two attestations is registered: one trusted source is not a quorum.
    fingerprints = [_fingerprint(FAKE_VERIFIER_KEY_SEEDS[0])]
    _, records, receipts, keys = make_world()
    result = run_betreiber(
        records, receipts, keys,
        {"a": "host-a:model-a", "b": "host-b:model-b"},
        fingerprints,
    )
    assert result["decision"] == "NO_QUORUM"
    assert result["trust"]["proofs_accepted"] == 1
    assert result["trust"]["proofs_rejected_unregistered"] == 1


def test_http_evidence_ref_rejected_in_betreiber_mode():
    agents, records, receipts, keys = make_world()
    from controller.review_receipt import build_review_receipt

    receipts[1] = build_review_receipt(
        records[1], provider="disclosure-b", model="model-b", stance="APPROVE",
        rationale="checked", evidence=["http://evidence.example/insecure"],
        private_key=agents["b"][0],
    )
    fingerprints = [_fingerprint(seed) for seed in FAKE_VERIFIER_KEY_SEEDS]
    result = run_betreiber(
        records, receipts, keys,
        {"a": "host-a:model-a", "b": "host-b:model-b"},
        fingerprints,
    )
    assert result["decision"] == "NO_QUORUM"
    assert result["trust"]["evidence_refs_rejected"] >= 1


def test_iterable_registry_accepted():
    # A plain fingerprint collection is converted, a string is not.
    fingerprints = [_fingerprint(seed) for seed in FAKE_VERIFIER_KEY_SEEDS]
    _, records, receipts, keys = make_world()
    result = run_betreiber(
        records, receipts, keys,
        {"a": "host-a:model-a", "b": "host-b:model-b"},
        tuple(fingerprints),
    )
    assert result["decision"] == "APPROVED_FOR_DOCUMENTATION"
    try:
        evaluate_betreiber_verified_ledger_reviews(
            records, receipts, keys,
            proposal_digest=DIGEST, epoch=EPOCH, now=NOW,
            expected_policy_version=POLICY,
            min_sequence_by_agent={"a": 0, "b": 0},
            independence_verifier=lambda r, k: None,
            evidence_resolver=lambda ref, receipt: True,
            verifier_registry="not-a-registry",
        )
    except VerifierTrustError:
        return
    raise AssertionError("string registry must fail closed")


def test_module_pins_no_duplicate_quorum():
    # The clamp must delegate to the existing strict evaluator, not re-implement it.
    import controller.verified_quorum_trust as module
    import inspect

    source = inspect.getsource(module)
    assert "evaluate_verified_ledger_reviews(" in source
    assert "KEINE zweite" in source or "NO_DUPLICATE" in source
    assert "GUELTIGKEIT != VERTRAUEN" in source


def test_trust_section_documents_boundaries():
    fingerprints = [_fingerprint(seed) for seed in FAKE_VERIFIER_KEY_SEEDS]
    _, records, receipts, keys = make_world()
    result = run_betreiber(
        records, receipts, keys,
        {"a": "host-a:model-a", "b": "host-b:model-b"},
        fingerprints,
    )
    trust = result["trust"]
    assert trust["schema"] == "v91.verifier_trust.v1"
    assert trust["evidence_requirement"] == "https_ref_plus_exact_true"
    assert "EVALUATION != AUTHORIZATION" in trust["trust_boundary"]
