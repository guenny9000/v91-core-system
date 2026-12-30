"""
V91-SYSTEM-HEADER (AGATHON-SEALED v2.4)
---------------------------------------------------------------------
STATUS: ACTIVE | VERIFICATION: REQUIRED (CLAIM != EVIDENCE)
AXIOM: Schöpfung dient dem Erhalt, der Regeneration und der Zukunft.
---------------------------------------------------------------------
Exakte Fundstellen fuer den Deeskalations-Muster-Detektor (PR #909).

Additive Hilfsfunktion: liefert Originaltext-Spannen (Python-String-Indizes)
zu lexikalischen Treffern. Keine Bewertung, Umschreibung oder Entscheidung.
Die bestehende API in deeskalation_muster.py bleibt unveraendert.

Grenzlogik (kanonisch, REUSE): dieselbe Zeichenklasse wie in
deeskalation_muster._musterausdruck ([0-9a-zäöüß] vor/nach dem Treffer
verboten). Statt den Gesamttext zu lower()n (kanonischer Weg) wird hier
re.IGNORECASE auf dem ORIGINALtext verwendet, damit start/end exakt in
den Original-String zeigen. Regressionstests sichern die Aequivalenz der
Treffermenge mit erkenne_muster(). Bekannter Restunterschied: Zeichen,
die unter re.IGNORECASE zusaetzlich falten (z.B. U+017F), koennen in
exotischen Texten abweichen; das Lexikon ist deutsch, die Tests pinnen
die Aequivalenz.
"""
from __future__ import annotations

import re
from typing import Any

import deeskalation_muster as muster


def _fundstellen_ausdruck(phrase: str) -> re.Pattern:
    quelle = re.escape(phrase.lower())
    return re.compile(
        r"(?<![0-9a-zäöüß])" + quelle + r"(?![0-9a-zäöüß])",
        flags=re.IGNORECASE,
    )


def erkenne_fundstellen(text: Any) -> list[dict]:
    """Liefert Kategorie, Lexikonphrase, exakten Originaltreffer und Spanne.

    start/end sind 0-basierte Python-String-Indizes; end ist exklusiv.
    Wortgrenzen wie im kanonischen Detektor (kein Buchstabe/Ziffer/
    Umlaut direkt vor/nach dem Treffer). Die Reihenfolge ist
    deterministisch: Textposition, Ende, Kategorie, Lexikonphrase.
    Der Eingabetext wird nicht veraendert.
    """
    original = muster._pruefe_text_argument(text)
    treffer: list[dict] = []
    gesehen: set[tuple[str, str, int, int]] = set()

    for kategorie in sorted(muster.MUSTER_LEXIKON):
        for phrase in muster.MUSTER_LEXIKON[kategorie]:
            for match in _fundstellen_ausdruck(phrase).finditer(original):
                key = (kategorie, phrase, match.start(), match.end())
                if key in gesehen:
                    continue
                gesehen.add(key)
                treffer.append(
                    {
                        "muster": kategorie,
                        "lexikon_phrase": phrase,
                        "original_treffer": original[match.start():match.end()],
                        "start": match.start(),
                        "end": match.end(),
                    }
                )

    return sorted(
        treffer,
        key=lambda item: (
            item["start"], item["end"], item["muster"], item["lexikon_phrase"]
        ),
    )
