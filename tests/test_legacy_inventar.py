#!/usr/bin/env python3
"""Tests fuer controller/legacy_inventar.py (Issue #276 Rest: Legacy-Inventar je Node).

ASCII-pure. Nur echte Berechnungen und echte Dateien in tempfile
(Runner-Regel #525). KEINE Datenfiktion, KEIN Netz, kein Schreibzugriff
auf Bestaende ausserhalb der eigenen Erzeugung.
"""
import datetime
import hashlib
import os
import subprocess
import sys
import tempfile
import unittest

from controller.legacy_inventar import (
    BEFUND_DUPLIKAT,
    BEFUND_NICHT_LESBAR,
    BEFUND_SYMLINK,
    FORMAT_VERSION,
    KLASSIFIZIERUNGEN,
    NICHT_GEPRUEFT,
    LegacyInventarError,
    _self_check,
    inventarisieren,
    klassifizieren,
    main,
)

MODUL_PFAD = os.path.join(os.path.dirname(os.path.dirname(
    os.path.abspath(__file__))), "controller", "legacy_inventar.py")

FESTE_ZEIT = datetime.datetime(2026, 11, 30, 19, 0, 0,
                               tzinfo=datetime.timezone.utc)
def _jetzt_fix():
    return FESTE_ZEIT


class InventarTests(unittest.TestCase):
    def test_format_version_pin(self):
        self.assertEqual(FORMAT_VERSION, "v91.legacy_inventar.v1")

    def test_timestamp_bewusst_und_iso(self):
        with tempfile.TemporaryDirectory() as tmp:
            bericht = inventarisieren(
                tmp, now_provider=_jetzt_fix)
        self.assertEqual(bericht["timestamp"], "2026-11-30T19:00:00+00:00")

    def test_naiver_zeitstempel_verworfen(self):
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(LegacyInventarError):
                inventarisieren(
                    tmp, now_provider=lambda: datetime.datetime(2026, 11, 30))

    def test_leeres_verzeichnis(self):
        with tempfile.TemporaryDirectory() as tmp:
            bericht = inventarisieren(tmp)
        self.assertEqual(bericht["eintraege"], [])
        self.assertEqual(bericht["befunde"], [])
        self.assertEqual(bericht["duplikat_gruppen"], [])

    def test_normale_datei_evidenz(self):
        with tempfile.TemporaryDirectory() as tmp:
            pfad = os.path.join(tmp, "notiz.txt")
            with open(pfad, "wb") as handle:
                handle.write(b"v91")
            bericht = inventarisieren(tmp)
        self.assertEqual(len(bericht["eintraege"]), 1)
        eintrag = bericht["eintraege"][0]
        self.assertEqual(eintrag["pfad"], "notiz.txt")
        self.assertEqual(eintrag["bytes"], 3)
        self.assertEqual(eintrag["sha256"],
                         hashlib.sha256(b"v91").hexdigest())
        self.assertIsInstance(eintrag["mtime_utc"], int)

    def test_duplikat_befund_und_redundante_bytes(self):
        with tempfile.TemporaryDirectory() as tmp:
            for name in ("a.bin", "b.bin"):
                with open(os.path.join(tmp, name), "wb") as handle:
                    handle.write(b"1234567890")
            with open(os.path.join(tmp, "c.bin"), "wb") as handle:
                handle.write(b"anders")
            bericht = inventarisieren(tmp)
        self.assertEqual(len(bericht["duplikat_gruppen"]), 1)
        gruppe = bericht["duplikat_gruppen"][0]
        self.assertEqual(sorted(gruppe["pfade"]), ["a.bin", "b.bin"])
        self.assertEqual(gruppe["anzahl"], 2)
        self.assertEqual(gruppe["redundante_bytes"], 10)
        self.assertTrue(any(b["befund"] == BEFUND_DUPLIKAT
                           for b in bericht["befunde"]))

    def test_unterschiedliche_dateien_keine_gruppe(self):
        with tempfile.TemporaryDirectory() as tmp:
            for name, inhalt in (("x", b"eins"), ("y", b"zwei")):
                with open(os.path.join(tmp, name), "wb") as handle:
                    handle.write(inhalt)
            bericht = inventarisieren(tmp)
        self.assertEqual(bericht["duplikat_gruppen"], [])
        self.assertEqual(bericht["befunde"], [])

    def test_symlink_wird_gemeldet_nicht_verfolgt(self):
        with tempfile.TemporaryDirectory() as tmp:
            with open(os.path.join(tmp, "ziel.txt"), "wb") as handle:
                handle.write(b"ziel")
            os.symlink(os.path.join(tmp, "ziel.txt"),
                       os.path.join(tmp, "link.txt"))
            bericht = inventarisieren(tmp)
        symlink_befunde = [b for b in bericht["befunde"]
                           if b["befund"] == BEFUND_SYMLINK]
        self.assertEqual(len(symlink_befunde), 1)
        self.assertEqual(symlink_befunde[0]["pfad"], "link.txt")

    def test_symlink_verfolgen_fail_closed(self):
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(LegacyInventarError):
                inventarisieren(
                    tmp, follow_symlinks=True)

    def test_nicht_lesbar_ist_befund_nicht_crash(self):
        # Lese-/Zugriffsfehler werden ehrlich als Befund gefuehrt,
        # deterministisch nachgestellt ueber injizierte Lesefunktion
        # (KEINE umgebungshaengige chmod-000-Sonde: Runner-Regel #525).
        import controller.legacy_inventar as modul
        original = modul._sha256_datei
        def _kaputt(pfad):
            raise OSError("EACCES nachgestellt")
        modul._sha256_datei = _kaputt
        try:
            with tempfile.TemporaryDirectory() as tmp:
                pfad = os.path.join(tmp, "verschlossen.txt")
                with open(pfad, "wb") as handle:
                    handle.write(b"geheim")
                bericht = inventarisieren(tmp)
        finally:
            modul._sha256_datei = original
        befunge = [b for b in bericht["befunde"]
                   if b["befund"] == BEFUND_NICHT_LESBAR]
        self.assertEqual(len(befunge), 1)
        self.assertEqual(befunge[0]["pfad"], "verschlossen.txt")
        self.assertIn("EACCES", befunge[0]["fehler"])

    def test_root_fehlt_oder_falsch_fail_closed(self):
        for schlecht in (None, "", "/v91/gibt/nicht"):
            with self.assertRaises(LegacyInventarError):
                inventarisieren(schlecht)

    def test_inventar_veraendert_nichts(self):
        with tempfile.TemporaryDirectory() as tmp:
            for name, inhalt in (("a", b"eins"), ("b", b"eins")):
                with open(os.path.join(tmp, name), "wb") as handle:
                    handle.write(inhalt)
            vorher = sorted(os.listdir(tmp))
            inventarisieren(tmp)
            nachher = sorted(os.listdir(tmp))
        self.assertEqual(vorher, nachher)

    def test_keine_loeschfunktion_im_modul(self):
        quelle = open(MODUL_PFAD, "r", encoding="utf-8").read()
        for verboten in ("os.remove", "os.unlink", "shutil.rmtree",
                         "os.rmdir", "os.rename", "os.replace"):
            self.assertNotIn(verboten, quelle,
                             "SCHREIBZUGRIFF VERBOTEN: " + verboten)


class KlassifizierenTests(unittest.TestCase):
    def test_vollstaendige_klassifizierung(self):
        ergebnis = klassifizieren(
            "ERSETZEN", owner="sebastian", migrationsplan="plan.md",
            rollback="rollback.md", reviewer="steward",
            now_provider=_jetzt_fix)
        self.assertEqual(ergebnis["status"], "ERSETZEN")
        self.assertEqual(ergebnis["luecken"], [])
        self.assertEqual(ergebnis["timestamp"], "2026-11-30T19:00:00+00:00")

    def test_unvollstaendig_bleibt_nicht_geprueft(self):
        ergebnis = klassifizieren("ISOLIEREN", owner="sebastian")
        self.assertEqual(ergebnis["status"], NICHT_GEPRUEFT)
        self.assertEqual(sorted(ergebnis["luecken"]),
                         ["migrationsplan", "reviewer", "rollback"])
        self.assertNotIn("owner", ergebnis)

    def test_ungueltige_klassifizierung_fail_closed(self):
        with self.assertRaises(LegacyInventarError):
            klassifizieren("LOESCHEN")

    def test_klassifizierungen_pin(self):
        self.assertEqual(KLASSIFIZIERUNGEN,
                         ("UNTERSTUETZT", "ERSETZEN", "ISOLIEREN", "RUHESTELLEN"))
        self.assertEqual(NICHT_GEPRUEFT, "NICHT_GEPRUEFT")


class CliTests(unittest.TestCase):
    def test_self_check_exit_0(self):
        prozess = subprocess.run(
            [sys.executable, MODUL_PFAD, "--self-check"],
            capture_output=True, text=True, timeout=60)
        self.assertEqual(prozess.returncode, 0, prozess.stdout + prozess.stderr)
        self.assertIn("NICHT_GEPRUEFT", prozess.stdout)

    def test_root_fehlt_exit_2(self):
        prozess = subprocess.run(
            [sys.executable, MODUL_PFAD], capture_output=True, text=True,
            timeout=60)
        self.assertEqual(prozess.returncode, 2)

    def test_scan_ohne_befunde_exit_0_json(self):
        with tempfile.TemporaryDirectory() as tmp:
            with open(os.path.join(tmp, "einzig.txt"), "wb") as handle:
                handle.write(b"einzig")
            prozess = subprocess.run(
                [sys.executable, MODUL_PFAD, "--root", tmp, "--json"],
                capture_output=True, text=True, timeout=60)
        self.assertEqual(prozess.returncode, 0)
        self.assertIn(FORMAT_VERSION, prozess.stdout)

    def test_duplikate_exit_1(self):
        with tempfile.TemporaryDirectory() as tmp:
            for name in ("a", "b"):
                with open(os.path.join(tmp, name), "wb") as handle:
                    handle.write(b"gleich")
            prozess = subprocess.run(
                [sys.executable, MODUL_PFAD, "--root", tmp],
                capture_output=True, text=True, timeout=60)
        self.assertEqual(prozess.returncode, 1)


if __name__ == "__main__":
    unittest.main()
