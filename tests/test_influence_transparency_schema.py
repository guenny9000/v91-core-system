#!/usr/bin/env python3
"""Structural contract tests for the proposed public influence record schema.

These tests do not execute a JSON Schema validator and do not validate real
records. They pin the published Draft-07 contract and its safety boundaries.
"""
from __future__ import annotations

import json
import pathlib
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
SCHEMA_PATH = ROOT / "schemas" / "influence-transparency-record.schema.json"
DOC_PATH = ROOT / "docs" / "MAX-BEST-PUBLIC-INFLUENCE-TRANSPARENCY.md"


class InfluenceTransparencySchemaTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.schema = json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))
        cls.doc = DOC_PATH.read_text(encoding="utf-8")

    def test_schema_is_draft7_strict_object(self):
        self.assertEqual(
            self.schema["$schema"],
            "http://json-schema.org/draft-07/schema#",
        )
        self.assertEqual(self.schema["type"], "object")
        self.assertIs(self.schema["additionalProperties"], False)

    def test_required_top_level_contract_is_complete(self):
        required = set(self.schema["required"])
        self.assertTrue({
            "schema_version", "record_id", "recorded_at_utc",
            "jurisdiction", "subject", "activity", "decision_context",
            "evidence", "assessment",
        }.issubset(required))

    def test_subject_is_organization_level_not_person_level(self):
        subject = self.schema["properties"]["subject"]
        self.assertIs(subject["additionalProperties"], False)
        entity_types = subject["properties"]["entity_type"]["enum"]
        self.assertNotIn("person", entity_types)
        self.assertNotIn("private_individual", entity_types)
        self.assertNotIn("email", subject["properties"])
        self.assertNotIn("phone", subject["properties"])
        self.assertNotIn("home_address", subject["properties"])

    def test_evidence_requires_public_https_provenance(self):
        evidence = self.schema["properties"]["evidence"]
        self.assertGreaterEqual(evidence["minItems"], 1)
        item = evidence["items"]
        self.assertIs(item["additionalProperties"], False)
        self.assertIn("publisher", item["required"])
        self.assertIn("published_at", item["required"])
        self.assertIn("retrieved_at", item["required"])
        self.assertEqual(item["properties"]["url"]["pattern"], "^https://")

    def test_corroborated_requires_multiple_records_primary_and_review(self):
        rule = self.schema["allOf"][0]
        self.assertEqual(
            rule["if"]["properties"]["assessment"]["properties"]["status"]["const"],
            "CORROBORATED",
        )
        then = rule["then"]
        self.assertGreaterEqual(then["properties"]["evidence"]["minItems"], 2)
        self.assertIn("contains", then["properties"]["evidence"])
        self.assertEqual(
            then["properties"]["evidence"]["contains"]["properties"]["source_class"]["const"],
            "primary",
        )
        self.assertIn("review_role", then["properties"]["assessment"]["required"])
        self.assertIn("reviewed_at", then["properties"]["assessment"]["required"])

    def test_no_guilt_or_corruption_verdict_field(self):
        assessment_fields = set(self.schema["properties"]["assessment"]["properties"])
        self.assertNotIn("guilt", assessment_fields)
        self.assertNotIn("corruption_finding", assessment_fields)
        self.assertNotIn("criminality", assessment_fields)
        statuses = self.schema["properties"]["assessment"]["properties"]["status"]["enum"]
        self.assertEqual(statuses, ["DOCUMENTED", "CORROBORATED", "DISPUTED", "UNKNOWN"])

    def test_amount_and_currency_are_paired(self):
        rules = self.schema["properties"]["activity"]["allOf"]
        self.assertEqual(len(rules), 2)
        self.assertEqual(rules[0]["then"]["required"], ["amount_currency"])
        self.assertEqual(rules[1]["then"]["required"], ["amount"])

    def test_corrections_are_linked_and_documented(self):
        self.assertIn("supersedes_record_id", self.schema["properties"])
        self.assertIn("append-only supersession", self.doc)
        self.assertIn("do not silently overwrite", self.doc.lower())

    def test_document_disclaims_live_register_and_truth_claims(self):
        self.assertIn("PROPOSED DATA CONTRACT", self.doc)
        self.assertIn("not a live register", self.doc.lower())
        self.assertIn("schema validates data shape only", self.doc.lower())
        self.assertIn("lawfully public", self.doc)

    def test_draft7_compatibility(self):
        raw = SCHEMA_PATH.read_text(encoding="utf-8")
        self.assertNotIn('"minContains"', raw)
        self.assertNotIn('"unevaluatedProperties"', raw)


if __name__ == "__main__":
    unittest.main()
