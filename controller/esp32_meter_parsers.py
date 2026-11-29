"""
V91-SYSTEM-HEADER (AGATHON-SEALED v2.4)
---------------------------------------------------------------------
STATUS: ACTIVE | VERIFICATION: REQUIRED (CLAIM != EVIDENCE)
AXIOM: Schoepfung dient dem Erhalt, der Regeneration und der Zukunft.
---------------------------------------------------------------------
ESP32-Zaehler-Parser-Vorlage: SML (IR-Lesekopf) und Modbus RTU.

Quelle: Betreiber-Uebergabe 30.11.2026 (Fremd-Entwurf, aufgenommen
nach Sichtung; Ergaenzung zu docs/V91-ESP32-HARD-OFF-KNOTEN.md #671).

Wirksamkeitsgrenzen (bindend):
- VORLAGE != ECHTLAUF: Die SML-Ende/CRC-Abgrenzung folgt der im
  Fremd-Entwurf angenommenen Struktur und MUSS vor jedem Schalten an
  einem ECHTEN Mitschnitt des Betreiber-Zaehlers validiert werden
  (REAL != SYNTHETIC; Fixture-Tests pruefen NUR innere Konsistenz).
- Scaler (0,1 W vs 1 W) und Modbus-Registeradresse sind
  NUR_BETREIBER-Angaben je Zaehlermodell.
- Modbus-Float-Wortreihenfolge (high-word-first) gemaess Geraetedaten-
  blatt pruefen; bei Abweichung DECODIERUNG anpassen, NIEMALS raten.
- Sign convention: SML/Modbus negativ = Einspeisung -> surplus_w
  positiv; Bezug liefert KEINEN Ueberschuss (0.0).
- Fail-closed: Jeder Prueffehler ergibt (False, 0.0). UNKNOWN = Stopp.
- RECHNER != VOLLZUG: Dieses Modul liest/parsed nur; Schalten bleibt
  der Kette MESSUNG -> ENTSCHEIDUNG (#663) -> AUTORISIERUNG ->
  VOLLZUG (Allowlist je Aktion) vorbehalten.
"""
from __future__ import annotations

import struct

SML_START = b"\x1b\x1b\x1b\x1b\x01\x01\x01\x01"
SML_END = b"\x1b\x1b\x1b\x1b\x1a"
OBIS_POWER_TOTAL = b"\x07\x01\x00\x10\x07\x00\xff"  # 1-0:16.7.0*255


def _crc16_x25(data: bytes) -> int:
    crc = 0xFFFF
    for byte in data:
        crc ^= byte
        for _ in range(8):
            if crc & 1:
                crc = (crc >> 1) ^ 0x8408
            else:
                crc >>= 1
    return crc ^ 0xFFFF


def parse_sml_verified(raw: bytes) -> tuple[bool, float]:
    """SML: Start/End-Sequenz + CRC16-X25 + OBIS 1-0:16.7.0.

    Rueckgabe: (True, surplus_w) nur bei vollstaendigem, CRC-gueltigem
    Telegramm mit lesbarem Leistungswert; sonst (False, 0.0).
    """
    if not raw:
        return False, 0.0
    start_idx = raw.find(SML_START)
    end_idx = raw.find(SML_END, start_idx + 8) if start_idx != -1 else -1
    # SML-Abgrenzung: End-Sequenz (5 Bytes) + 3 Padding-Bytes, dann CRC16
    # am Telegramm-Ende (CRC an [end_idx+8 : end_idx+10]). Abweichende
    # CRC-Lage im ECHTEN Mitschnitt: NUR_BETREIBER-Validierung, NIEMALS raten.
    if start_idx == -1 or end_idx == -1 or len(raw) < end_idx + 10:
        return False, 0.0
    frame = raw[start_idx : end_idx + 10]
    payload_for_crc = frame[:-2]
    expected_crc = struct.unpack("<H", frame[-2:])[0]
    if _crc16_x25(payload_for_crc) != expected_crc:
        return False, 0.0
    obis_pos = frame.find(OBIS_POWER_TOTAL)
    if obis_pos == -1:
        return False, 0.0
    try:
        window = frame[obis_pos + 7 : obis_pos + 25]
        if b"\x55" in window:
            idx = window.index(b"\x55")
            power_w = struct.unpack(">i", window[idx + 1 : idx + 5])[0]
        elif b"\x59" in window:
            idx = window.index(b"\x59")
            power_w = struct.unpack(">q", window[idx + 1 : idx + 9])[0]
        else:
            return False, 0.0
        surplus_w = float(-power_w) if power_w < 0 else 0.0
        return True, surplus_w
    except Exception:
        return False, 0.0


def _modbus_crc16(data: bytes) -> int:
    crc = 0xFFFF
    for pos in data:
        crc ^= pos
        for _ in range(8):
            if (crc & 1) != 0:
                crc >>= 1
                crc ^= 0xA001
            else:
                crc >>= 1
    return crc


def build_modbus_read_request(slave_id: int, register_addr: int,
                              count: int = 2) -> bytes:
    """Modbus-RTU Read-Input-Register-Request (Function Code 0x04)."""
    req = struct.pack(">BBHH", slave_id, 0x04, register_addr, count)
    crc = _modbus_crc16(req)
    return req + struct.pack("<H", crc)


def parse_modbus_float32_verified(response: bytes,
                                   expected_slave: int) -> tuple[bool, float]:
    """Modbus-Antwort: Slave-ID, Funktion, Laenge, CRC16, Float32.

    Annahme high-word-first IEEE-754 (Big Endian), gemaess Geraete-
    datenblatt zu pruefen. Rueckgabe wie parse_sml_verified.
    """
    if not response or len(response) != 9:
        return False, 0.0
    if response[0] != expected_slave or response[1] != 0x04 or response[2] != 4:
        return False, 0.0
    received_crc = struct.unpack("<H", response[7:9])[0]
    if _modbus_crc16(response[:7]) != received_crc:
        return False, 0.0
    power_w = struct.unpack(">f", response[3:7])[0]
    surplus_w = float(-power_w) if power_w < 0 else 0.0
    return True, surplus_w
