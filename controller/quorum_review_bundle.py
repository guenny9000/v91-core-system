"""V91-SYSTEM-HEADER (AGATHON-SEALED v2.4)
---------------------------------------------------------------------
STATUS: ACTIVE | VERIFICATION: REQUIRED (CLAIM != EVIDENCE)
AXIOM: Schöpfung dient dem Erhalt, der Regeneration und der Zukunft.
---------------------------------------------------------------------
Quorum-Review-Bundle (Issue #167, Stufe 1): Kanonischer,
digest-gesicherter Review-Auftrag fuer das API-gestuetzte Agenten-
Quorum. Jede Gutachter-Instanz erhaelt EXAKT dieselbe Bundle-ID
(Proposal-Digest, Evidenz-Referenzen, Policy-Version, Deadline);
Stimmen ohne passenden Bundle-Digest werden verworfen.

REUSE / NO_DUPLICATE:
- Quorum-Entscheidung (Mehrheit, Replay-Floor, Signaturpruefung)
  bleibt ALLEIN in controller/agent_consensus.py. Dieses Modul
  baut und prueft nur den unveraenderlichen Review-Auftrag.
- Digest-Disziplin (sort_keys, kompakte Separatoren, byte-genau,
  hmac.compare_digest) entspricht agent_consensus, ohne dessen
  Logik zu duplizieren.
- Unabhaengigkeit zweier Instanzen kann CODE nicht pruefen
  (GLEICHER_ANBIETER != UNABHAENGIG): bleibt Angabe + Audit.

Regeln (fail-closed):
- FORMFEHLER => ValueError, niemals stiller Default.
- Manipulation am Bundle => MANIPULIERT; Stimmen werden verworfen.
- Deadline abgelaufen => ABGELAUFEN; Stimmen werden verworfen.
- Stimmen ausserhalb des belegbaren Zeitfensters [created_at,
  Deadline] (cast_at vor der Bundle-Erstellung oder nach der
  Deadline) => VERWORFEN_ZEITFENSTER (CLAIM != EVIDENCE gilt in
  beide Richtungen: eine unmoegliche Abgabezeit ist kein Beleg).
  now bleibt Deadline-Uhr, NICHT Stimm-Uhr (Bestands-Vertrag).
- Widerspruechliche gueltige Stimmen einer Instanz verwerfen deren
  gesamten Beitrag (Ordnungsunabhaengigkeit, wie agent_consensus).
- Wiederholte identische Stimme einer Instanz = Idempotenz, zaehlt
  einfach, NICHT doppelt.
- KEIN Netz, KEIN Provider-Call, KEINE Credentials, KEINE
  Ausfuehrung: API-Adapter sind spaetere opt-in Stufen (#167-Rest).

Ehrliche Grenzen (bewusst, keine Luecken):
- Der Bundle ist AUFRUFER-ANGABE, keine Messung (CLAIM != EVIDENCE).
- Provider-Adapter, Persistenz, Provider-Health und die
  Verifier-Anbindung bleiben NICHT_GEPRUEFT / OFFEN (Issue #167).
"""
from __future__ import annotations

import argparse
import hashlib
import hmac
import json
import sys
from datetime import datetime, timezone
from typing import Any, Dict, List, Sequence, Tuple

SCHEMA = "v91.quorum_review_bundle.v1"
STANCES = ("APPROVE", "REJECT", "ABSTAIN", "UNKNOWN")
VALID = "VALID"
MANIPULIERT = "MANIPULIERT"
ANGENOMMEN = "ANGENOMMEN"
VERWORFEN_FORM = "VERWORFEN_FORM"
VERWORFEN_ABGELAUFEN = "VERWORFEN_ABGELAUFEN"
VERWORFEN_BUNDLE_ID = "VERWORFEN_BUNDLE_ID"
VERWORFEN_BUNDLE_MANIPULIERT = "VERWORFEN_BUNDLE_MANIPULIERT"
VERWORFEN_ZEITFENSTER = "VERWORFEN_ZEITFENSTER"
KONFLIKT_VERWORFEN = "KONFLIKT_VERWORFEN"
_PAYLOAD_FELDER = ("proposal", "evidence_refs", "policy_version",
                   "deadline", "created_at", "schema")


def _parse_iso(value: Any, feld: str) -> datetime:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(feld + " muss ein nicht-leerer ISO-8601-String sein")
    try:
        dt = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        raise ValueError(feld + " muss ISO-8601 sein")
    if dt.tzinfo is None:
        raise ValueError(feld + " braucht eine Zeitzone")
    return dt


def _now_aware(now: Any) -> datetime:
    if now is None:
        return datetime.now(timezone.utc)
    if isinstance(now, datetime):
        if now.tzinfo is None:
            raise ValueError("now braucht eine Zeitzone")
        return now
    return _parse_iso(now, "now")


def _canonical(payload: Dict[str, Any]) -> bytes:
    return json.dumps(
        payload, sort_keys=True, separators=(",", ":"),
        ensure_ascii=True,
    ).encode("utf-8")


def _digest(payload: Dict[str, Any]) -> str:
    return hashlib.sha256(_canonical(payload)).hexdigest()


def build_review_bundle(*, proposal: str, evidence_refs: Sequence[str],
                        policy_version: str, deadline: str,
                        created_at: Any = None,
                        now: Any = None) -> Dict[str, Any]:
    """Baut den digest-gesicherten Review-Bundle (fail-closed)."""
    if not isinstance(proposal, str) or not proposal.strip():
        raise ValueError("proposal muss nicht-leerer Text sein")
    if not isinstance(evidence_refs, (list, tuple)) or not evidence_refs:
        raise ValueError("evidence_refs braucht mindestens eine Referenz")
    refs: List[str] = []
    for ref in evidence_refs:
        if not isinstance(ref, str) or not ref.strip():
            raise ValueError("evidence_refs-Eintraege muessen nicht-leere Strings sein")
        if ref not in refs:
            refs.append(ref)
    if not isinstance(policy_version, str) or not policy_version.strip():
        raise ValueError("policy_version muss nicht-leer sein")
    dl = _parse_iso(deadline, "deadline")
    ct = (_parse_iso(created_at, "created_at")
          if created_at is not None else _now_aware(now))
    if ct > dl:
        raise ValueError("created_at muss vor der Deadline liegen")
    payload = {
        "schema": SCHEMA,
        "proposal": proposal,
        "evidence_refs": refs,
        "policy_version": policy_version,
        "deadline": deadline,
        "created_at": ct.isoformat(),
    }
    bundle = dict(payload)
    bundle["bundle_id"] = _digest(payload)
    return bundle


def verify_review_bundle(bundle: Any) -> str:
    """VALID oder MANIPULIERT (fail-closed, keine Exception)."""
    if not isinstance(bundle, dict):
        return MANIPULIERT
    bundle_id = bundle.get("bundle_id")
    if not isinstance(bundle_id, str) or len(bundle_id) != 64:
        return MANIPULIERT
    try:
        payload = {feld: bundle[feld] for feld in _PAYLOAD_FELDER}
    except KeyError:
        return MANIPULIERT
    if not hmac.compare_digest(_digest(payload), bundle_id):
        return MANIPULIERT
    return VALID


def bundle_expired(bundle: Dict[str, Any], now: Any = None) -> bool:
    """True, wenn die Deadline abgelaufen ist (fail-closed bei Form)."""
    dl = _parse_iso(bundle["deadline"], "deadline")
    return _now_aware(now) > dl


def dispatch_to_reviewers(bundle: Dict[str, Any],
                          reviewer_ids: Sequence[str],
                          now: Any = None) -> List[Dict[str, Any]]:
    """Ein identischer Review-Auftrag je Instanz (gleiche bundle_id)."""
    if verify_review_bundle(bundle) != VALID:
        raise ValueError("Bundle ist MANIPULIERT, kein Dispatch")
    if bundle_expired(bundle, now):
        raise ValueError("Bundle abgelaufen, kein Dispatch")
    if not isinstance(reviewer_ids, (list, tuple)) or not reviewer_ids:
        raise ValueError("reviewer_ids braucht mindestens eine Instanz")
    ids: List[str] = []
    for rid in reviewer_ids:
        if not isinstance(rid, str) or not rid.strip():
            raise ValueError("reviewer_id muss nicht-leerer String sein")
        if rid in ids:
            raise ValueError("doppelte reviewer_id: " + rid)
        ids.append(rid)
    return [
        {
            "reviewer_id": rid,
            "bundle_id": bundle["bundle_id"],
            "policy_version": bundle["policy_version"],
            "deadline": bundle["deadline"],
        }
        for rid in ids
    ]


def validate_vote(bundle: Dict[str, Any], vote: Any,
                 now: Any = None) -> Tuple[str, str]:
    """(Status, Grund) fuer eine einzelne Stimme (fail-closed)."""
    if not isinstance(vote, dict):
        return VERWORFEN_FORM, "Stimme ist kein Objekt"
    rid = vote.get("reviewer_id")
    if not isinstance(rid, str) or not rid.strip():
        return VERWORFEN_FORM, "reviewer_id fehlt oder leer"
    if vote.get("stance") not in STANCES:
        return VERWORFEN_FORM, "stance nicht in " + "/".join(STANCES)
    vb_id = vote.get("bundle_id")
    if not isinstance(vb_id, str) or not vb_id:
        return VERWORFEN_FORM, "bundle_id fehlt"
    try:
        cast_dt = _parse_iso(vote.get("cast_at"), "cast_at")
    except ValueError:
        return VERWORFEN_FORM, "cast_at fehlt oder kein ISO-8601"
    if verify_review_bundle(bundle) != VALID:
        return VERWORFEN_BUNDLE_MANIPULIERT, "Bundle manipuliert"
    if bundle_expired(bundle, now):
        return VERWORFEN_ABGELAUFEN, "Deadline abgelaufen"
    if not hmac.compare_digest(vb_id, bundle["bundle_id"]):
        return VERWORFEN_BUNDLE_ID, "bundle_id passt nicht zum Bundle"
    try:
        erstellt_dt = _parse_iso(bundle["created_at"], "created_at")
        deadline_dt = _parse_iso(bundle["deadline"], "deadline")
    except ValueError:
        return VERWORFEN_BUNDLE_MANIPULIERT, "Bundle-Zeitfeld unlesbar"
    if cast_dt < erstellt_dt:
        return VERWORFEN_ZEITFENSTER, "cast_at vor Bundle-Erstellung"
    if cast_dt > deadline_dt:
        return VERWORFEN_ZEITFENSTER, "cast_at nach Deadline"
    return ANGENOMMEN, "Stimme angenommen"


def collect_votes(bundle: Dict[str, Any],
                  votes: Sequence[Dict[str, Any]],
                  now: Any = None) -> Dict[str, Any]:
    """Sammelt Stimmen ordnungsunabhaengig; Konflikt = Instanz raus."""
    je_instanz: Dict[str, set] = {}
    verworfen: List[Dict[str, str]] = []
    for vote in votes:
        status, grund = validate_vote(bundle, vote, now)
        if status != ANGENOMMEN:
            rid = ("UNBEKANNT" if not isinstance(vote, dict)
                   else str(vote.get("reviewer_id", "UNBEKANNT")))
            verworfen.append({"reviewer_id": rid, "status": status,
                              "grund": grund})
            continue
        je_instanz.setdefault(vote["reviewer_id"], set()).add(vote["stance"])
    zaehler = {"APPROVE": 0, "REJECT": 0, "ABSTAIN": 0, "UNKNOWN": 0}
    for rid, stances in je_instanz.items():
        if len(stances) > 1:
            verworfen.append({"reviewer_id": rid, "status": KONFLIKT_VERWORFEN,
                              "grund": "widerspruechliche Stimmen einer Instanz"})
            continue
        zaehler[sorted(stances)[0]] += 1
    return {
        "bundle_id": bundle.get("bundle_id", ""),
        "zaehler": zaehler,
        "instanzen_angenommen": sorted(
            rid for rid, s in je_instanz.items() if len(s) == 1),
        "verworfen": verworfen,
    }


def _self_check() -> int:
    bundle = build_review_bundle(
        proposal="SYNTHETIC_TEST_DATA Selbstcheck-Vorschlag",
        evidence_refs=["ledger://seq/26"],
        policy_version="v91-policy-2026-12-10",
        deadline="2026-12-11T07:00:00Z",
        created_at="2026-12-10T07:00:00Z",
    )
    assert verify_review_bundle(bundle) == VALID
    kaputt = dict(bundle)
    kaputt["proposal"] = "geaendert"
    assert verify_review_bundle(kaputt) == MANIPULIERT
    dispatch = dispatch_to_reviewers(bundle, ["agent-a", "agent-b"],
                                     now="2026-12-10T07:30:00Z")
    assert len({d["bundle_id"] for d in dispatch}) == 1
    votes = [
        {"reviewer_id": "agent-a", "stance": "APPROVE",
         "bundle_id": bundle["bundle_id"], "cast_at": "2026-12-10T07:31:00Z"},
        {"reviewer_id": "agent-b", "stance": "REJECT",
         "bundle_id": bundle["bundle_id"], "cast_at": "2026-12-10T07:32:00Z"},
        {"reviewer_id": "agent-a", "stance": "APPROVE",
         "bundle_id": bundle["bundle_id"], "cast_at": "2026-12-10T07:33:00Z"},
    ]
    ergebnis = collect_votes(bundle, votes, now="2026-12-10T07:35:00Z")
    assert ergebnis["zaehler"] == {"APPROVE": 1, "REJECT": 1,
                                   "ABSTAIN": 0, "UNKNOWN": 0}
    zu_spaet = {"reviewer_id": "agent-c", "stance": "APPROVE",
                "bundle_id": bundle["bundle_id"],
                "cast_at": "2026-12-11T08:00:00Z"}
    status, _ = validate_vote(bundle, zu_spaet, now="2026-12-10T07:35:00Z")
    assert status == VERWORFEN_ZEITFENSTER
    zu_frueh = {"reviewer_id": "agent-c", "stance": "APPROVE",
                "bundle_id": bundle["bundle_id"],
                "cast_at": "2026-12-09T00:00:00Z"}
    status, _ = validate_vote(bundle, zu_frueh, now="2026-12-10T07:35:00Z")
    assert status == VERWORFEN_ZEITFENSTER
    print(json.dumps({"mechanismus": "getestet", "status": VALID,
                      "reale_gutachter": "NICHT_GEPRUEFT"}))
    return 0


def main(argv: Sequence[str] = None) -> int:
    parser = argparse.ArgumentParser(description="Quorum-Review-Bundle #167")
    parser.add_argument("--self-check", action="store_true",
                        help="Mechanismus-Selbstcheck mit SYNTHETIC_TEST_DATA")
    args = parser.parse_args(argv)
    if args.self_check:
        return _self_check()
    parser.print_usage()
    return 2


if __name__ == "__main__":
    sys.exit(main())
