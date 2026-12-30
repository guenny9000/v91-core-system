"""Tests für exakte, unveränderte Fundstellen im Originaltext (PR #909)."""
from __future__ import annotations

import pathlib
import sys
import unittest

CONTROLLER = pathlib.Path(__file__).resolve().parent.parent / "controller"
if str(CONTROLLER) not in sys.path:
    sys.path.insert(0, str(CONTROLLER))

import deeskalation_muster as muster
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

    def test_word_boundary_blocks_letters_canonical_class(self):
        # Kanonische Grenzlogik ([0-9a-zäöüß]): Buchstaben blockieren,
        # Unterstriche nicht (Abgrenzung zur frueheren \w-Variante).
        result = erkenne_fundstellen("Brache _rache rache_")
        self.assertEqual(
            [item["original_treffer"] for item in result], ["rache", "rache"]
        )
        self.assertEqual(erkenne_fundstellen("Brache"), [])
        self.assertEqual(erkenne_fundstellen("Xrache"), [])
        self.assertEqual(erkenne_fundstellen("9rache"), [])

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


class TestKonsistenzMitKanonischemDetektor(unittest.TestCase):
    """Regression: Fundstellen und kanonischer Detektor muessen dieselbe
    Treffermenge (Kategorien + Lexikonphrasen) liefern (REUSE-Sicherung)."""

    TEXTE = [
        "Vorher: Du Vollidiot! Danach.",
        "DU IDIOT!",
        "Rache und später Idiot.",
        "Brache _rache rache_",
        "Sachliche Kritik bleibt erlaubt.",
        "Alle sind schuld, immer alle.",
        "Du wirst sterben, das ist das Ende aller Dinge!",
        "Schädling und Unkraut, Abschaum der Nation.",
        ".schädling. SCHÄDLING!",
    ]

    def test_gleiche_treffermenge_wie_erkenne_muster(self):
        for text in self.TEXTE:
            with self.subTest(text=text):
                erkannt = {
                    b["muster"]: set(b["belege"]) for b in muster.erkenne_muster(text)
                }
                fund: dict[str, set] = {}
                for f in erkenne_fundstellen(text):
                    fund.setdefault(f["muster"], set()).add(f["lexikon_phrase"])
                self.assertEqual(erkannt, fund)

    def test_spannen_schneiden_original_treffer(self):
        for text in self.TEXTE:
            for item in erkenne_fundstellen(text):
                with self.subTest(text=text, item=item):
                    self.assertEqual(
                        text[item["start"]:item["end"]], item["original_treffer"]
                    )
                    self.assertEqual(
                        item["original_treffer"].lower(), item["lexikon_phrase"]
                    )


if __name__ == "__main__":
    unittest.main()
