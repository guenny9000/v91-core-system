import json
from pathlib import Path

from scripts.v91_substance_template import inject_substance


def test_inject_substance_adds_required_fields():
    record = {"id": "r-1", "value": 42}
    patched = inject_substance(record, klassifizierung="messwert")

    assert "_v91_substance" in patched
    sub = patched["_v91_substance"]
    required = {
        "ausgangswert",
        "brutto_gewinn",
        "gegenrechnung",
        "netto_bilanz",
        "unsicherheit",
        "klassifizierung",
        "created_at_utc",
    }
    assert required.issubset(set(sub.keys()))
    assert sub["klassifizierung"] == "messwert"


def test_inject_substance_keeps_original_fields():
    record = {"id": "r-2", "name": "alpha"}
    patched = inject_substance(record)
    assert patched["id"] == "r-2"
    assert patched["name"] == "alpha"


def test_inject_substance_rejects_non_dict():
    try:
        inject_substance("not-a-dict")
        assert False, "expected TypeError"
    except TypeError:
        assert True
