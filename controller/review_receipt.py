"""
V91-SYSTEM-HEADER (AGATHON-SEALED v2.4)
---------------------------------------------------------------------
STATUS: ACTIVE | VERIFICATION: REQUIRED (CLAIM != EVIDENCE)
AXIOM: Schöpfung dient dem Erhalt, der Regeneration und der Zukunft.
---------------------------------------------------------------------
Review-Receipt-Envelope (MAX-BEST, VIBE-XXXV; Issue #167): versionierter,
ED25519-signierter Umschlag, der die persistente QuorumLedger-Stimme mit
den vom quorum_evaluator geforderten Disclosure-Feldern versiegelt.

Problem (Reconciliation 21.11.2026, Kommentar zu #167): Das Ledger-Schema
signiert agent_id/proposal_digest/epoch/sequence/approve/issued_at/
policy_version, aber NICHT provider/model, stance, rationale, evidence.
quorum_evaluator wertet genau diese Felder aus, verlangt sie aber
ungsigniert. Beide Systeme sind NICHT austauschbar; diese Luecke wird
hier geschlossen, indem der Disclosure KEIN unsignierter Anhang bleibt.

Regeln (fail-closed):
- Der Umschlag signiert ALLE Felder inkl. provider/model, stance,
  rationale, evidence (crypto_receipts.sign_record, REUSE).
- vote_binding_hash = SHA-256 ueber die kanonischen Bytes der KOMPLETTEN
  signierten Legacy-Stimme (inkl. deren Signatur). Jede Veraenderung an
  Stimme ODER Umschlag bricht die Paarung.
- Legacy-Stimmen bleiben unveraendert (explizite Versionsgrenze:
  receipt_schema_version "v1"; keine Migration, keine Rueckschreibung).
- evaluate_ledger_reviews verwirft jede Stimme ohne gueltigen
  Umschlag (UNSIGNED SIDECAR != SIGNIERTER DISCLOSURE), jeden Umschlag
  ohne passende Stimme, jede Diskrepanz bei policy_version.

REUSE (NO_DUPLICATE_SYSTEMS):
  crypto_receipts    kanonische Bytes + Ed25519 sign/verify
  quorum_ledger      Strukturpruefung der Stimme (vote_fields_valid),
                     Persistenz/Replay bleibt dort
  agent_consensus    Semantik-Spiegel des Konsensus (Digest, Epoche,
                     Sequenz-Floor, Zeitfenster, Einzigkeit je Agent)
  quorum_evaluator   Entscheidung inkl. Unabhaengigkeits-Gruppierung

Honest limits:
- SIGNIERT != WAHR: Ed25519 beweist Urheberschaft des Disclosures,
  nicht die Wahrheit der Bewertung (SOURCE != TRUTH).
- INDEPENDENCE != PROVEN: provider/model sind signierte Claims.
- RECEIPTS != LEDGER: Persistenz des Umschlags bleibt Caller-Pflicht,
  dieses Modul bewertet nur Records.
- EVALUATION != AUTHORIZATION: Ergebnisse genehmigen nichts.
- SIGNIERTER DISCLOSURE != ANGEWENDETE PRUEFUNG: der Umschlag selbst
  hat noch keine dritte Instanz geprueft.
"""
from __future__ import annotations

import hashlib
from typing import Any, Dict, Mapping, Sequence

from controller.crypto_receipts import (
    SIGNATURE_FIELD,
    canonical_record_bytes,
    sign_record,
    verify_record_signature,
)
from controller.quorum_ledger import SIGNATURE_ALGORITHM, vote_fields_valid
from controller.agent_consensus import ConsensusResult, Decision, Vote
from controller.quorum_evaluator import (
    ALLOWED_STANCES,
    ReviewVote,
    ReviewDecision,
    evaluate_independent_quorum,
)

RECEIPT_RECORD_TYPE = "review_receipt"
RECEIPT_SCHEMA_VERSION = "v1"
_PLACEHOLDER_SIGNATURE = "0" * 64


class ReviewReceiptError(RuntimeError):
    """Fail-closed: unzulaessiger Receipt-Zustand."""


def _vote_binding_hash(vote_record: Dict) -> str:
    """SHA-256 ueber die kanonischen Bytes der kompletten signierten Stimme."""
    return hashlib.sha256(canonical_record_bytes(vote_record)).hexdigest()


def _stance_matches_approve(stance: str, approve: bool) -> bool:
    if stance == "APPROVE":
        return approve is True
    if stance in ("REJECT", "ABSTAIN"):
        return approve is False
    return False


def receipt_fields_valid(receipt: Any) -> bool:
    """Strukturelle Pruefung des Umschlags (ohne Signaturbeweis)."""
    if not isinstance(receipt, dict):
        return False
    if receipt.get("record_type") != RECEIPT_RECORD_TYPE:
        return False
    if receipt.get("receipt_schema_version") != RECEIPT_SCHEMA_VERSION:
        return False
    if receipt.get("signature_algorithm") != SIGNATURE_ALGORITHM:
        return False
    if not isinstance(receipt.get("agent_id"), str) or not receipt["agent_id"].strip():
        return False
    for field in ("provider", "model", "stance", "rationale", "policy_version"):
        if not isinstance(receipt.get(field), str) or not receipt[field].strip():
            return False
    if receipt.get("stance") not in ALLOWED_STANCES:
        return False
    evidence = receipt.get("evidence")
    if not isinstance(evidence, list) or any(
            not isinstance(e, str) or not e.strip() for e in evidence):
        return False
    if receipt.get("stance") in ("APPROVE", "REJECT") and not evidence:
        return False
    if type(receipt.get("approve")) is not bool:
        return False
    if not isinstance(receipt.get("vote_binding_hash"), str):
        return False
    if type(receipt.get("epoch")) is not int or receipt["epoch"] < 0:
        return False
    if type(receipt.get("sequence")) is not int or receipt["sequence"] < 1:
        return False
    if type(receipt.get("issued_at")) is not int or receipt["issued_at"] < 0:
        return False
    return True


def build_review_receipt(
        vote_record: Mapping,
        *,
        provider: str,
        model: str,
        stance: str,
        rationale: str,
        evidence: Sequence[str],
        private_key: bytes,
) -> Dict:
    """Erzeugt den signierten Umschlag zu EINER bereits signierten Stimme.

    Fail-closed: die Stimme muss strukturell gueltig und signiert sein;
    stance muss zum signierten approve-Bit der Stimme passen.
    """
    if not isinstance(vote_record, Mapping) or not vote_fields_valid(dict(vote_record)):
        raise ReviewReceiptError("vote record invalid; fail closed")
    if SIGNATURE_FIELD not in vote_record:
        raise ReviewReceiptError("vote must already be signed; fail closed")
    if stance not in ALLOWED_STANCES:
        raise ReviewReceiptError("stance not in ALLOWED_STANCES")
    if not _stance_matches_approve(stance, vote_record["approve"]):
        raise ReviewReceiptError("stance does not match signed approve bit")
    if not isinstance(provider, str) or not provider.strip():
        raise ReviewReceiptError("provider missing")
    if not isinstance(model, str) or not model.strip():
        raise ReviewReceiptError("model missing")
    if not isinstance(rationale, str) or not rationale.strip():
        raise ReviewReceiptError("rationale missing (CLAIM != EVIDENCE)")
    if not isinstance(evidence, (list, tuple)):
        raise ReviewReceiptError("evidence must be a list or tuple")
    evidence_list = list(evidence)
    if stance in ("APPROVE", "REJECT") and not evidence_list:
        raise ReviewReceiptError("evidence missing for stance (CLAIM != EVIDENCE)")
    if any(not isinstance(e, str) or not e.strip() for e in evidence_list):
        raise ReviewReceiptError("evidence entries must be non-empty strings")

    receipt: Dict = {
        "record_type": RECEIPT_RECORD_TYPE,
        "receipt_schema_version": RECEIPT_SCHEMA_VERSION,
        "signature_algorithm": SIGNATURE_ALGORITHM,
        "agent_id": vote_record["agent_id"],
        "proposal_digest": vote_record["proposal_digest"],
        "epoch": vote_record["epoch"],
        "sequence": vote_record["sequence"],
        "approve": vote_record["approve"],
        "issued_at": vote_record["issued_at"],
        "policy_version": vote_record["policy_version"],
        "provider": provider,
        "model": model,
        "stance": stance,
        "rationale": rationale,
        "evidence": evidence_list,
        "vote_binding_hash": _vote_binding_hash(dict(vote_record)),
    }
    if not receipt_fields_valid(receipt):
        raise ReviewReceiptError("receipt fields invalid; fail closed")
    receipt[SIGNATURE_FIELD] = sign_record(receipt, private_key)
    return receipt


def verify_review_receipt(receipt: Any, public_key: bytes) -> bool:
    """Struktur + Ed25519-Signatur des Umschlags; jede Rueckgabe ausser
    True ist Nein."""
    if not receipt_fields_valid(receipt):
        return False
    if not isinstance(public_key, bytes) or len(public_key) != 32:
        return False
    return verify_record_signature(receipt, public_key)


def receipt_binds_to_vote(receipt: Any, vote_record: Any) -> bool:
    """Paarungspruefung: Feld-Gleichheit UND binding-hash ueber die
    komplette signierte Stimme (jede Abweichung bricht die Bindung)."""
    if not receipt_fields_valid(receipt):
        return False
    if not isinstance(vote_record, Mapping) or not vote_fields_valid(dict(vote_record)):
        return False
    for field in ("agent_id", "proposal_digest", "policy_version"):
        if receipt.get(field) != vote_record.get(field):
            return False
    for field in ("epoch", "sequence", "issued_at"):
        if receipt.get(field) != vote_record.get(field):
            return False
    if receipt.get("approve") is not vote_record.get("approve"):
        return False
    if not _stance_matches_approve(receipt["stance"], vote_record["approve"]):
        return False
    return receipt["vote_binding_hash"] == _vote_binding_hash(dict(vote_record))


def _ledger_consensus_evaluator(votes, *, member_keys, proposal_digest,
                                epoch, now, min_sequence_by_agent,
                                quorum, allowed_clock_skew_seconds):
    """Konsensus-Semantik-Spiegel fuer LEDGER-verifizierte Stimmen.

    Die Ed25519-Signatur- und Replay-Pruellung der Stimme hat bereits
    der QuorumLedger beim Laden/Anhaengen erledigt (REUSE; nicht hier
    wiederholt). Dieser Adapter prueft NUR die restliche Konsensus-
    Semantik (digest, epoch, Sequenz-Floor, Zeitfenster, Einzigkeit je
    Agent), analog agent_consensus.evaluate_consensus. HMAC- und
    Ed25519-Pfade bleiben bewusst getrennt (siehe quorum_ledger).
    Typfehler je Feld werden fail-closed als invalid vermerkt.
    """
    valid_by_agent: dict = {}
    invalid: list = []
    for vote in votes:
        if not isinstance(vote, Vote):
            invalid.append("malformed vote envelope")
            continue
        agent = vote.agent_id
        if agent not in member_keys:
            invalid.append("%s: unknown member" % agent)
            continue
        if vote.proposal_digest != proposal_digest or vote.epoch != epoch:
            invalid.append("%s: proposal or epoch mismatch" % agent)
            continue
        floor = min_sequence_by_agent.get(agent)
        if type(floor) is not int or floor < 0 or vote.sequence <= floor:
            invalid.append("%s: stale or untracked sequence" % agent)
            continue
        if abs(now - vote.issued_at) > allowed_clock_skew_seconds:
            invalid.append("%s: timestamp outside allowed window" % agent)
            continue
        valid_by_agent.setdefault(agent, []).append(vote)

    yes: list = []
    no: list = []
    for agent, agent_votes in sorted(valid_by_agent.items()):
        if len(agent_votes) != 1:
            invalid.append("%s: duplicate valid votes" % agent)
            continue
        (yes if agent_votes[0].approve else no).append(agent)
    decision = (Decision.ACCEPT if len(yes) >= quorum else
                Decision.REJECT if len(no) >= quorum else Decision.NO_QUORUM)
    return ConsensusResult(decision, quorum, len(yes), len(no),
                           tuple(sorted(yes)), tuple(sorted(no)), tuple(invalid))


def evaluate_ledger_reviews(
        ledger_records: Sequence[Mapping],
        receipts: Sequence[Mapping],
        public_keys: Mapping[str, bytes],
        *,
        proposal_digest: str,
        epoch: int,
        now: int,
        expected_policy_version: str,
        min_sequence_by_agent: Mapping[str, int],
        independent_sources_required: int = 2,
        allowed_clock_skew_seconds: int = 60,
) -> Dict:
    """Independence-aware Auswertung persistenter Stimmen mit Umschlaegen.

    - Stimme ohne gueltigen Umschlag: wird NIE gezaehlt
      (UNSIGNED SIDECAR != SIGNIERTER DISCLOSURE).
    - Umschlag ohne Stimme, falsche Signatur, gebrochene Bindung,
      falsche policy_version: jeweils invalid, fail-closed.
    - Semantikpruefung via _ledger_consensus_evaluator, Entscheidung und
      Unabhaengigkeits-Gruppierung via quorum_evaluator (REUSE).
    - Bewertet nur: keine Ausfuehrung, keine Autorisierung.
    """
    if not isinstance(ledger_records, (list, tuple)):
        raise ReviewReceiptError("ledger_records must be a list or tuple")
    if not isinstance(receipts, (list, tuple)):
        raise ReviewReceiptError("receipts must be a list or tuple")
    if not isinstance(public_keys, Mapping) or not public_keys:
        raise ReviewReceiptError("public_keys must be a non-empty mapping")
    if not isinstance(expected_policy_version, str) or not expected_policy_version.strip():
        raise ReviewReceiptError("expected_policy_version missing")

    votes_by_key: dict = {}
    for record in ledger_records:
        if not isinstance(record, Mapping) or not vote_fields_valid(dict(record)):
            raise ReviewReceiptError("ledger record invalid; fail closed")
        key = (record["agent_id"], record["sequence"])
        if key in votes_by_key:
            raise ReviewReceiptError("duplicate ledger record; fail closed")
        votes_by_key[key] = record

    reviews: list = []
    local_invalid: list = []
    consumed_keys: set = set()
    for receipt in receipts:
        agent_id = receipt.get("agent_id") if isinstance(receipt, Mapping) else None
        if not receipt_fields_valid(receipt):
            local_invalid.append("malformed receipt envelope")
            continue
        public_key = public_keys.get(agent_id)
        if not isinstance(public_key, bytes) or len(public_key) != 32:
            local_invalid.append("%s: unknown agent" % agent_id)
            continue
        if not verify_review_receipt(receipt, public_key):
            local_invalid.append("%s: receipt signature verification failed" % agent_id)
            continue
        key = (agent_id, receipt["sequence"])
        vote_record = votes_by_key.get(key)
        if vote_record is None or key in consumed_keys:
            local_invalid.append("%s: receipt without matching ledger vote" % agent_id)
            continue
        if not receipt_binds_to_vote(receipt, vote_record):
            local_invalid.append("%s: receipt binding failed (BINDING != BEHAUPTET)" % agent_id)
            continue
        if receipt["policy_version"] != expected_policy_version:
            local_invalid.append("%s: policy version mismatch" % agent_id)
            continue
        consumed_keys.add(key)
        reviews.append(ReviewVote(
            vote=Vote(agent_id=agent_id,
                      proposal_digest=receipt["proposal_digest"],
                      epoch=receipt["epoch"],
                      sequence=receipt["sequence"],
                      issued_at=receipt["issued_at"],
                      approve=receipt["approve"],
                      signature=_PLACEHOLDER_SIGNATURE),
            provider=receipt["provider"],
            model=receipt["model"],
            stance=receipt["stance"],
            rationale=receipt["rationale"],
            evidence=tuple(receipt["evidence"]),
        ))

    for key in votes_by_key:
        if key not in consumed_keys:
            local_invalid.append(
                "%s: vote without signed disclosure (UNSIGNED SIDECAR != "
                "SIGNIERTER DISCLOSURE)" % key[0])

    replay_floors = dict(min_sequence_by_agent)
    for agent_id in public_keys:
        replay_floors.setdefault(agent_id, 0)

    if reviews:
        result = evaluate_independent_quorum(
            reviews,
            member_keys=dict(public_keys),
            proposal_digest=proposal_digest,
            epoch=epoch,
            now=now,
            min_sequence_by_agent=replay_floors,
            independent_sources_required=independent_sources_required,
            allowed_clock_skew_seconds=allowed_clock_skew_seconds,
            quorum_evaluator=_ledger_consensus_evaluator)
        payload = result.as_dict()
    else:
        payload = {
            "decision": ReviewDecision.NO_QUORUM.value,
            "independent_sources_required": independent_sources_required,
            "approved_sources": [], "rejected_sources": [],
            "abstained_sources": [], "voided_sources": [],
            "invalid_reasons": [], "independence_note": "",
        }

    merged_invalid = local_invalid + [
        ("ledger layer: " + reason) if not reason.startswith("crypto layer:") else reason
        for reason in payload.get("invalid_reasons", [])]
    payload["invalid_reasons"] = merged_invalid
    payload["schema"] = "v91.review_receipt.v1"
    payload["authorization"] = "NONE (EVALUATION != AUTHORIZATION)"
    return payload


# --- Strict, externally verified quorum path (additive; legacy API unchanged) ---
from dataclasses import dataclass as _dataclass
from typing import Callable as _Callable


@_dataclass(frozen=True)
class VerifiedIndependence:
    """Result returned by a trusted, externally configured attestation verifier.

    group_id is the verifier's canonical identity for one independent source.
    verifier_key_fingerprint identifies the verifier key, not the claimant key.
    attestation_ref points to the independently checkable attestation.
    """
    group_id: str
    verifier_key_fingerprint: str
    attestation_ref: str


IndependenceVerifier = _Callable[[Mapping, bytes], VerifiedIndependence | None]
EvidenceResolver = _Callable[[str, Mapping], bool]


def evaluate_verified_ledger_reviews(
        ledger_records: Sequence[Mapping],
        receipts: Sequence[Mapping],
        public_keys: Mapping[str, bytes],
        *,
        proposal_digest: str,
        epoch: int,
        now: int,
        expected_policy_version: str,
        min_sequence_by_agent: Mapping[str, int],
        independence_verifier: IndependenceVerifier,
        evidence_resolver: EvidenceResolver,
        independent_sources_required: int = 2,
        allowed_clock_skew_seconds: int = 60) -> Dict:
    """Strict opt-in quorum evaluation using trusted injected verifiers.

    The legacy evaluate_ledger_reviews API remains unchanged. This stricter
    path does NOT infer independence from provider/model labels or evidence
    strings. It requires:
      * a valid Ed25519 vote + signed receipt binding;
      * an independence proof from a trusted verifier, with a verifier key
        fingerprint different from the claimant signing-key fingerprint;
      * structurally valid evidence references, each resolved to exact True;
      * whole-group evaluation: one failed evidence item voids that group;
      * deterministic group selection and 2-of-N semantics from the existing
        quorum evaluator. It authorises nothing and executes nothing.

    The injected verifier implementations are trust boundaries. This module
    does not itself prove physical host/model separation or fetch external
    evidence. Missing or failing verifiers cannot produce PASS.
    """
    from v99.filter.source_quality import _is_valid_reference
    from controller.quorum_ledger import verify_signed_vote
    from controller.agent_consensus import Vote

    if not callable(independence_verifier):
        raise ReviewReceiptError("independence_verifier must be callable; fail closed")
    if not callable(evidence_resolver):
        raise ReviewReceiptError("evidence_resolver must be callable; fail closed")
    if not isinstance(ledger_records, (list, tuple)):
        raise ReviewReceiptError("ledger_records must be a list or tuple")
    if not isinstance(receipts, (list, tuple)):
        raise ReviewReceiptError("receipts must be a list or tuple")
    if not isinstance(public_keys, Mapping) or not public_keys:
        raise ReviewReceiptError("public_keys must be a non-empty mapping")
    if not isinstance(min_sequence_by_agent, Mapping):
        raise ReviewReceiptError("min_sequence_by_agent must be a mapping")
    if type(independent_sources_required) is not int or independent_sources_required < 2:
        raise ReviewReceiptError("independent_sources_required must be an int >= 2")
    if type(epoch) is not int or epoch < 0 or type(now) is not int or now < 0:
        raise ReviewReceiptError("epoch and now must be non-negative integers")
    if type(allowed_clock_skew_seconds) is not int or allowed_clock_skew_seconds < 0:
        raise ReviewReceiptError("allowed_clock_skew_seconds must be a non-negative integer")
    if not isinstance(proposal_digest, str) or not proposal_digest.strip():
        raise ReviewReceiptError("proposal_digest missing")
    if not isinstance(expected_policy_version, str) or not expected_policy_version.strip():
        raise ReviewReceiptError("expected_policy_version missing")

    invalid = []
    votes_by_key = {}
    for record in ledger_records:
        if not isinstance(record, Mapping) or not vote_fields_valid(dict(record)):
            invalid.append("malformed ledger vote")
            continue
        agent_id = record["agent_id"]
        public_key = public_keys.get(agent_id)
        if not isinstance(public_key, bytes) or len(public_key) != 32:
            invalid.append("%s: missing Ed25519 public key" % agent_id)
            continue
        if not verify_signed_vote(dict(record), public_key):
            invalid.append("%s: ledger vote signature verification failed" % agent_id)
            continue
        key = (agent_id, record["sequence"])
        if key in votes_by_key:
            raise ReviewReceiptError("duplicate ledger vote key; fail closed")
        votes_by_key[key] = dict(record)

    grouped = {}
    matched_vote_keys = set()
    seen_receipt_keys = set()

    for receipt in receipts:
        if not receipt_fields_valid(receipt):
            invalid.append("malformed receipt envelope")
            continue
        agent_id = receipt["agent_id"]
        public_key = public_keys.get(agent_id)
        if not isinstance(public_key, bytes) or len(public_key) != 32:
            invalid.append("%s: missing receipt verification key" % agent_id)
            continue
        if not verify_review_receipt(receipt, public_key):
            invalid.append("%s: receipt signature verification failed" % agent_id)
            continue

        key = (agent_id, receipt["sequence"])
        if key in seen_receipt_keys:
            invalid.append("%s: duplicate receipt" % agent_id)
            continue
        seen_receipt_keys.add(key)
        vote_record = votes_by_key.get(key)
        if vote_record is None or not receipt_binds_to_vote(receipt, vote_record):
            invalid.append("%s: receipt has no matching bound ledger vote" % agent_id)
            continue
        matched_vote_keys.add(key)
        if receipt["policy_version"] != expected_policy_version:
            invalid.append("%s: policy version mismatch" % agent_id)
            continue
        if receipt["proposal_digest"] != proposal_digest or receipt["epoch"] != epoch:
            invalid.append("%s: proposal digest or epoch mismatch" % agent_id)
            continue

        try:
            proof = independence_verifier(dict(receipt), public_key)
        except Exception:
            proof = None
            invalid.append("%s: independence verifier raised an exception" % agent_id)
        if type(proof) is not VerifiedIndependence:
            invalid.append("%s: independence is UNKNOWN" % agent_id)
            continue
        if (not isinstance(proof.group_id, str) or not proof.group_id.strip()
                or not isinstance(proof.verifier_key_fingerprint, str)
                or len(proof.verifier_key_fingerprint) != 64
                or any(c not in "0123456789abcdef" for c in proof.verifier_key_fingerprint)
                or not isinstance(proof.attestation_ref, str)
                or not _is_valid_reference(proof.attestation_ref)):
            invalid.append("%s: malformed independence proof" % agent_id)
            continue
        claimant_fingerprint = hashlib.sha256(public_key).hexdigest()
        if proof.verifier_key_fingerprint == claimant_fingerprint:
            invalid.append("%s: self-verification is forbidden" % agent_id)
            continue
        grouped.setdefault(proof.group_id.strip(), []).append((dict(receipt), proof))

    for key in votes_by_key:
        if key not in matched_vote_keys:
            invalid.append("%s: vote without a matching signed receipt" % key[0])

    # Resolve every evidence item before selecting a group representative.
    # Any failed item voids the WHOLE verified group, regardless of input order.
    verified_groups = {}
    unknown_groups = set()
    voided_groups = set()
    for group_id, entries in sorted(grouped.items()):
        group_ok = True
        stances = set()
        for receipt, _proof in entries:
            stances.add(receipt["stance"])
            evidence = receipt["evidence"]
            if receipt["stance"] in ("APPROVE", "REJECT") and not evidence:
                group_ok = False
            for evidence_ref in evidence:
                if not _is_valid_reference(evidence_ref):
                    group_ok = False
                    invalid.append("%s: structurally invalid evidence reference" % receipt["agent_id"])
                    continue
                try:
                    resolved = evidence_resolver(evidence_ref, dict(receipt))
                except Exception:
                    resolved = None
                if resolved is not True:
                    group_ok = False
                    invalid.append("%s: evidence resolver did not return exact True" % receipt["agent_id"])
        if len(stances) > 1:
            voided_groups.add(group_id)
            invalid.append("%s: conflicting stances void the whole group" % group_id)
            continue
        if not group_ok:
            unknown_groups.add(group_id)
            continue
        verified_groups[group_id] = entries

    # Check all candidate votes against digest, epoch, replay floors and time
    # before allowing any group to contribute. Duplicate agent votes invalidate
    # that agent in the existing consensus validator.
    candidate_reviews = []
    for group_id, entries in sorted(verified_groups.items()):
        for receipt, _proof in entries:
            candidate_reviews.append(ReviewVote(
                vote=Vote(
                    agent_id=receipt["agent_id"],
                    proposal_digest=receipt["proposal_digest"],
                    epoch=receipt["epoch"],
                    sequence=receipt["sequence"],
                    issued_at=receipt["issued_at"],
                    approve=receipt["approve"],
                    signature=_PLACEHOLDER_SIGNATURE,
                ),
                provider=group_id,
                model="verified",
                stance=receipt["stance"],
                rationale=receipt["rationale"],
                evidence=tuple(receipt["evidence"]),
            ))

    valid_agent_ids = set()
    if candidate_reviews:
        precheck = _ledger_consensus_evaluator(
            [review.vote for review in candidate_reviews],
            member_keys=dict(public_keys),
            proposal_digest=proposal_digest,
            epoch=epoch,
            now=now,
            min_sequence_by_agent=min_sequence_by_agent,
            quorum=1,
            allowed_clock_skew_seconds=allowed_clock_skew_seconds,
        )
        valid_agent_ids = set(precheck.accepted_agents) | set(precheck.rejected_agents)
        invalid.extend("consensus layer: " + reason for reason in precheck.invalid_votes)

    # A group is eligible only when EVERY receipt in it passed the consensus
    # precheck. Then choose one stable representative (not first-arrival wins).
    final_reviews = []
    for group_id, entries in sorted(verified_groups.items()):
        if not all(receipt["agent_id"] in valid_agent_ids for receipt, _ in entries):
            unknown_groups.add(group_id)
            continue
        receipt, _proof = min(
            entries,
            key=lambda item: (
                item[0]["agent_id"], item[0]["sequence"],
                item[0]["vote_binding_hash"],
            ),
        )
        final_reviews.append(ReviewVote(
            vote=Vote(
                agent_id=receipt["agent_id"],
                proposal_digest=receipt["proposal_digest"],
                epoch=receipt["epoch"],
                sequence=receipt["sequence"],
                issued_at=receipt["issued_at"],
                approve=receipt["approve"],
                signature=_PLACEHOLDER_SIGNATURE,
            ),
            provider=group_id,
            model="verified",
            stance=receipt["stance"],
            rationale=receipt["rationale"],
            evidence=tuple(receipt["evidence"]),
        ))

    if final_reviews:
        result = evaluate_independent_quorum(
            final_reviews,
            member_keys=dict(public_keys),
            proposal_digest=proposal_digest,
            epoch=epoch,
            now=now,
            min_sequence_by_agent=min_sequence_by_agent,
            independent_sources_required=independent_sources_required,
            allowed_clock_skew_seconds=allowed_clock_skew_seconds,
            quorum_evaluator=_ledger_consensus_evaluator,
        ).as_dict()
    else:
        result = {
            "decision": ReviewDecision.NO_QUORUM.value,
            "independent_sources_required": independent_sources_required,
            "approved_sources": [],
            "rejected_sources": [],
            "abstained_sources": [],
            "voided_sources": [],
            "invalid_reasons": [],
            "independence_note": "",
            "authorization": "NONE (EVALUATION != AUTHORIZATION)",
        }

    result["invalid_reasons"] = sorted(set(invalid + result.get("invalid_reasons", [])))
    result["verified_independence_groups"] = sorted(verified_groups)
    result["unknown_independence_groups"] = sorted(unknown_groups)
    result["voided_independence_groups"] = sorted(voided_groups)
    result["independence_note"] = (
        "Group IDs come only from the injected attestation verifier; its key "
        "must differ from the claimant signing key. Physical isolation is "
        "not proven by this function and remains within the verifier's trust "
        "contract. Provider/model disclosure strings are not used for counting."
    )
    result["authorization"] = "NONE (EVALUATION != AUTHORIZATION)"
    result["schema"] = "v91.verified_review_quorum.v1"
    return result
