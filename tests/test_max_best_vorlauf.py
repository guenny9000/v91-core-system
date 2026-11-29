"""Tests: MAX-BEST-Vorlauf Purge-Audit (Betreiber-Direktive 29.11.2026).

stdlib-only, tempordner-basiert; KEINE Datei wird geloescht (Sonde).
Die CO2-Messstrecke nutzt ECHTES controller/impact.compute_impact mit
kleiner Handrechnungs-CSV (KEIN Mock).
"""
from __future__ import annotations

import inspect
import json
import pathlib
import subprocess
import sys
import tempfile
from datetime import datetime, timedelta, timezone

import controller.max_best_vorlauf as mv
from controller.max_best_vorlauf import (
    GROSS_BYTES,
    MIN_DUP_BYTES,
    NICHT_GEPRUEFT,
    VorlaufError,
    co2_bilanz,
    scan_tree,
    vorlauf_report,
)


def _now() -> datetime:
    return datetime(2026, 11, 29, 6, 0, tzinfo=timezone.utc)


def _tree() -> pathlib.Path:
    return pathlib.Path(tempfile.mkdtemp())


def test_exakte_duplikate_werden_als_purge_kandidaten_gemessen():
    root = _tree()
    (root / "a.txt").write_bytes(b"x" * 100)
    (root / "sub").mkdir()
    (root / "sub" / "b.txt").write_bytes(b"x" * 100)  # identischer Inhalt
    (root / "c.txt").write_bytes(b"y" * 100)  # anderer Inhalt
    hashes = scan_tree(root, "test")["hash_map"]
    gruppen = [v for v in hashes.values() if len(v) >= 2]
    assert len(gruppen) == 1 and len(gruppen[0]) == 2


def test_duplikate_ueber_baumgrenzen_global_gezaehlt():
    a, b = _tree(), _tree()
    (a / "dup.txt").write_bytes(b"d" * 300)
    (b / "kopie.txt").write_bytes(b"d" * 300)
    report = vorlauf_report([("a", str(a)), ("b", str(b))])
    assert report["purge"]["duplikat_gruppen_anzahl_global"] == 1
    gruppe = report["purge"]["duplikat_gruppen_global"][0]
    assert gruppe["behalte"]["baum"] in ("a", "b")
    assert gruppe["redundant"][0]["baum"] in ("a", "b")
    assert report["purge"]["duplikat_ersparnis_bytes_gesamt"] == 300
    assert report["ressourcen"]["speicher_ersparnis_bytes_rechnung"] == 300


def test_kleine_dateien_unter_mindestgroesse_keine_duplikate():
    root = _tree()
    (root / "a.txt").write_bytes(b"x" * (MIN_DUP_BYTES - 1))
    (root / "b.txt").write_bytes(b"x" * (MIN_DUP_BYTES - 1))
    report = scan_tree(root, "test")
    assert all(len(v) < 2 for v in report["hash_map"].values())


def test_leerdateien_ohne_platzhalter_werden_gemeldet():
    root = _tree()
    (root / "leer.log").write_bytes(b"")
    (root / ".gitkeep").write_bytes(b"")
    report = scan_tree(root, "test")
    assert report["leerdateien_anzahl"] == 1
    assert report["leerdateien"][0]["pfad"] == "leer.log"


def test_grossdateien_ueber_64kib_werden_gemeldet_nicht_gestrichen():
    root = _tree()
    (root / "gross.bin").write_bytes(b"g" * (GROSS_BYTES + 1))
    (root / "normal.bin").write_bytes(b"n" * 10)
    report = scan_tree(root, "test")
    assert report["grossdateien_anzahl"] == 1
    assert report["grossdateien"][0]["bytes"] == GROSS_BYTES + 1
    assert all(len(v) < 2 for v in report["hash_map"].values())


def test_symlinks_werden_nicht_gefolgt():
    root = _tree()
    ziel = _tree()
    (ziel / "dup.txt").write_bytes(b"z" * 200)
    (root / "echt.txt").write_bytes(b"z" * 200)
    (root / "link.txt").symlink_to(ziel / "dup.txt")
    report = scan_tree(root, "test")
    # echter Link zaehlt nicht als Datei -> nur 1 Exemplar im Baum
    assert report["dateien"] == 1
    assert all(len(v) < 2 for v in report["hash_map"].values())


def test_scan_verlangt_echte_verzeichnisse():
    root = _tree()
    for bad_pfad, bad_label in ((root / "gibt-es-nicht", "test"), (root, "   ")):
        try:
            scan_tree(bad_pfad, bad_label)
        except VorlaufError:
            pass
        else:
            raise AssertionError("ungueltige Eingabe muss fail-closed sein")


def test_gesamtreport_co2_bleibt_nicht_geprueft_ohne_messreihe():
    a = _tree()
    (a / "x.txt").write_bytes(b"q" * 150)
    (a / "y.txt").write_bytes(b"q" * 150)
    report = vorlauf_report([("core", str(a))])
    assert report["schema"] == "v91.max_best_vorlauf.v1"
    assert report["purge"]["modus"] == "NUR_MELDEN_NICHT_LOESCHEN"
    assert report["purge"]["duplikat_ersparnis_bytes_gesamt"] == 150
    assert report["co2"]["status"] == NICHT_GEPRUEFT
    assert "UNGEMESSEN" in report["co2"]["grund"]
    assert report["baeume"][0]["label"] == "core"


def test_gesamtreport_verlangt_gueltige_baeume():
    for bad in ([], [("nur-label",)]):
        try:
            vorlauf_report(bad)  # type: ignore[arg-type]
        except VorlaufError:
            pass
        else:
            raise AssertionError("ungueltige Baumliste muss abgelehnt werden")


def test_co2_nur_aus_echter_messreihe_reuse_impact():
    import csv

    tmp = _tree()
    start = _now()

    def _write(name: str, rows: list[dict]) -> str:
        path = tmp / name
        with open(path, "w", newline="", encoding="utf-8") as fh:
            writer = csv.DictWriter(fh, fieldnames=["timestamp", "value", "source_type"])
            writer.writeheader()
            writer.writerows(rows)
        return str(path)

    rows_base, rows_after = [], []
    for i in range(6):  # ueber MIN_SAMPLES-Default 5
        rows_base.append({
            "timestamp": (start + timedelta(hours=i)).isoformat(),
            "value": str(100 + i), "source_type": "direct_sensor",
        })
        rows_after.append({
            "timestamp": (start + timedelta(days=30) + timedelta(hours=i)).isoformat(),
            "value": str(80 + i), "source_type": "direct_sensor",
        })
    base = _write("base.csv", rows_base)
    after = _write("after.csv", rows_after)
    bilanz = co2_bilanz(
        csv_baseline=base, csv_after=after,
        measure="netzstromverbrauch", unit="kWh",
        co2_factor_kg_per_unit=0.4, co2_source="eigener Messpfad #101",
    )
    assert bilanz["messweg"] == "controller/impact.compute_impact"
    erg = bilanz["ergebnis"]
    # Handrechnung: Baseline 100..105 (Mittel 102.5), Nach 80..85 (Mittel 82.5)
    assert erg["saved_per_sample"] == 20.0
    assert abs(erg["co2_change_kg_per_sample"] - 8.0) < 1e-9
    assert erg["status"] == "VALID"
    # Rueckbindung in den Gesamtreport
    report = vorlauf_report([("core", str(tmp))], co2=bilanz)
    assert report["co2"]["messweg"] == "controller/impact.compute_impact"


def test_keine_datei_wird_geloescht():
    root = _tree()
    (root / "a.txt").write_bytes(b"q" * 150)
    (root / "b.txt").write_bytes(b"q" * 150)
    (root / "leer.txt").write_bytes(b"")
    scan_tree(root, "test")
    assert (root / "a.txt").exists()
    assert (root / "b.txt").exists()
    assert (root / "leer.txt").exists()


def test_modul_enthaelt_keine_loesch_oder_netz_primitive():
    source = inspect.getsource(mv)
    for forbidden in (
        "os.remove", "os.unlink", "shutil.rmtree", ".unlink()",
        "import socket", "import subprocess", "urllib", "requests",
    ):
        assert forbidden not in source, f"verbotenes Primitive im Modul: {forbidden}"


def test_cli_ausgabe_ist_gueltiges_json_und_failt_ohne_baum():
    root = _tree()
    (root / "dup1.txt").write_bytes(b"c" * 200)
    (root / "dup2.txt").write_bytes(b"c" * 200)
    repo_root = pathlib.Path(mv.__file__).resolve().parents[1]
    proc = subprocess.run(
        [sys.executable, "controller/max_best_vorlauf.py", "--baum", "test=" + str(root)],
        capture_output=True, text=True, cwd=repo_root,
    )
    assert proc.returncode == 0, proc.stderr
    report = json.loads(proc.stdout)
    assert report["purge"]["duplikat_ersparnis_bytes_gesamt"] == 200
    assert report["co2"]["status"] == NICHT_GEPRUEFT
    proc_bad = subprocess.run(
        [sys.executable, "controller/max_best_vorlauf.py"],
        capture_output=True, text=True, cwd=repo_root,
    )
    assert proc_bad.returncode == 2
