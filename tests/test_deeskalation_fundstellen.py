"""Tests für exakte, unveränderte Fundstellen im Originaltext."""
from __future__ import annotations

import pathlib
import sys
import unittest

CONTROLLER = pathlib.Path(__file__).resolve().parent.parent / "controller"
if str(CONTROLLER) not in sys.path:
    sys.path.insert(0, str(CONTROLLER))

from deeskalation_fundstellen import erkenne_fundstellen


class TestFundstellen(unittest.TestCase):
    def test_exact_span_points_to_original_text(self):
        text = "Vorher: Du Vollidiot! Danach."
        result = erkenne_fundstellen(text)
        self.assertEqual(len(result), 1)
        item = result[0]
        self.assertEqual(item["original_treffer"], "Vollidiot")
        self.assertEqual(text[item["start"]:item["end"]], "Vollidiot")
        self.assertEqual(item["muster"], "BESCHIMPUNG")

    def test_case_is_preserved(self):
        text = "DU IDIOT!"
        item = erkenne_fundstellen(text)[0]
        self.assertEqual(item["original_treffer"], "IDIOT")
        self.assertEqual(text[item["start"]:item["end"]], "IDIOT")

    def test_multiple_matches_are_ordered_by_position(self):
        text = "Rache und später Idiot."
        result = erkenne_fundstellen(text)
        self.assertEqual(
            [item["original_treffer"] for item in result],
            ["Rache", "Idiot"],
        )
        self.assertEqual(
            [item["start"] for item in result],
            sorted(item["start"] for item in result),
        )

    def test_unicode_word_boundary_blocks_embedded_match(self):
        self.assertEqual(erkenne_fundstellen("Brache _rache rache_"), [])

    def test_no_match_returns_empty_list(self):
        self.assertEqual(erkenne_fundstellen("Sachliche Kritik bleibt erlaubt."), [])

    def test_empty_or_non_string_fails_closed(self):
        for value in (" ", None, 42):
            with self.subTest(value=value), self.assertRaises(ValueError):
                erkenne_fundstellen(value)

    def test_original_input_is_not_modified(self):
        text = "Du Idiot."
        before = text[:]
        erkenne_fundstellen(text)
        self.assertEqual(text, before)


if __name__ == "__main__":
    unittest.main()
