"""
V91 – Exakte Fundstellen für den Deeskalations-Muster-Detektor.

Additive Hilfsfunktion: liefert Originaltext-Spannen (Python-String-Indizes)
zu lexikalischen Treffern. Keine Bewertung, Umschreibung oder Entscheidung.
Die bestehende API in deeskalation_muster.py bleibt unverändert.
"""
from __future__ import annotations

import re
from typing import Any

import deeskalation_muster as muster


def erkenne_fundstellen(text: Any) -> list[dict]:
    """Liefert Kategorie, Lexikonphrase, exakten Originaltreffer und Spanne.

    start/end sind 0-basierte Python-String-Indizes; end ist exklusiv.
    Unicode-Wortgrenzen verhindern auch Treffer neben Unterstrichen.
    Die Reihenfolge ist deterministisch: Textposition, Ende, Kategorie,
    Lexikonphrase. Der Eingabetext wird nicht verändert.
    """
    original = muster._pruefe_text_argument(text)
    treffer: list[dict] = []
    gesehen: set[tuple[str, str, int, int]] = set()

    for kategorie in sorted(muster.MUSTER_LEXIKON):
        for phrase in muster.MUSTER_LEXIKON[kategorie]:
            ausdruck = re.compile(
                r"(?<!\w)" + re.escape(phrase) + r"(?!\w)",
                flags=re.IGNORECASE,
            )
            for match in ausdruck.finditer(original):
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
