# -*- coding: utf-8 -*-
"""Tests fuer controller/pzem_treiber.py (NUR-LESEND, fail-closed).

VORLAGE != ECHTLAUF: Alle Frames sind synthetische Fixtures nach der
v3-Protokollbeschreibung; KEIN echtes Geraet in diesen Tests.
"""

import sys
import unittest

sys.path.insert(0, ".")
from controller import pzem_treiber as pt


def antwort_frame(daten20: bytes, adresse: int = 0x01) -> bytes:
    rumpf = bytes([adresse, pt.FUNKTION_LESEN, 0x14]) + daten20
    crc = pt.crc16_modbus(rumpf)
    return rumpf + bytes([crc & 0xFF, (crc >> 8) & 0xFF])


def beispiel_daten() -> bytes:
    # U=2300 (230.0V), I=1500 (1.500A), P=3450 (345.0W),
    # E=100000 (100000.0Wh), f=5000 (500.0Hz), PF=980 (9.80), Alarm=0
    def u16(v):
        return bytes([v & 0xFF, (v >> 8) & 0xFF])
    return (u16(2300) + u16(1500) + u16(0) + u16(3450) + u16(0)
            + u16(100000 & 0xFFFF) + u16(100000 >> 16)
            + u16(5000) + u16(980) + u16(0))


class TestCrc(unittest.TestCase):
    def test_referenzvektor(self):
        self.assertEqual(pt.crc16_modbus(b"123456789"), 0x4B37)

    def test_keine_bytes_fail(self):
        with self.assertRaises(pt.PzemError):
            pt.crc16_modbus("kein-bytes")


class TestAnfrage(unittest.TestCase):
    def test_laenge_und_aufbau(self):
        a = pt.baue_leseanfrage()
        self.assertEqual(len(a), 8)
        self.assertEqual(a[:2], bytes([0x01, 0x04]))
        self.assertEqual(a[2:6], bytes([0x00, 0x00, 0x00, 0x0A]))

    def test_broadcast_0xf8_nicht_lesbar(self):
        with self.assertRaises(pt.PzemError):
            pt.baue_leseanfrage(0xF8)

    def test_adresse_null_ungueltig(self):
        with self.assertRaises(pt.PzemError):
            pt.baue_leseanfrage(0x00)


class TestAntwortpruefung(unittest.TestCase):
    def test_gueltige_antwort_liefert_daten(self):
        f = antwort_frame(beispiel_daten())
        daten = pt.pruefe_antwort(f)
        self.assertEqual(len(daten), 20)

    def test_crc_fehler_fail(self):
        f = bytearray(antwort_frame(beispiel_daten()))
        f[-1] ^= 0xFF
        with self.assertRaises(pt.PzemError):
            pt.pruefe_antwort(bytes(f))

    def test_falsche_adresse_fail(self):
        f = antwort_frame(beispiel_daten(), adresse=0x02)
        with self.assertRaises(pt.PzemError):
            pt.pruefe_antwort(f)

    def test_zu_kurz_fail(self):
        with self.assertRaises(pt.PzemError):
            pt.pruefe_antwort(b"\x01\x04\x14")

    def test_falsche_laenge_fail(self):
        f = antwort_frame(beispiel_daten())[:-1]
        with self.assertRaises(pt.PzemError):
            pt.pruefe_antwort(f)

    def test_exception_frame_fail(self):
        crc = pt.crc16_modbus(b"\x01\x84\x02")
        f = b"\x01\x84\x02" + bytes([crc & 0xFF, (crc >> 8) & 0xFF])
        with self.assertRaises(pt.PzemError):
            pt.pruefe_antwort(f)

    def test_falsche_funktion_fail(self):
        f = bytearray(antwort_frame(beispiel_daten()))
        f[1] = 0x03
        with self.assertRaises(pt.PzemError):
            pt.pruefe_antwort(bytes(f))


class TestLeser(unittest.TestCase):
    def test_messung_valid(self):
        f = antwort_frame(beispiel_daten())
        les = pt.PzemLeser(write_fn=lambda b: None, read_fn=lambda n: f)
        m = les.lese("2026-12-10T00:00:00Z")
        self.assertEqual(m.status, pt.STATUS_VALID)
        self.assertAlmostEqual(m.spannung_v, 230.0)
        self.assertAlmostEqual(m.strom_a, 1.5)
        self.assertAlmostEqual(m.leistung_w, 345.0)
        self.assertAlmostEqual(m.energie_wh, 100000.0)
        self.assertAlmostEqual(m.frequenz_hz, 500.0)
        self.assertAlmostEqual(m.leistungsfaktor, 9.8)
        self.assertFalse(m.alarm_aktiv)
        self.assertEqual(m.zeitstempel, "2026-12-10T00:00:00Z")

    def test_ohne_transport_fail_closed(self):
        m = pt.PzemLeser().lese()
        self.assertEqual(m.status, pt.STATUS_FEHLER)
        self.assertIsNone(m.spannung_v)  # NIE 0-Ersatz

    def test_wiederholung_danach_erfolg(self):
        f = antwort_frame(beispiel_daten())
        # kontrollierte Variante: erst kaputtes CRC, dann gutes Frame
        frame_bad = antwort_frame(beispiel_daten())[:-2] + b"\x00\x00"
        frames = [frame_bad, f]
        les = pt.PzemLeser(
            write_fn=lambda b: None,
            read_fn=lambda n: frames.pop(0))
        m = les.lese()
        self.assertEqual(m.status, pt.STATUS_VALID)

    def test_versuchsaufbrauch_fail_closed(self):
        frame_bad = antwort_frame(beispiel_daten())[:-2] + b"\x00\x00"
        les = pt.PzemLeser(versuche=2, write_fn=lambda b: None,
                           read_fn=lambda n: frame_bad)
        m = les.lese()
        self.assertEqual(m.status, pt.STATUS_FEHLER)
        self.assertIn("Versuchsaufbrauch", m.fehlermeldung)
        self.assertIsNone(m.energie_wh)

    def test_transport_ausnahme_fail_closed(self):
        def read_fn(n):
            raise OSError("Schnittstelle nicht offen")
        les = pt.PzemLeser(write_fn=lambda b: None, read_fn=read_fn)
        m = les.lese()
        self.assertEqual(m.status, pt.STATUS_FEHLER)
        self.assertIn("Transport", m.fehlermeldung)
        self.assertIsNone(m.leistung_w)

    def test_alarmregister_aktiv(self):
        daten = bytearray(beispiel_daten())
        daten[18] = 0x01  # Alarm-Register != 0
        f = antwort_frame(bytes(daten))
        les = pt.PzemLeser(write_fn=lambda b: None, read_fn=lambda n: f)
        m = les.lese()
        self.assertEqual(m.status, pt.STATUS_VALID)
        self.assertTrue(m.alarm_aktiv)


class TestZaehlerDifferenz(unittest.TestCase):
    def test_normal(self):
        d, status = pt.zaehler_differenz(100.0, 160.5)
        self.assertEqual((d, status), (60.5, pt.STATUS_VALID))

    def test_ruecksetzer_kein_wert(self):
        d, status = pt.zaehler_differenz(500.0, 3.0)
        self.assertIsNone(d)
        self.assertEqual(status, pt.STATUS_ZAEHLER_RESET)

    def test_unbekannt_bleibt_nicht_geprueft(self):
        d, status = pt.zaehler_differenz(None, 100.0)
        self.assertIsNone(d)
        self.assertEqual(status, pt.STATUS_NICHT_GEPRUEFT)
        d2, status2 = pt.zaehler_differenz(100.0, None)
        self.assertIsNone(d2)
        self.assertEqual(status2, pt.STATUS_NICHT_GEPRUEFT)

    def test_grenze_genau_gleich(self):
        d, status = pt.zaehler_differenz(100.0, 100.0)
        self.assertEqual((d, status), (0.0, pt.STATUS_VALID))


class TestSelbstpruefung(unittest.TestCase):
    def test_selfcheck_exit_0(self):
        self.assertEqual(pt._selbstpruefung(), 0)


class TestGrenzen(unittest.TestCase):
    def test_header_pflichtzeile_und_ehrlichkeit(self):
        import inspect
        text = inspect.getsource(pt)
        self.assertIn("CLAIM != EVIDENCE", text)
        self.assertIn("VORLAGE != ECHTLAUF", text)
        self.assertIn("NICHT_GEPRUEFT", text)
        self.assertIn("Schöpfung dient dem Erhalt", text)

    def test_broadcast_nur_konstante_kein_lesen(self):
        self.assertEqual(pt.BROADCAST_ADRESSE, 0xF8)
        self.assertNotEqual(pt.DEFAULT_ADRESSE, 0xF8)


if __name__ == "__main__":
    unittest.main()