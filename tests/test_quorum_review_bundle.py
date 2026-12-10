"""Tests fuer controller/quorum_review_bundle.py (Issue #167, Stufe 1).

Alle Daten sind SYNTHETIC_TEST_DATA; KEIN Netz, KEIN Provider.
Lauffaehig als unittest und unter pytest (CI).
"""
from __future__ import annotations

import copy
import hashlib
import json
import pathlib
import sys
import unittest

_REPO_WURZEL = str(pathlib.Path(__file__).resolve().parent.parent)
if _REPO_WURZEL not in sys.path:
    sys.path.insert(0, _REPO_WURZEL)

from controller.quorum_review_bundle import (  # noqa: E402
    ANGENOMMEN,
    KONFLIKT_VERWORFEN,
    MANIPULIERT,
    VALID,
    VERWORFEN_ABGELAUFEN,
    VERWORFEN_BUNDLE_ID,
    VERWORFEN_BUNDLE_MANIPULIERT,
    VERWORFEN_FORM,
    VERWORFEN_ZEITFENSTER,
    bundle_expired,
    build_review_bundle,
    collect_votes,
    dispatch_to_reviewers,
    main as cli_main,
    validate_vote,
    verify_review_bundle,
)

_JETZT = "2026-12-10T07:30:00Z"
_DEADLINE = "2026-12-10T12:00:00Z"


def _bundle():
    return build_review_bundle(
        proposal="Beispiel-Vorschlag Energie-Modulvertrag",
        evidence_refs=["ledger://seq/26", "pr://793"],
        policy_version="v91-policy-2026-12-10",
        deadline=_DEADLINE,
        created_at="2026-12-10T07:00:00Z",
    )

class BuildTests(unittest.TestCase):
    def test_roundtrip_valid(self):
        b = _bundle()
        self.assertEqual(verify_review_bundle(b), VALID)
        self.assertEqual(len(b["bundle_id"]), 64)

    def test_deterministisch(self):
        self.assertEqual(_bundle()["bundle_id"], _bundle()["bundle_id"])

    def test_evidenz_dedup(self):
        b = build_review_bundle(
            proposal="x", evidence_refs=["a", "a", "b"],
            policy_version="p", deadline=_DEADLINE,
            created_at="2026-12-10T07:00:00Z")
        self.assertEqual(b["evidence_refs"], ["a", "b"])

    def test_leere_evidenz_verweigert(self):
        with self.assertRaises(ValueError):
            build_review_bundle(proposal="x", evidence_refs=[],
                                policy_version="p", deadline=_DEADLINE,
                                created_at="2026-12-10T07:00:00Z")

    def test_ungeeignete_evidenz_verweigert(self):
        with self.assertRaises(ValueError):
            build_review_bundle(proposal="x", evidence_refs=["ok", 3],
                                policy_version="p", deadline=_DEADLINE,
                                created_at="2026-12-10T07:00:00Z")

    def test_leeres_proposal_verweigert(self):
        with self.assertRaises(ValueError):
            build_review_bundle(proposal="  ", evidence_refs=["a"],
                                policy_version="p", deadline=_DEADLINE,
                                created_at="2026-12-10T07:00:00Z")

    def test_deadline_mit_timezone_pflicht(self):
        with self.assertRaises(ValueError):
            build_review_bundle(proposal="x", evidence_refs=["a"],
                                policy_version="p",
                                deadline="2026-12-10 12:00:00",
                                created_at="2026-12-10T07:00:00Z")

    def test_created_nach_deadline_verweigert(self):
        with self.assertRaises(ValueError):
            build_review_bundle(proposal="x", evidence_refs=["a"],
                                policy_version="p", deadline=_DEADLINE,
                                created_at="2026-12-11T07:00:00Z")

class VerifyTests(unittest.TestCase):
    def test_payload_mutation_manipuliert(self):
        b = _bundle()
        kaputt = copy.deepcopy(b)
        kaputt["policy_version"] = "andere-policy"
        self.assertEqual(verify_review_bundle(kaputt), MANIPULIERT)

    def test_bundle_id_manipuliert(self):
        b = _bundle()
        kaputt = copy.deepcopy(b)
        kaputt["bundle_id"] = "0" * 64
        self.assertEqual(verify_review_bundle(kaputt), MANIPULIERT)

    def test_fehlendes_feld_manipuliert(self):
        b = _bundle()
        kaputt = copy.deepcopy(b)
        del kaputt["deadline"]
        self.assertEqual(verify_review_bundle(kaputt), MANIPULIERT)

    def test_kein_objekt_manipuliert(self):
        self.assertEqual(verify_review_bundle("kein-dict"), MANIPULIERT)

    def test_abgelaufen(self):
        b = _bundle()
        self.assertTrue(bundle_expired(b, now="2026-12-10T12:00:01Z"))
        self.assertFalse(bundle_expired(b, now=_JETZT))


class DispatchTests(unittest.TestCase):
    def test_identische_bundle_id(self):
        b = _bundle()
        d = dispatch_to_reviewers(b, ["agent-a", "agent-b"], now=_JETZT)
        self.assertEqual(len(d), 2)
        self.assertEqual({x["reviewer_id"] for x in d},
                         {"agent-a", "agent-b"})
        self.assertEqual(len({x["bundle_id"] for x in d}), 1)

    def test_doppelte_instanz_verweigert(self):
        with self.assertRaises(ValueError):
            dispatch_to_reviewers(_bundle(), ["agent-a", "agent-a"],
                                  now=_JETZT)

    def test_leere_instanzliste_verweigert(self):
        with self.assertRaises(ValueError):
            dispatch_to_reviewers(_bundle(), [], now=_JETZT)

    def test_manipuliert_kein_dispatch(self):
        b = _bundle()
        b["proposal"] = "geaendert"
        with self.assertRaises(ValueError):
            dispatch_to_reviewers(b, ["agent-a"], now=_JETZT)

    def test_abgelaufen_kein_dispatch(self):
        with self.assertRaises(ValueError):
            dispatch_to_reviewers(_bundle(), ["agent-a"],
                                  now="2026-12-10T12:00:01Z")


class VoteTests(unittest.TestCase):
    def _stimme(self, **ueber):
        v = {"reviewer_id": "agent-a", "stance": "APPROVE",
             "bundle_id": _bundle()["bundle_id"],
             "cast_at": "2026-12-10T07:31:00Z"}
        v.update(ueber)
        return v

    def test_gueltige_stimme_angenommen(self):
        status, _ = validate_vote(_bundle(), self._stimme(), now=_JETZT)
        self.assertEqual(status, ANGENOMMEN)

    def test_falsche_stance_verworfen(self):
        status, _ = validate_vote(_bundle(),
                                  self._stimme(stance="MAYBE"), now=_JETZT)
        self.assertEqual(status, VERWORFEN_FORM)

    def test_fehlende_cast_at_verworfen(self):
        v = self._stimme()
        del v["cast_at"]
        status, _ = validate_vote(_bundle(), v, now=_JETZT)
        self.assertEqual(status, VERWORFEN_FORM)

    def test_fremde_bundle_id_verworfen(self):
        status, _ = validate_vote(_bundle(),
                                  self._stimme(bundle_id="1" * 64),
                                  now=_JETZT)
        self.assertEqual(status, VERWORFEN_BUNDLE_ID)

    def test_abgelaufene_stimme_verworfen(self):
        status, _ = validate_vote(_bundle(), self._stimme(),
                                  now="2026-12-10T12:00:01Z")
        self.assertEqual(status, VERWORFEN_ABGELAUFEN)

    def test_stimme_auf_manipuliertes_bundle_verworfen(self):
        b = _bundle()
        b["proposal"] = "geaendert"
        status, _ = validate_vote(b, self._stimme(), now=_JETZT)
        self.assertEqual(status, VERWORFEN_BUNDLE_MANIPULIERT)

    def test_kein_objekt_verworfen(self):
        status, _ = validate_vote(_bundle(), "kein-dict", now=_JETZT)
        self.assertEqual(status, VERWORFEN_FORM)


class ZeitfensterTests(unittest.TestCase):
    """Stufe-2-Haertung: cast_at muss im Zeitfenster [created_at, Deadline] liegen.

    now bleibt Deadline-Uhr, NICHT Stimm-Uhr (Bestands-Vertrag:
    test_gueltige_stimme hat cast_at NACH now und ist ANGENOMMEN).
    """

    def _stimme(self, **ueber):
        v = {"reviewer_id": "agent-a", "stance": "APPROVE",
             "bundle_id": _bundle()["bundle_id"],
             "cast_at": "2026-12-10T07:31:00Z"}
        v.update(ueber)
        return v

    def test_cast_at_vor_created_at_verworfen(self):
        status, grund = validate_vote(
            _bundle(), self._stimme(cast_at="2026-12-09T00:00:00Z"),
            now=_JETZT)
        self.assertEqual(status, VERWORFEN_ZEITFENSTER)
        self.assertIn("vor Bundle-Erstellung", grund)

    def test_cast_at_nach_deadline_verworfen(self):
        status, grund = validate_vote(
            _bundle(), self._stimme(cast_at="2026-12-10T13:00:00Z"),
            now=_JETZT)
        self.assertEqual(status, VERWORFEN_ZEITFENSTER)
        self.assertIn("nach Deadline", grund)

    def test_cast_at_nach_deadline_auch_nach_ablauf_verworfen(self):
        status, _ = validate_vote(
            _bundle(), self._stimme(cast_at="2026-12-10T13:00:00Z"),
            now="2026-12-10T12:00:01Z")
        self.assertEqual(status, VERWORFEN_ABGELAUFEN)

    def test_cast_at_genau_created_at_erlaubt(self):
        status, _ = validate_vote(
            _bundle(), self._stimme(cast_at="2026-12-10T07:00:00Z"),
            now=_JETZT)
        self.assertEqual(status, ANGENOMMEN)

    def test_cast_at_genau_deadline_erlaubt(self):
        status, _ = validate_vote(
            _bundle(), self._stimme(cast_at=_DEADLINE), now=_JETZT)
        self.assertEqual(status, ANGENOMMEN)

    def test_cast_at_nach_now_vor_deadline_erlaubt(self):
        status, _ = validate_vote(
            _bundle(), self._stimme(cast_at="2026-12-10T09:00:00Z"),
            now=_JETZT)
        self.assertEqual(status, ANGENOMMEN)

    def test_zeitfenster_stimme_nicht_gezaehlt(self):
        b = _bundle()
        stimmen = [
            {"reviewer_id": "a", "stance": "APPROVE",
             "bundle_id": b["bundle_id"],
             "cast_at": "2026-12-10T13:00:00Z"},
            {"reviewer_id": "b", "stance": "APPROVE",
             "bundle_id": b["bundle_id"],
             "cast_at": "2026-12-10T07:31:00Z"},
        ]
        e = collect_votes(b, stimmen, now=_JETZT)
        self.assertEqual(e["zaehler"]["APPROVE"], 1)
        self.assertEqual(e["instanzen_angenommen"], ["b"])
        self.assertEqual(e["verworfen"][0]["status"], VERWORFEN_ZEITFENSTER)

    def test_handgebauter_bundle_created_at_unlesbar_fail_closed(self):
        b = _bundle()
        kaputt = dict(b)
        kaputt["created_at"] = "not-a-date"
        payload = {feld: kaputt[feld] for feld in
                   ("proposal", "evidence_refs", "policy_version",
                    "deadline", "created_at", "schema")}
        kanon = json.dumps(payload, sort_keys=True,
                           separators=(",", ":"), ensure_ascii=True)
        kaputt["bundle_id"] = hashlib.sha256(
            kanon.encode("utf-8")).hexdigest()
        self.assertEqual(verify_review_bundle(kaputt), VALID)
        status, _ = validate_vote(kaputt, {
            "reviewer_id": "a", "stance": "APPROVE",
            "bundle_id": kaputt["bundle_id"],
            "cast_at": "2026-12-10T07:31:00Z"}, now=_JETZT)
        self.assertEqual(status, VERWORFEN_BUNDLE_MANIPULIERT)


class CollectTests(unittest.TestCase):
    def test_idempotente_wiederholung_zaehlt_einfach(self):
        b = _bundle()
        stimmen = [
            {"reviewer_id": "a", "stance": "APPROVE",
             "bundle_id": b["bundle_id"],
             "cast_at": "2026-12-10T07:31:00Z"},
            {"reviewer_id": "a", "stance": "APPROVE",
             "bundle_id": b["bundle_id"],
             "cast_at": "2026-12-10T07:32:00Z"},
        ]
        e = collect_votes(b, stimmen, now=_JETZT)
        self.assertEqual(e["zaehler"]["APPROVE"], 1)
        self.assertEqual(e["instanzen_angenommen"], ["a"])

    def test_konflikt_instanz_komplett_raus(self):
        b = _bundle()
        stimmen = [
            {"reviewer_id": "a", "stance": "APPROVE",
             "bundle_id": b["bundle_id"],
             "cast_at": "2026-12-10T07:31:00Z"},
            {"reviewer_id": "a", "stance": "REJECT",
             "bundle_id": b["bundle_id"],
             "cast_at": "2026-12-10T07:32:00Z"},
            {"reviewer_id": "b", "stance": "APPROVE",
             "bundle_id": b["bundle_id"],
             "cast_at": "2026-12-10T07:33:00Z"},
        ]
        e = collect_votes(b, stimmen, now=_JETZT)
        self.assertEqual(e["zaehler"]["APPROVE"], 1)
        self.assertEqual(e["instanzen_angenommen"], ["b"])
        self.assertEqual(e["verworfen"][0]["status"], KONFLIKT_VERWORFEN)

    def test_ordnungsunabhaengigkeit(self):
        b = _bundle()

        def stimme(rid, stance):
            return {"reviewer_id": rid, "stance": stance,
                    "bundle_id": b["bundle_id"],
                    "cast_at": "2026-12-10T07:31:00Z"}

        hin = [stimme("a", "APPROVE"), stimme("b", "REJECT")]
        her = [stimme("b", "REJECT"), stimme("a", "APPROVE")]
        self.assertEqual(collect_votes(b, hin, now=_JETZT)["zaehler"],
                         collect_votes(b, her, now=_JETZT)["zaehler"])

    def test_unknown_zaehlt_nicht_als_zustimmung(self):
        b = _bundle()
        stimmen = [{"reviewer_id": "a", "stance": "UNKNOWN",
                    "bundle_id": b["bundle_id"],
                    "cast_at": "2026-12-10T07:31:00Z"}]
        e = collect_votes(b, stimmen, now=_JETZT)
        self.assertEqual(e["zaehler"],
                         {"APPROVE": 0, "REJECT": 0,
                          "ABSTAIN": 0, "UNKNOWN": 1})


class CliTests(unittest.TestCase):
    def test_self_check_exit_null(self):
        self.assertEqual(cli_main(["--self-check"]), 0)

    def test_ohne_argument_exit_zwei(self):
        self.assertEqual(cli_main([]), 2)


if __name__ == "__main__":
    unittest.main()
