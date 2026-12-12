"""V91-SYSTEM-HEADER (AGATHON-SEALED v2.4)
STATUS: ACTIVE | VERIFICATION: REQUIRED (CLAIM != EVIDENCE)
AXIOM: Schöpfung dient dem Erhalt, der Regeneration und der Zukunft.
---------------------------------------------------------------------
Persistenter, manipulationsevidenter Vote-Store fuer das Agenten-Quorum
(Issue #167-Rest: Persistenz). Er speichert VOLLSTAENDIG VERIFIZIERTE
Stimmen (evaluate_consensus vorher, SPEICHERN != PRUEFEN) als
append-only JSONL-Datei mit SHA-256-Hashkette und liefert die
Replay-Floors (min_sequence_by_agent) fuer den NAECHSTEN Aufruf von
controller/agent_consensus.evaluate_consensus aus dem dauerhaft
gespeicherten Zustand (PERSISTENZ != SPEICHERUNG IM RAM).

REUSE statt Neubau:
- Schreibschutz: controller/ledger_lock.exclusive_ledger_lock
  (kritischer Abschnitt LESEN+SCHREIBEN, PR #529-Vertrag).
- Stimmenobjekt/Pruefung: controller/agent_consensus (Vote,
  evaluate_consensus). KEINE zweite Signaturpruefung hier: der Store
  verifiziert nur STRUKTUR + KETTE, nicht die Signatur gegen Keys
  (Schluessel bleiben beim Aufrufer, KEIN_GEHEIMNIS_IM_STORE).

Vertrag:
- append_vote: unter exklusivem Lock Kette neu laden und verifizieren,
  dann anhaengen. Manipulation -> VoteStoreError, KEINE stille Reparatur
  (KEINE_STUMME_KORREKTUR), KEIN Append auf kaputter Kette.
- Doppel-Schutz: identisches (agent_id, proposal_digest, epoch,
  sequence) wird verweigert (DOPPEL != ANHANG); der Store prueft NICHT
  auf inhaltlich widerspruechliche Zweit-Stimmen desselben Agenten
  (das bleibt evaluate_consensus: duplicate valid votes).
- read_state: liefert Votes + max. sequence je Agent (global, strikt
  fail-closed: ein hoeherer Sequence aus einem anderem Proposal senkt
  den Floor NIE).
- Genesis: prev_hash = 64 Nullen; Hashkette
  sha256(prev_hash + "|" + seq + "|" + kanonisches Vote-JSON).

Ehrliche Grenzen (bewusst, keine Luecken):
- Einzelrechner-Datei, NETZWEIT wird NICHTS gesperrt
  (Verteilung bleibt Foederation/#103).
- Der Store macht KEINE Entscheidung (RECHNEN != ENTSCHEIDEN):
  quorum, member_keys und epoch-Wechsel bleiben Aufrufer-Pflicht.
- SCRIPTED != RUNNING: kein Daemon, kein Timer, reine stdlib.
- HASH_CHAIN != WORM: Verfaelschung, Luecken und Umordnung werden
  erkannt; das ENTFERNEN letzter Zeilen bleibt ohne externen
  Kopf-Anker unentdeckt (Append-only ist ein Vertrag, kein Beweis).
"""
from __future__ import annotations

import hashlib
import json
import re
from dataclasses import dataclass
from pathlib import Path

from controller.agent_consensus import Vote
from controller.ledger_lock import exclusive_ledger_lock

FORMAT = "v91.vote_store.v1"
_GENESIS_PREV = "0" * 64
_HEX64 = re.compile(r"^[0-9a-f]{64}$")


class VoteStoreError(RuntimeError):
    """Vote-Store ist manipuliert oder die Anfrage ist unzulaessig."""


@dataclass(frozen=True)
class VoteStoreState:
    votes: tuple[Vote, ...]
    min_sequence_by_agent: dict[str, int]
    record_count: int
    last_hash: str


def _vote_json(vote: Vote) -> str:
    fields = {
        "agent_id": vote.agent_id, "proposal_digest": vote.proposal_digest,
        "epoch": vote.epoch, "sequence": vote.sequence,
        "issued_at": vote.issued_at, "approve": vote.approve,
        "signature": vote.signature,
    }
    return json.dumps(fields, sort_keys=True, separators=(",", ":"))


def _record_hash(prev_hash: str, seq: int, vote_json: str) -> str:
    payload = (prev_hash + "|" + str(seq) + "|" + vote_json).encode("utf-8")
    return hashlib.sha256(payload).hexdigest()


def _validate_vote_structure(vote: Vote) -> None:
    if (not isinstance(vote, Vote) or not isinstance(vote.agent_id, str)
            or not vote.agent_id.strip()
            or not isinstance(vote.proposal_digest, str)
            or not _HEX64.fullmatch(vote.proposal_digest)
            or not isinstance(vote.signature, str)
            or not _HEX64.fullmatch(vote.signature)):
        raise VoteStoreError("vote is not a structurally valid Vote")
    if any(type(v) is not int or v < 0
           for v in (vote.epoch, vote.sequence, vote.issued_at)):
        raise VoteStoreError("epoch, sequence and issued_at must be"
                             " non-negative integers")
    if type(vote.approve) is not bool:
        raise VoteStoreError("approve must be boolean")


def _parse_line(line: str, lineno: int) -> tuple[dict, int, str, str]:
    try:
        record = json.loads(line)
    except (ValueError, TypeError) as exc:
        raise VoteStoreError(f"line {lineno}: not valid JSON") from exc
    if (not isinstance(record, dict) or record.get("format") != FORMAT
            or type(record.get("seq")) is not int
            or not isinstance(record.get("prev_hash"), str)
            or not _HEX64.fullmatch(record["prev_hash"])
            or not isinstance(record.get("hash"), str)
            or not _HEX64.fullmatch(record["hash"])
            or not isinstance(record.get("vote"), dict)):
        raise VoteStoreError(f"line {lineno}: malformed record envelope")
    return record


def _vote_from_record(record: dict, lineno: int) -> Vote:
    raw = record["vote"]
    try:
        vote = Vote(
            agent_id=raw["agent_id"], proposal_digest=raw["proposal_digest"],
            epoch=raw["epoch"], sequence=raw["sequence"],
            issued_at=raw["issued_at"], approve=raw["approve"],
            signature=raw["signature"],
        )
    except (KeyError, TypeError) as exc:
        raise VoteStoreError(f"line {lineno}: incomplete vote fields") from exc
    _validate_vote_structure(vote)
    return vote


class VoteStore:
    """Append-only Stimmenarchiv EINER Datei (eine Instanz je Datei)."""

    def __init__(self, path: Path):
        if not isinstance(path, Path):
            path = Path(path)
        self._path = path

    @property
    def path(self) -> Path:
        return self._path

    def _read_verified(self) -> VoteStoreState:
        votes: list[Vote] = []
        floors: dict[str, int] = {}
        expected_seq = 0
        prev_hash = _GENESIS_PREV
        if self._path.exists():
            text = self._path.read_text(encoding="utf-8")
            for lineno, line in enumerate(text.splitlines(), start=1):
                if not line.strip():
                    continue
                record = _parse_line(line, lineno)
                if record["seq"] != expected_seq or record["prev_hash"] != prev_hash:
                    raise VoteStoreError(
                        f"line {lineno}: sequence or chain broken"
                        " (MANIPULATION != AKZEPTIERT)")
                vote = _vote_from_record(record, lineno)
                expected_hash = _record_hash(prev_hash, record["seq"],
                                             _vote_json(vote))
                if expected_hash != record["hash"]:
                    raise VoteStoreError(
                        f"line {lineno}: record hash mismatch"
                        " (MANIPULATION != AKZEPTIERT)")
                votes.append(vote)
                floors[vote.agent_id] = max(floors.get(vote.agent_id, -1),
                                           vote.sequence)
                prev_hash = record["hash"]
                expected_seq += 1
        return VoteStoreState(tuple(votes), floors, len(votes), prev_hash)

    def read_state(self) -> VoteStoreState:
        """Verifizierten Zustand lesen; Manipulation -> VoteStoreError."""
        with exclusive_ledger_lock(self._path):
            return self._read_verified()

    def append_vote(self, vote: Vote) -> int:
        """Eine verifizierte Stimme dauerhaft anhaengen; Rueckgabe: seq."""
        _validate_vote_structure(vote)
        with exclusive_ledger_lock(self._path):
            state = self._read_verified()
            for stored in state.votes:
                if (stored.agent_id == vote.agent_id
                        and stored.proposal_digest == vote.proposal_digest
                        and stored.epoch == vote.epoch
                        and stored.sequence == vote.sequence):
                    raise VoteStoreError(
                        "identical vote already stored"
                        " (DOPPEL != ANHANG)")
            seq = state.record_count
            prev_hash = state.last_hash
            vote_json = _vote_json(vote)
            record = {
                "format": FORMAT, "seq": seq, "prev_hash": prev_hash,
                "vote": json.loads(vote_json),
                "hash": _record_hash(prev_hash, seq, vote_json),
            }
            line = json.dumps(record, sort_keys=True,
                              separators=(",", ":")) + "\n"
            self._path.parent.mkdir(parents=True, exist_ok=True)
            with open(self._path, "a", encoding="utf-8") as fh:
                fh.write(line)
                fh.flush()
            return seq
