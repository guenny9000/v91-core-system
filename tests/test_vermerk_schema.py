#!/usr/bin/env python3
"""
V91-SYSTEM-HEADER (AGATHON-SEALED v2.4)
---------------------------------------------------------------------
STATUS: ACTIVE | VERIFICATION: REQUIRED (CLAIM != EVIDENCE)
AXIOM: Schöpfung dient dem Erhalt, der Regeneration und der Zukunft.
---------------------------------------------------------------------
Pinnende Tests fuer schemas/vermerk.schema.json (Issue #815,
Mitwirk-Punkt "Schema-Validierung als JSON-Schema unter schemas/").

Prinzip (ABLEITUNG != ZWEITE_WAHRHEIT): das Schema ist eine
ABGELEITUNG des kanonischen Registers in controller/
oeffentliche_vermerke.py. Diese Tests verriegeln die Ableitung
gegen Abweichung: jede Aenderung im Modulkern, die die Form
veraendert, muss das Schema nachfuehren (und umgekehrt wird ein
alleinstehendes Schema-Update ohne Kernfaelle ROT).

Ehrliche Grenzen:
- SCHEMA-KONFORM != WAHR: Formpruefung belegt keine Aussage.
- Das Schema prueft KEINE Geheimnisse (SECRET-Pruefung bleibt im
  Modulkern, secret_scan HIGH_SIGNAL_PATTERNS) und KEINE
  Kennung-Eindeutigkeit (Register-Zustand, kein Feldwert).
- KEIN 'jsonschema'-Paket (pip in der Sandbox verboten): die
  strukturellen Sonden sind stdlib-only gegen die JSON-Datei.
"""
from __future__ import annotations

import json
import pathlib
import re
import sys
import tempfile

_HERE = pathlib.Path(__file__).resolve().parent
_ROOT = _HERE.parent
if sys.path and pathlib.Path(sys.path[0]).resolve() == _HERE:
    sys.path.pop(0)
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

from controller import oeffentliche_vermerke as ov  # noqa: E402

SCHEMA_PFAD = _ROOT / "schemas" / "vermerk.schema.json"


def _schema() -> dict:
    with SCHEMA_PFAD.open(encoding="utf-8") as fh:
        return json.load(fh)


def test_schema_existiert_und_ist_valide_json():
    assert SCHEMA_PFAD.exists(), "schemas/vermerk.schema.json fehlt"
    schem = _schema()
    assert isinstance(schem, dict)
    assert schem.get("$schema") == "http://json-schema.org/draft-07/schema#"
    assert schem.get("type") == "object"
    assert schem.get("additionalProperties") is False, (
        "unbekannte Felder muessen fail-closed bleiben (Modulkern-Paritaet)"
    )


def test_felddeckung_entspricht_modulkern():
    """Ableitungssperre: Schema-Felder == ERLAUBTE_FELDER im Modulkern."""
    schem = _schema()
    assert frozenset(schem["properties"]) == ov.ERLAUBTE_FELDER, (
        "Schema-Felder weichen vom Modulkern ab (ABLEITUNG != ZWEITE_WAHRHEIT): "
        + str(sorted(frozenset(schem["properties"]) ^ ov.ERLAUBTE_FELDER))
    )


def test_pflichtfelder_entsprechen_modulkern():
    """Kanonische Form: PFLICHTFELDER + stets gesetzter Default 'gewinn'."""
    schem = _schema()
    assert frozenset(schem["required"]) == frozenset(ov.PFLICHTFELDER) | {"gewinn"}


def test_status_und_gewinn_kataloge_entsprechen_modulkern():
    schem = _schema()
    assert list(schem["properties"]["status"]["enum"]) == sorted(ov.STATUS_WERTE)
    assert list(schem["properties"]["gewinn"]["enum"]) == sorted(ov.GEWINN_WERTE)


def test_kennung_muster_und_textgrenzen_entsprechen_modulkern():
    schem = _schema()
    props = schem["properties"]
    assert props["kennung"]["pattern"] == ov.KENNUNG_MUSTER.pattern, (
        "kennung-Pattern weicht vom Modulkern ab"
    )
    assert props["kennung"]["maxLength"] == 64
    for feld in ("behauptung", "quelle", "pruefung", "bereich"):
        assert props[feld]["maxLength"] == ov.MAX_TEXT, feld + " maxLength weicht ab"
        assert props[feld]["minLength"] == 1, feld + " muss nicht-leer sein"


def test_belegt_bedingung_entspricht_modulkern():
    """BELEGT ohne quelle/pruefung: Schema-Bedingung UND Kernverweigerung."""
    schem = _schema()
    bedingung = schem.get("allOf")
    assert isinstance(bedingung, list) and bedingung, "allOf-BELEGT-Bedingung fehlt"
    if_then = bedingung[0]
    assert if_then["if"]["properties"]["status"]["const"] == "BELEGT"
    assert sorted(if_then["then"]["required"]) == ["pruefung", "quelle"]
    # Live-Sonde am Modulkern (gleiche Regel, andere Schicht):
    with tempfile.TemporaryDirectory() as tmp:
        reg = ov.OeffentlicheVermerke(str(pathlib.Path(tmp) / "v.jsonl"))
        try:
            reg.anlegen(
                {
                    "kennung": "sonde-belegt-ohne",
                    "datum": "2026-12-14T06:00:00+00:00",
                    "behauptung": "Sonde: BELEGT ohne Quelle muss scheitern",
                    "status": "BELEGT",
                }
            )
        except ov.VermerkFehler:
            pass
        else:
            raise AssertionError("Modulkern nahm BELEGT ohne quelle auf (CLAIM != EVIDENCE verletzt)")


def test_kanonischer_record_validiert_gegen_schema_struktur():
    """Round-Trip: ein vom Kern GESPEICHERTER Payload hat nur Schema-Felder."""
    with tempfile.TemporaryDirectory() as tmp:
        pfad = str(pathlib.Path(tmp) / "v.jsonl")
        reg = ov.OeffentlicheVermerke(pfad)
        reg.anlegen(
            {
                "kennung": "roundtrip.belegt",
                "datum": "2026-12-14T06:05:00+01:00",
                "behauptung": "Round-Trip-Sonde: gespeicherter Payload bleibt in der Schema-Form",
                "status": "BELEGT",
                "quelle": "fixture://roundtrip (SYNTHETIC_TEST_DATA)",
                "pruefung": "Fixture-Pruefung im Test, KEINE reale Messung (SYNTHETIC_TEST_DATA)",
                "gewinn": "RESSOURCE",
                "bereich": "Testbereich",
            }
        )
        with open(pfad, encoding="utf-8") as fh:
            payload = json.loads(fh.read().strip())["payload"]
    schem = _schema()
    assert frozenset(payload) <= frozenset(schem["properties"]), (
        "gespeicherter Payload enthaelt Felder ausserhalb des Schemas"
    )
    for schluessel, wert in payload.items():
        assert isinstance(wert, str) and wert, schluessel + " muss nicht-leerer Text sein"
        assert len(wert) <= ov.MAX_TEXT or schluessel == "kennung"


def test_schema_dokumentiert_kein_geheimnis_und_kein_zweiten_kanon():
    """Negativ-Sonden: kein Geheimnisfeld, keine zweite Wahrheit im Text."""
    roh = SCHEMA_PFAD.read_text(encoding="utf-8")
    schem = _schema()
    props = schem["properties"]
    for verboten in ("token", "password", "secret", "signature", "schluessel"):
        assert verboten not in props, "Geheimnis-artiges Feld hat im Schema nichts verloren"
    assert "ZWEITE_WAHRHEIT" in roh or "ALLEINVERBINDLICH" in schem["description"], (
        "Ableitungs- und Alleinverbindlichkeits-Hinweis fehlt"
    )
    assert re.search(r"SCHEMA-KONFORM != WAHR", roh), "Ehrlichkeitsgrenze fehlt"


def test_kein_zweites_statusfeld_oder_wirkungsfeld():
    schem = _schema()
    for fremd in ("wirkung", "evidenz_score", "verified", "wirk_id", "impact"):
        assert fremd not in schem["properties"], (
            fremd + " gehoert nicht in die Vermerk-Form (NO_DUPLICATE, WIRKUNG bleibt im Wirkungspfad)"
        )


def _alle() -> list:
    return [v for k, v in sorted(globals().items()) if k.startswith("test_") and callable(v)]


if __name__ == "__main__":
    fehl = 0
    for fn in _alle():
        try:
            fn()
            print("PASS", fn.__name__)
        except AssertionError as exc:
            fehl += 1
            print("FAIL", fn.__name__, "->", exc)
    print("ERGEBNIS", len(_alle()) - fehl, "/", len(_alle()))
    sys.exit(0 if fehl == 0 else 1)
