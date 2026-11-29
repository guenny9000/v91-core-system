"""Tests: MAX-BEST-Vorlauf Purge-Audit-Inventur (Issues #649/#650, 29.11.2026).

stdlib-only, tempordner-basiert; KEINE Datei wird geloescht (Sonde).
Die CO2-Messstrecke nutzt ECHTES controller/impact.compute_impact mit
kleiner Handrechnungs-CSV (KEIN Mock). Einzige Ausnahme: ein
unittest.mock-Patch simuliert einen Berechtigungsfehler, weil die
Sandbox als root laeuft und echte chmod-Sperren nicht greifen
(ROOT_SANDBOX_GRENZE, ehrlich dokumentiert).
"""
from __future__ import annotations

import inspect
import json
import os
import pathlib
import subprocess
import sys
import tempfile
import unittest.mock
from datetime import datetime, timedelta, timezone

import controller.max_best_vorlauf as mv
from controller.max_best_vorlauf import (
    GROSS_BYTES,
    KANDIDAT_STATUS,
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


def test_identische_inhalte_werden_als_kandidaten_gemessen():
    root = _tree()
    (root / "a.txt").write_bytes(b"x" * 100)
    (root / "sub").mkdir()
    (root / "sub" / "b.txt").write_bytes(b"x" * 100)  # identischer Inhalt
    (root / "c.txt").write_bytes(b"y" * 100)  # anderer Inhalt
    hashes = scan_tree(root, "test")["hash_map"]
    gruppen = [v for v in hashes.values() if len(v) >= 2]
    assert len(gruppen) == 1 and len(gruppen[0]) == 2


def test_kandidaten_ueber_baumgrenzen_global_gezaehlt():
    a, b = _tree(), _tree()
    (a / "dup.txt").write_bytes(b"d" * 300)
    (b / "kopie.txt").write_bytes(b"d" * 300)
    report = vorlauf_report([("a", str(a)), ("b", str(b))])
    kand = report["kandidaten"]
    assert kand["identical_content_kandidaten_anzahl_global"] == 1
    gruppe = kand["identical_content_kandidaten_global"][0]
    assert gruppe["bewertung"] == KANDIDAT_STATUS
    assert gruppe["vorkommen_anzahl"] == 2
    assert {v["baum"] for v in gruppe["vorkommen"]} == {"a", "b"}
    # OBERGRENZE ueber logische Bytes: 1 Vorkommen x 300 zaehlt NICHT
    assert kand["identische_inhalte_bytes_logisch_obergrenze"] == 300


def test_identischer_inhalt_ist_kandidat_nicht_redundanz_nachweis():
    """Issue #649 Kern: 'redundant'/'behalte' darf nicht behauptet werden."""
    a = _tree()
    (a / "paket.txt").write_bytes(b"k" * 200)
    (a / "deploy").mkdir()
    (a / "deploy" / "paket.txt").write_bytes(b"k" * 200)
    report = vorlauf_report([("core", str(a))])
    source = json.dumps(report, ensure_ascii=True)
    assert "redundant" not in source
    assert "behalte" not in source
    kand = report["kandidaten"]
    assert kand["bewertung"] == KANDIDAT_STATUS
    # legitime Gruende + Pruefliste MUSS der Report fuehren
    assert any("Deploy" in g for g in kand["legitime_gruende_identischer_dateien"])
    assert any("Backup" in g for g in kand["legitime_gruende_identischer_dateien"])
    assert "Wiederherstellung" in kand["pruefliste_vor_loesch_empfehlung"]
    assert "Hardlink-/Dateisystem-Verhalten" in kand["pruefliste_vor_loesch_empfehlung"]


def test_keine_realisierte_oder_physische_ersparnis_behauptet():
    """Issue #649: nichts geloescht -> realisiert NICHT_GEPRUEFT, nie 0-Ersatz."""
    a = _tree()
    (a / "x.txt").write_bytes(b"q" * 150)
    (a / "y.txt").write_bytes(b"q" * 150)
    report = vorlauf_report([("core", str(a))])
    assert report["ausfuehrung"]["geloeschte_dateien"] == 0
    assert report["ausfuehrung"]["realisierte_ersparnis_bytes"] == NICHT_GEPRUEFT
    assert report["ressourcen"]["physische_speicher_ersparnis"]["status"] == NICHT_GEPRUEFT
    assert "Hardlinks" in report["ressourcen"]["physische_speicher_ersparnis"]["grund"]
    assert report["ressourcen"]["identische_inhalte_bytes_logisch_obergrenze"] == 150


def test_hardlinks_zaehlen_logisch_physisch_bleibt_nicht_geprueft():
    """Issue #649: Hardlink-Vorkommen sind logische Kandidaten; physische
    Freigabe waere NULL, der Report behauptet sie nicht (Root-Sandbox: os.link)."""
    root = _tree()
    (root / "original.bin").write_bytes(b"h" * 400)
    (root / "hardlink.bin").write_bytes(b"")  # wird gleich ueberschrieben
    os.remove(root / "hardlink.bin")
    os.link(root / "original.bin", root / "hardlink.bin")
    assert (root / "hardlink.bin").stat().st_nlink == 2
    report = vorlauf_report([("core", str(root))])
    kand = report["kandidaten"]
    assert kand["identical_content_kandidaten_anzahl_global"] == 1
    # logische Obergrenze bleibt Rechnung; physische bleibt NICHT_GEPRUEFT
    assert kand["identische_inhalte_bytes_logisch_obergrenze"] == 400
    assert report["ressourcen"]["physische_speicher_ersparnis"]["status"] == NICHT_GEPRUEFT


def test_sparse_datei_zaehlt_logisch_nicht_physisch():
    """Issue #649: Sparse File - logische Groesse (st_size) wird gezaehlt,
    die physische Belegung ist hier NICHT_GEPRUEFT (nicht behauptet)."""
    root = _tree()
    sparse = root / "sparse.bin"
    with open(sparse, "wb") as fh:
        fh.seek(200_000)
        fh.write(b"\x00")
    assert sparse.stat().st_size == 200_001
    report = scan_tree(root, "test")
    assert report["grossdateien_anzahl"] == 1  # PRUEFHINWEIS, kein Ballast-Urteil
    voll = vorlauf_report([("core", str(root))])
    assert voll["ressourcen"]["physische_speicher_ersparnis"]["status"] == NICHT_GEPRUEFT


def test_gross_und_leerdateien_sind_pruefhinweise_kein_ballast_urteil():
    root = _tree()
    (root / "gross.bin").write_bytes(b"g" * (GROSS_BYTES + 1))
    (root / "leer.log").write_bytes(b"")
    (root / ".gitkeep").write_bytes(b"")
    report = scan_tree(root, "test")
    assert report["grossdateien"][0]["hinweis"] == "PRUEFHINWEIS_GROSSDATEI_TRIAGE"
    assert report["leerdateien"][0]["hinweis"] == "PRUEFHINWEIS_LEERDATEI"
    assert report["leerdateien_anzahl"] == 1


def test_kleine_dateien_unter_mindestgroesse_keine_kandidaten():
    root = _tree()
    (root / "a.txt").write_bytes(b"x" * (MIN_DUP_BYTES - 1))
    (root / "b.txt").write_bytes(b"x" * (MIN_DUP_BYTES - 1))
    report = scan_tree(root, "test")
    assert all(len(v) < 2 for v in report["hash_map"].values())


def test_leerer_baum_liefert_leeren_report():
    root = _tree()
    report = vorlauf_report([("leer", str(root))])
    assert report["schema"] == "v91.max_best_vorlauf.v2"
    assert report["kandidaten"]["identical_content_kandidaten_anzahl_global"] == 0
    assert report["kandidaten"]["identische_inhalte_bytes_logisch_obergrenze"] == 0
    assert report["baeume"][0]["dateien"] == 0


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


def test_berechtigungsfehler_werden_fail_closed_propagiert():
    """Issue #650: Lesefehler duerfen nie still uebersprungen werden.
    Root-Sandbox kann chmod nicht nutzen -> EIN unittest.mock-Patch
    simuliert PermissionError (dokumentierte Ausnahme, KEIN Messwert-Mock)."""
    root = _tree()
    (root / "a.txt").write_bytes(b"p" * 200)
    (root / "b.txt").write_bytes(b"p" * 200)
    with unittest.mock.patch("builtins.open", side_effect=PermissionError("denied")):
        try:
            scan_tree(root, "test")
        except VorlaufError:
            pass
        else:
            raise AssertionError("Lesefehler muss als VorlaufError fail-closed kommen")


def test_scan_verlangt_echte_verzeichnisse():
    root = _tree()
    datei = root / "datei.txt"
    datei.write_bytes(b"x")
    for bad_pfad, bad_label in (
        (root / "gibt-es-nicht", "test"),
        (datei, "test"),
        (root, "   "),
    ):
        try:
            scan_tree(bad_pfad, bad_label)
        except VorlaufError:
            pass
        else:
            raise AssertionError("ungueltige Eingabe muss fail-closed sein")


def test_report_ist_reproduzierbar():
    """Issue #650: reproduzierbare Reports (zwei Laeufe, identisches JSON)."""
    a, b = _tree(), _tree()
    (a / "dup.txt").write_bytes(b"d" * 300)
    (b / "kopie.txt").write_bytes(b"d" * 300)
    r1 = vorlauf_report([("a", str(a)), ("b", str(b))])
    r2 = vorlauf_report([("a", str(a)), ("b", str(b))])
    assert json.dumps(r1, sort_keys=True) == json.dumps(r2, sort_keys=True)


def test_header_behauptet_keine_getaktete_steward_ausfuehrung():
    """Issue #650: GEPLANT != AUSGEFUEHRT. Der Header darf den alten
    unbelegten Satz nicht mehr fuehren und muss den ehrlichen Status nennen."""
    source = mv.__doc__ or ""
    assert "rufen diesen Vorlauf vor" not in source
    assert "vor jedem Durchlauf auf" not in source
    assert "GEPLANT != AUSGEFUEHRT" in source
    assert "SCRIPTED != INSTALLED" in source


def test_routine_workflow_ruft_vorlauf_read_only_auf():
    """Issue #650 Abnahme: der getaktete Workflow ruft EINEN read-only
    Core-Baum-Scan auf (Inventurwerte), sonst ist die Doku-Behauptung falsch."""
    repo_root = pathlib.Path(mv.__file__).resolve().parents[1]
    wf = (repo_root / ".github" / "workflows" / "v91_routine_check.yml").read_text(
        encoding="utf-8"
    )
    assert "controller.max_best_vorlauf" in wf or "max_best_vorlauf.py" in wf
    assert wf.count("read-only") >= 2  # Kommentar + Schritt-Beschreibung


def test_gesamtreport_co2_bleibt_nicht_geprueft_ohne_messreihe():
    a = _tree()
    (a / "x.txt").write_bytes(b"q" * 150)
    (a / "y.txt").write_bytes(b"q" * 150)
    report = vorlauf_report([("core", str(a))])
    assert report["schema"] == "v91.max_best_vorlauf.v2"
    assert report["ausfuehrung"]["modus"] == "READ_ONLY_INVENTUR"
    assert (
        report["kandidaten"]["identische_inhalte_bytes_logisch_obergrenze"] == 150
    )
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
    kand = report["kandidaten"]
    assert kand["identische_inhalte_bytes_logisch_obergrenze"] == 200
    assert kand["identical_content_kandidaten_global"][0]["bewertung"] == KANDIDAT_STATUS
    assert report["ausfuehrung"]["realisierte_ersparnis_bytes"] == NICHT_GEPRUEFT
    assert report["co2"]["status"] == NICHT_GEPRUEFT
    proc_bad = subprocess.run(
        [sys.executable, "controller/max_best_vorlauf.py"],
        capture_output=True, text=True, cwd=repo_root,
    )
    assert proc_bad.returncode == 2
