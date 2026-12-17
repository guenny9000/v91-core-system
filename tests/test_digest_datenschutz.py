"""Datenschutz-Konzept-Tests (Befund C aus PR #831) gegen den echten Modulkern.

Pseudonymisierung != Anonymisierung. Kein Mock: alle Aussagen werden am
echten controller/garten_kompetenzregister.py und der echten Doku gepinnt.
"""
from __future__ import annotations

import inspect
import re
import tempfile
from pathlib import Path

from controller import garten_kompetenzregister as reg


def _flat(text: str) -> str:
    return re.sub(r"\s+", " ", text)


def test_1_pseudonym_docstring_states_no_anonymization():
    doc = inspect.getdoc(reg.pseudonym)
    assert doc is not None
    flat = _flat(doc)
    assert "KEINE Anonymisierung" in flat
    assert "Pseudonymisierung" in flat
    assert "re-identifizierbar" in flat
    assert "docs/V91-DIGEST-DATENSCHUTZ.md" in flat


def test_2_module_docstring_states_the_boundary():
    flat = _flat(inspect.getdoc(reg))
    assert "PSEUDONYMISIERUNG" in flat
    assert "KEINE garantierte Anonymisierung" in flat
    assert "Re-Identifizierung" in flat
    assert "docs/V91-DIGEST-DATENSCHUTZ.md" in flat


def test_3_old_overstrong_hint_is_gone_new_hint_is_honest():
    source = inspect.getsource(reg)
    assert "DIGEST != PERSONENBEZUG" not in source
    assert "DIGEST != ANONYMISIERUNG (NUR PSEUDONYMISIERUNG)" in source


def test_4_pseudonym_is_deterministic_and_short_hex():
    a = reg.pseudonym("Anna Berg")
    b = reg.pseudonym("Anna Berg")
    c = reg.pseudonym("Ben Coda")
    assert a == b
    assert a != c
    assert len(a) == 16
    int(a, 16)  # must be valid hex


def test_5_determinism_is_exactly_why_it_is_not_anonymity():
    # Same normalized name -> same digest: this determinism is the reason
    # a digest is NOT anonymity for small name universes.
    assert reg.pseudonym("Anna Berg") == reg.pseudonym("anna bErG")


def test_6_vier_augen_freigabe_records_only_digests_no_names():
    with tempfile.TemporaryDirectory() as tmp:
        r = reg.KompetenzRegister(str(Path(tmp) / "register.jsonl"))
        out = r.vier_augen_freigabe(
            modul_id="mod-a", pruefer_a="Anna Berg", pruefer_b="Ben Coda"
        )
        assert out == {"freigegeben": True, "grund": "ZWEI_UNABHAENGIGE_PRUEFER"}
        text = (Path(tmp) / "register.jsonl").read_text(encoding="utf-8")
        assert "Anna Berg" not in text
        assert "Ben Coda" not in text
        assert "pruefer_digest" in text
        assert "DIGEST != ANONYMISIERUNG (NUR PSEUDONYMISIERUNG)" in text


def test_7_doku_exists_and_pins_the_claims():
    path = Path(reg.__file__).resolve().parent.parent / "docs" / "V91-DIGEST-DATENSCHUTZ.md"
    assert path.is_file()
    flat = _flat(path.read_text(encoding="utf-8"))
    for phrase in (
        "PSEUDONYMISIERUNG != ANONYMISIERUNG",
        "Re-Identifizierung",
        "KEINE GEHEIMNISSE IM REPO",
        "Loeschbarkeit",
        "DOKUMENTIERT != IMPLEMENTIERT",
    ):
        assert phrase in flat


def test_8_meldung_stores_no_plaintext():
    with tempfile.TemporaryDirectory() as tmp:
        pfad = Path(tmp) / "register.jsonl"
        r = reg.KompetenzRegister(str(pfad))
        out = r.meldung_erfassen(thema="SONSTIGES", kurzfassung="Beispieltext")
        assert out["klartext_gespeichert"] is False
        assert "Beispieltext" not in str(out)
        assert len(out["fassung_digest"]) == 64
        assert "Beispieltext" not in pfad.read_text(encoding="utf-8")
