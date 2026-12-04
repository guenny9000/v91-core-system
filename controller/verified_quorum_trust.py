"""
V91-SYSTEM-HEADER (AGATHON-SEALED v2.4)
---------------------------------------------------------------------
STATUS: ACTIVE | VERIFICATION: REQUIRED (CLAIM != EVIDENCE)
AXIOM: Schöpfung dient dem Erhalt, der Regeneration und der Zukunft.
---------------------------------------------------------------------
Betreiber-Verifier-Registry fuer die strenge V2-Quorum-Pruefung
(PR #735 / Issue #167). Diese Datei implementiert KEINE zweite
Quorum-Auswertung (NO_DUPLICATE): sie umklammert die bestehende
Funktion evaluate_verified_ledger_reviews mit einer Betreiber-
Allowlist fuer Independence-Verifier-Schluesselfingerabdruecke.

Problem (reale Vertrauensgrenze, 04.12.2026): #735 verlangt einen
"trusted, externally configured attestation verifier", prueft aber
nur, dass der Beweis ein 64-hex-Fingerprint ist, der vom Claimant-
Key verschieden ist. Ein Test-Dummy mit beliebigem Hex-Fingerprint
waere damit formal "vertrauenswuerdig". GUELTIGKEIT != VERTRAUEN:
welche Verifier-Keys echten, unabhaengigen Pruefinstanzen gehoeren,
kann nur der Betreiber festlegen.

Regeln (fail-closed):
- Ohne Registrierung KEINE Quorum-Entscheidung: leere oder
  ungueltige Registry => VerifierTrustError, niemals PASS.
- Unregistrierte Verifier-Fingerabdruecke werden zu None
  (=> Gruppe UNKNOWN), nie still verworfen, immer mitgezaehlt.
- Die Registry enthaelt NUR oeffentliche Fingerabdruecke, keine
  Secrets, keine Schluessel, keine Credentials
  (FINGERABDRUCK != SCHLUESSEL).
- Registry-Herkunft ist BETREIBER-seitig (Datei/Argument), nie ins
  Repo committet; SCRIPTED != INSTALLIERT.
- Evidence-Referenzen muessen im Betreiber-Modus per https://
  abrufbar sein (NENNUNG != ABRUFBARER REF).
- Registrierung ist KEINE Berechtigung fuer Eingriffe: die Quorum-
  Entscheidung bleibt Dokumentation (EVALUATION != AUTHORIZATION).
"""
from __future__ import annotations

import json
from dataclasses import dataclass
from typing import Callable, Dict, Mapping, Sequence, Tuple

from controller.review_receipt import (
    VerifiedIndependence,
    evaluate_verified_ledger_reviews,
)

_HEX_DIGITS = frozenset("0123456789abcdef")


def _is_fingerprint(value: object) -> bool:
    return (
        isinstance(value, str)
        and len(value) == 64
        and all(character in _HEX_DIGITS for character in value)
    )


class VerifierTrustError(Exception):
    """Configuration failure: no real verifier trust is established."""


@dataclass(frozen=True)
class BetreiberVerifierRegistry:
    """Betreiber-Allowlist echter Independence-Verifier-Keys.

    Contains public SHA-256 fingerprints of verifier keys the operator
    has confirmed to belong to real, independent attestation instances.
    Fingerprints are public identifiers, never credentials.
    """

    fingerprints: frozenset

    def __post_init__(self) -> None:
        if not isinstance(self.fingerprints, frozenset) or not self.fingerprints:
            raise VerifierTrustError(
                "empty verifier registry: no real independence trust is "
                "configured; fail closed (UNKNOWN != PASS)"
            )
        for fingerprint in self.fingerprints:
            if not _is_fingerprint(fingerprint):
                raise VerifierTrustError(
                    "malformed verifier fingerprint in registry (fail closed): %r"
                    % (fingerprint,)
                )

    @classmethod
    def from_fingerprints(cls, fingerprints: object) -> "BetreiberVerifierRegistry":
        if isinstance(fingerprints, str) or not hasattr(fingerprints, "__iter__"):
            raise VerifierTrustError(
                "fingerprints must be an iterable of fingerprint strings"
            )
        return cls(frozenset(fingerprints))

    @classmethod
    def from_config_file(cls, path: str) -> "BetreiberVerifierRegistry":
        """Load the registry from a Betreiber-side JSON config file.

        Expected structure: {"verifier_key_fingerprints": ["<64-hex>", ...]}.
        The file lives outside the repository; this loader reads it
        read-only and fails closed on every deviation.
        """
        with open(path, "r", encoding="utf-8") as handle:
            data = json.load(handle)
        if not isinstance(data, dict):
            raise VerifierTrustError("config file must contain a JSON object")
        raw = data.get("verifier_key_fingerprints")
        if not isinstance(raw, list) or not raw:
            raise VerifierTrustError(
                "verifier_key_fingerprints must be a non-empty list"
            )
        return cls.from_fingerprints(raw)


def _registered_independence_verifier(
    registry: BetreiberVerifierRegistry,
    verifier: Callable,
    counters: Dict[str, int],
) -> Callable:
    """Wrap a raw verifier: only registered keys can vouch independence."""

    def wrapped(receipt: Mapping, claimant_public_key: bytes):
        proof = verifier(receipt, claimant_public_key)
        if type(proof) is not VerifiedIndependence:
            return None
        if proof.verifier_key_fingerprint not in registry.fingerprints:
            counters["proofs_rejected_unregistered"] += 1
            return None
        counters["proofs_accepted"] += 1
        return proof

    return wrapped


def _registered_evidence_resolver(
    resolver: Callable,
    counters: Dict[str, int],
    *,
    require_https: bool,
) -> Callable:
    """Wrap a raw evidence resolver; refs must be fetchable https refs."""

    def wrapped(evidence_ref: str, receipt: Mapping):
        if require_https and not str(evidence_ref).startswith("https://"):
            counters["evidence_refs_rejected"] += 1
            return None
        try:
            resolved = resolver(evidence_ref, receipt)
        except Exception:
            counters["evidence_refs_rejected"] += 1
            return None
        if resolved is True:
            counters["evidence_refs_resolved"] += 1
        else:
            counters["evidence_refs_rejected"] += 1
        return resolved

    return wrapped


def _as_registry(registry: object) -> BetreiberVerifierRegistry:
    if isinstance(registry, BetreiberVerifierRegistry):
        return registry
    if isinstance(registry, (frozenset, set, tuple, list)):
        return BetreiberVerifierRegistry.from_fingerprints(registry)
    raise VerifierTrustError(
        "verifier_registry must be a BetreiberVerifierRegistry or an "
        "iterable of fingerprints (fail closed)"
    )


def evaluate_betreiber_verified_ledger_reviews(
    ledger_records: Sequence[Mapping],
    receipts: Sequence[Mapping],
    public_keys: Mapping[str, bytes],
    *,
    proposal_digest: str,
    epoch: int,
    now: int,
    expected_policy_version: str,
    min_sequence_by_agent: Mapping[str, int],
    independence_verifier: Callable,
    evidence_resolver: Callable,
    verifier_registry: object,
    independent_sources_required: int = 2,
    allowed_clock_skew_seconds: int = 60,
    require_https: bool = True,
    registry_provenance: str = "BETREIBER (ausserhalb des Repos; SCRIPTED != INSTALLIERT)",
) -> Dict:
    """Strict V2 quorum evaluation gated by a Betreiber verifier registry.

    Reuses evaluate_verified_ledger_reviews unchanged (NO_DUPLICATE:
    no second quorum implementation). This wrapper adds exactly one
    trust boundary: independence proofs vouched by verifier keys the
    operator has NOT registered are rejected, so no synthetic test
    verifier can produce a trusted quorum outcome.

    Without a usable registry this fails closed with VerifierTrustError;
    it never returns PASS for an unconfigured trust boundary.
    Evaluation remains documentation: it authorises and executes nothing.
    """
    registry = _as_registry(verifier_registry)
    counters = {
        "proofs_accepted": 0,
        "proofs_rejected_unregistered": 0,
        "evidence_refs_resolved": 0,
        "evidence_refs_rejected": 0,
    }
    payload = evaluate_verified_ledger_reviews(
        ledger_records,
        receipts,
        public_keys,
        proposal_digest=proposal_digest,
        epoch=epoch,
        now=now,
        expected_policy_version=expected_policy_version,
        min_sequence_by_agent=min_sequence_by_agent,
        independence_verifier=_registered_independence_verifier(
            registry, independence_verifier, counters
        ),
        evidence_resolver=_registered_evidence_resolver(
            evidence_resolver, counters, require_https=require_https
        ),
        independent_sources_required=independent_sources_required,
        allowed_clock_skew_seconds=allowed_clock_skew_seconds,
    )
    payload["trust"] = {
        "schema": "v91.verifier_trust.v1",
        "registry_fingerprints": sorted(registry.fingerprints),
        "registry_provenance": registry_provenance,
        "proofs_accepted": counters["proofs_accepted"],
        "proofs_rejected_unregistered": counters["proofs_rejected_unregistered"],
        "evidence_refs_resolved": counters["evidence_refs_resolved"],
        "evidence_refs_rejected": counters["evidence_refs_rejected"],
        "evidence_requirement": (
            "https_ref_plus_exact_true" if require_https else "exact_true"
        ),
        "trust_boundary": (
            "REGISTRIERTER_VERIFIER != ECHTE_UNABHAENGIGKEIT; "
            "FREIGABE != BERECHTIGUNG; EVALUATION != AUTHORIZATION"
        ),
    }
    return payload
