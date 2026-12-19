#!/usr/bin/env python3
"""V91-SYSTEM-HEADER (AGATHON-SEALED v2.4)
---------------------------------------------------------------------
STATUS: ACTIVE | VERIFICATION: REQUIRED (CLAIM != EVIDENCE)
AXIOM: Schoepfung dient dem Erhalt, der Regeneration und der Zukunft.
---------------------------------------------------------------------
Pinnende Tests fuer docs/V91-KLEINE-LOESUNGEN-2026-12-19.md
(Issue #815 Mitwirk-Punkt: kleine Loesungen mit Zahl, Quelle,
Datum). BEISPIEL != EIGENE MESSUNG: die Tests verriegeln, dass
keine externe Zahl als eigene Messung oder V91-Wirkung behauptet
wird (UNKNOWN != PASS, NO_FIKTIVE_QUELLEN).
"""
from __future__ import annotations

import pathlib
import re
import unittest

_DOC_NAME = "V91-KLEINE-LOESUNGEN-2026-12-19.md"


def _doc_text() -> str:
    root = pathlib.Path(__file__).resolve().parents[1]
    path = root / "docs" / _DOC_NAME
    if not path.is_file():
        raise FileNotFoundError(str(path))
    return path.read_text(encoding="utf-8")


def _flat(text: str) -> str:
    return re.sub(r"\s+", " ", text)


class KleineLoesungenDocTests(unittest.TestCase):
    def setUp(self) -> None:
        self.text = _doc_text()
        self.flat = _flat(self.text)

    def test_doc_ascii_pure(self) -> None:
        self.assertTrue(all(ord(c) < 128 for c in self.text),
                        "Doku muss ASCII-pure sein")

    def test_vier_loesungen_vorhanden(self) -> None:
        for titel in ("Gemeinschaftsgarten", "Regenwassernutzung",
                      "Reparaturwerkstatt", "Saatgutbank"):
            self.assertIn(titel, self.flat, titel)

    def test_zahlen_mit_quelle_und_datum(self) -> None:
        self.assertIn("5,45 kg", self.flat)
        self.assertIn("1200 aktive", self.flat)
        self.assertIn("6.000 Sorten", self.flat)
        self.assertIn("17.000 Mitglieder", self.flat)
        self.assertIn("21.05.2026", self.flat)
        # 4 Loesungen, aber 5 Quellenangaben (Arche Noah: 2 Quellen)
        self.assertEqual(self.flat.count("abgerufen 19.12.2026"), 5)

    def test_quell_urls_existent(self) -> None:
        for url in ("gartenleistungen.de/projekt/methoden/nahrungsmittel",
                    "umweltbundesamt.de/system/files/document/Factsheet_Regenwasser",
                    "de.wikipedia.org/wiki/Repair-Caf%C3%A9",
                    "de.wikipedia.org/wiki/Arche_Noah_(Verein)"):
            self.assertIn(url, self.flat, url)

    def test_keine_eigene_messung_behauptet(self) -> None:
        self.assertIn("BEISPIEL != EIGENE MESSUNG", self.flat)
        self.assertIn("EXTERN_BELEGT != WIRKUNGS-NACHWEIS", self.flat)
        # Eigenmessungs-Woerter duerfen nicht als V91-Status auftreten
        self.assertNotIn("EIGENE MESSUNG: BELEGT", self.flat)

    def test_sekundaerquellen_und_nicht_geprueft_markiert(self) -> None:
        self.assertIn("SEKUNDAERQUELLE", self.flat)
        self.assertIn("NICHT GEPRUEFT", self.flat)
        self.assertIn("Divergenz", self.flat)

    def test_keine_einsparungszahl_fuer_v91(self) -> None:
        self.assertIn("KEINE Einsparungs-Behauptung", self.flat)
        self.assertIn("WIRKUNG AUSSEN != REGISTRIEREN INNEN", self.flat)
        self.assertIn("TEIL D WIRKUNG (V91-eigene): UNKNOWN", self.flat)

    def test_abgrenzung_no_duplicate(self) -> None:
        self.assertIn("Abgrenzung (NO_DUPLICATE)", self.flat)
        self.assertIn("GARTEN_EDENDORF", self.flat)
        self.assertIn("oeffentliche_vermerke", self.flat)

    def test_ubafund_kein_pauschal_euro(self) -> None:
        self.assertIn("KEINE pauschale Einsparungszahl", self.flat)

    def test_regeln_verankert(self) -> None:
        for reg in ("REUSE_BEFORE_BUILD", "NO_DUPLICATE_SYSTEMS",
                    "KEINE_STUMME_KORREKTUR", "CLAIM != EVIDENCE"):
            self.assertIn(reg, self.flat, reg)


if __name__ == "__main__":
    unittest.main()
