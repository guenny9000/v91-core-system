"""Tests fuer controller/esp32_meter_parsers.py (SYNTHETISCHE Fixtures).

REAL != SYNTHETIC: Diese Tests pruefen innere Konsistenz, KEINE
echten Zaehlertelegramme. VORLAGE != ECHTLAUF.
"""
import struct
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from controller import esp32_meter_parsers as p


def _sml_telegram(power_w):
    body = b"\x00" * 12 + p.OBIS_POWER_TOTAL + b"\x55" + struct.pack(">i", power_w)
    # SML-konform: 5-Byte-End-Sequenz + 3 Padding-Bytes, dann CRC16
    frame_wo_crc = p.SML_START + body + p.SML_END + b"\x00\x00\x00"
    crc = p._crc16_x25(frame_wo_crc)
    return frame_wo_crc + struct.pack("<H", crc)


def test_sml_gueltig_einspeisung():
    ok, surplus = p.parse_sml_verified(_sml_telegram(-1234))
    assert ok and surplus == 1234.0


def test_sml_bezug_kein_ueberschuss():
    ok, surplus = p.parse_sml_verified(_sml_telegram(500))
    assert ok and surplus == 0.0


def test_sml_crc_fehler_fail_closed():
    t = bytearray(_sml_telegram(-100))
    t[-1] ^= 0xFF
    ok, surplus = p.parse_sml_verified(bytes(t))
    assert not ok and surplus == 0.0


def test_sml_ohne_obis_fail_closed():
    ok, surplus = p.parse_sml_verified(p.SML_START + b"\x00" * 20 + p.SML_END + b"\x00\x00\x00" + b"\x00\x00")
    assert not ok and surplus == 0.0


def test_sml_leer_und_unvollstaendig():
    assert p.parse_sml_verified(b"") == (False, 0.0)
    assert p.parse_sml_verified(b"\x1b\x1b\x1b") == (False, 0.0)


def test_modbus_request_roundtrip_crc():
    req = p.build_modbus_read_request(1, 0x0034)
    assert len(req) == 8
    assert p._modbus_crc16(req[:6]) == struct.unpack("<H", req[6:8])[0]


def test_modbus_float32_einspeisung_und_bezug():
    def resp(value):
        payload = struct.pack(">Bbb", 1, 0x04, 4) + struct.pack(">f", value)
        return payload + struct.pack("<H", p._modbus_crc16(payload))
    ok, surplus = p.parse_modbus_float32_verified(resp(-300.5), 1)
    assert ok and surplus == 300.5
    ok2, surplus2 = p.parse_modbus_float32_verified(resp(450.0), 1)
    assert ok2 and surplus2 == 0.0


def test_modbus_fehler_fail_closed():
    good = struct.pack(">Bbb", 1, 0x04, 4) + struct.pack(">f", -100.0)
    good = good + struct.pack("<H", p._modbus_crc16(good))
    assert p.parse_modbus_float32_verified(b"", 1) == (False, 0.0)
    assert p.parse_modbus_float32_verified(good, 2) == (False, 0.0)  # Slave
    bad = bytearray(good); bad[7] ^= 0xFF
    assert p.parse_modbus_float32_verified(bytes(bad), 1) == (False, 0.0)


def test_kodierung_und_agathon_header():
    root = Path(__file__).resolve().parents[1]
    # Parser: UTF-8 (Agathon-Header-Zeile enthaelt Umlaute, Pflicht laut
    # tests/test_agathon_header.py); Rest bleibt ASCII-pure.
    root.joinpath("controller/esp32_meter_parsers.py").read_text(encoding="utf-8")
    for f in ("tests/test_esp32_meter_parsers.py", "docs/V91-ESP32-ZAEHLER-PARSER.md"):
        root.joinpath(f).read_text(encoding="ascii")
