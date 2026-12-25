"""Archiv-Schutz: verhindert, dass ein gekuerzter Abruf unbemerkt gepusht wird.

Hintergrund: Am 25.12.2026 wurde ein auf 1204 Zeichen gekuerztes Archiv
versehentlich gepusht. Die Pipeline wurde rot, weil Tests 0 Session-Eintraege
fanden. Dieser Test meldet die Ursache direkt und frueh.
"""
from pathlib import Path

ARCHIVE = Path("docs/archive/V91-ARCHITEKTUR-AENDERUNGSLOG.md")
MIN_CHARS = 100_000


def test_archive_not_truncated():
    assert ARCHIVE.exists(), f"Archiv fehlt: {ARCHIVE}"
    text = ARCHIVE.read_text(encoding="utf-8")
    assert len(text) >= MIN_CHARS, (
        f"Archiv verdaechtig kurz: {len(text)} Zeichen, "
        f"erwartet mindestens {MIN_CHARS}. "
        "Wahrscheinlich gekuerzter Abruf. Nicht pushen, "
        "volles Archiv wiederherstellen."
    )
