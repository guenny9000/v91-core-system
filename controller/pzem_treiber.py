# -*- coding: utf-8 -*-
"""
V91-SYSTEM-HEADER (AGATHON-SEALED v2.4)
---------------------------------------------------------------------
STATUS: ACTIVE | VERIFICATION: REQUIRED (CLAIM != EVIDENCE)
AXIOM: Schöpfung dient dem Erhalt, der Regeneration und der Zukunft.
---------------------------------------------------------------------
PZEM-Zaehler-Leser (NUR LESEND, Modbus RTU, PZEM-004T/016 v3).

Quelle: Fremd-Entwurf-Relay (V167-Bericht vom 10.12.2026 eines Modells
OHNE Connector; hier als NEU-BAU nach der Relay-Spezifikation
aufgenommen). Vorbild im Bestand: controller/esp32_meter_parsers.py
(AGATHON-Header, Transport-Injektion, Scaler als NUR_BETREIBER-Angabe).
KEIN Teil des abgelehnten V167-Master-Daemon-Entwurfs (PR #761);
nur lesender Baustein, REUSE vor Neubau geprueft: kein PZEM-Modul
im controller/-Bestand (Lookup-vor-Bau 10.12.2026).

Fremdbericht-Kern, NACHGEMESSEN (KEIN Blind-Merge, CLAIM != EVIDENCE):
- Modbus-CRC-16 (Polynom 0xA001, Init 0xFFFF, little-endian-Anhang):
  UEBERNOMMEN, geprueft am Referenzvektor b"123456789" -> 0x4B37.
- Werkseinstellungs-Adresse: Fremdbericht nannte 0xF8 als
  Werkseinstellung. NACHMESUNG an Protokolldoku: Werkseinstellung des
  PZEM ist 0x01; 0xF8 ist die Sonderrufadresse, die der GERAETETYP
  bei Adressbefehlen (SET_ADDRESS, Funktion 0x08) als Ziel akzeptiert.
  DEFAULT-ADRESSE hier ist daher 0x01; BROADCAST_ADRESSE 0xF8 wird
  als Konstante gefuehrt, vom Leser aber NICHT angefragt
  (Antworten auf Broadcast sind undefiniert; LESEN != SCHREIBEN).

Wirksamkeitsgrenzen (bindend):
- VORLAGE != ECHTLAUF: Frame-Layout und Scaler folgen der oeffentlichen
  v3-Protokollbeschreibung und MUSS vor Produktivnutzung an einem
  ECHTEN Geraet des Betreibers validiert werden (REAL != SYNTHETIC;
  Fixture-Tests pruefen NUR innere Konsistenz).
- Scaler (0.1 V, 0.001 A, 0.1 W, 1 Wh, 0.1 Hz, 0.01) sind
  NUR_BETREIBER-Angaben je Geraet, hier als Modulkonstanten sichtbar.
- KEIN Netz, KEIN Serial im Modulkern: Transport wird injiziert
  (write_fn/read_fn). pyserial-Anbindung steht nur als REZEPT in
  docs/V91-PZEM-TREIBER.md (SCRIPTED != INSTALLED).
- Fail-closed: JEDER Fehler (CRC, Adresse, Funktion, Laenge,
  Exception-Frame, Zeitueberschreitung, Versuchsaufbrauch) fuehrt zu
  STATUS FEHLER und wert=None. NIE erfundene Nullmesswerte
  (KEINE_FIKTIVEN_NACHWEISE, UNKNOWN != PASS).
- ZAEHLERDIFFERENZ: Ruecksetzer werden erkannt und ehrlich als
  ZAEHLER_RESET gemeldet (Differenz = None), Ueberlauf ohne
  Geraetekenntnis bleibt NICHT_GEPRUEFT; NIE wird eine Differenz
  erfunden.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Callable, Optional

# Protokollkonstanten (PZEM-004T/016 v3, oeffentliche Doku)
FUNKTION_LESEN = 0x04
REGISTER_START = 0x0000
REGISTER_ANZAHL = 0x000A  # 10 Register: U, I(32), P(32), E(32), f, PF, Alarm
FRAME_ANTWORT_LEN = 25    # addr, 0x04, 0x14, 20 Datenbytes, CRC(2)
DEFAULT_ADRESSE = 0x01    # Werkseinstellung (NICHT 0xF8, s.o.)
BROADCAST_ADRESSE = 0xF8  # Sonderrufadresse fuer Adressbefehle; nicht lesbar

# Scaler (NUR_BETREIBER-Angaben je Geraet, vor ECHTLAUF validieren)
SKALA_SPANNUNG_V = 0.1
SKALA_STROM_A = 0.001
SKALA_LEISTUNG_W = 0.1
SKALA_ENERGIE_WH = 1.0
SKALA_FREQUENZ_HZ = 0.1
SKALA_LEISTUNGSFAKTOR = 0.01

# Zustaende (CLAIM != EVIDENCE: nur VALID ist Messung)
STATUS_VALID = "VALID"
STATUS_NICHT_GEPRUEFT = "NICHT_GEPRUEFT"
STATUS_FEHLER = "FEHLER"
STATUS_ZAEHLER_RESET = "ZAEHLER_RESET"


class PzemError(Exception):
    """Ehrlicher Lesefehler (CRC, Adresse, Funktion, Laenge, Exception)."""


def crc16_modbus(daten: bytes) -> int:
    """Modbus-CRC-16 (Polynom 0xA001, Init 0xFFFF, LSB-first).

    Referenzvektor: crc16_modbus(b"123456789") == 0x4B37.
    """
    if not isinstance(daten, (bytes, bytearray)):
        raise PzemError("CRC-Eingabe muss bytes sein")
    crc = 0xFFFF
    for byte in daten:
        crc ^= byte
        for _ in range(8):
            if crc & 0x0001:
                crc = (crc >> 1) ^ 0xA001
            else:
                crc >>= 1
    return crc & 0xFFFF


def baue_leseanfrage(adresse: int = DEFAULT_ADRESSE) -> bytes:
    """Leseanfrage fuer Register 0x0000..0x0009 (10 Register)."""
    if not 0x01 <= adresse <= 0xF7:
        raise PzemError("Adresse ausserhalb 0x01..0xF7 (0xF8 ist Sonderruf)")
    rumpf = bytes([adresse, FUNKTION_LESEN,
                  (REGISTER_START >> 8) & 0xFF, REGISTER_START & 0xFF,
                  (REGISTER_ANZAHL >> 8) & 0xFF, REGISTER_ANZAHL & 0xFF])
    crc = crc16_modbus(rumpf)
    return rumpf + bytes([crc & 0xFF, (crc >> 8) & 0xFF])


def pruefe_antwort(frame: bytes, adresse: int = DEFAULT_ADRESSE) -> bytes:
    """Prueft Rahmen und liefert die 20 Datenbytes (fail-closed).

    Erkennt: falsche Laenge, falsche Adresse, Exception-Antwort
    (Funktion | 0x80), falsche Funktion, CRC-Fehler.
    """
    if not isinstance(frame, (bytes, bytearray)):
        raise PzemError("Antwort muss bytes sein")
    frame = bytes(frame)
    if len(frame) < 5:
        raise PzemError("Antwort zu kurz (%d Bytes)" % len(frame))
    if frame[0] != adresse:
        raise PzemError("Falsche Geraeteadresse 0x%02X (erwartet 0x%02X)"
                        % (frame[0], adresse))
    if frame[1] & 0x80:
        raise PzemError("Modbus-Exception-Code 0x%02X" % frame[2])
    if frame[1] != FUNKTION_LESEN:
        raise PzemError("Falsche Funktion 0x%02X" % frame[1])
    if len(frame) != FRAME_ANTWORT_LEN:
        raise PzemError("Falsche Antwortlaenge %d Bytes (erwartet %d)"
                        % (len(frame), FRAME_ANTWORT_LEN))
    daten = frame[:-2]
    crc = frame[-2] | (frame[-1] << 8)
    if crc != crc16_modbus(daten):
        raise PzemError("CRC-Fehler: erhalten 0x%04X" % crc)
    return frame[3:-2]


@dataclass
class PzemMessung:
    """Eine Messung. wert=None heisst NICHT GEPRUEFT, NIE 0-Ersatz."""
    zeitstempel: Optional[str] = None
    spannung_v: Optional[float] = None
    strom_a: Optional[float] = None
    leistung_w: Optional[float] = None
    energie_wh: Optional[float] = None
    frequenz_hz: Optional[float] = None
    leistungsfaktor: Optional[float] = None
    alarm_aktiv: Optional[bool] = None
    status: str = STATUS_FEHLER
    fehlermeldung: Optional[str] = None


@dataclass
class PzemLeser:
    """Nur lesender PZEM-Leser mit injiziertem Transport und Wiederholungen.

    write_fn(bytes) sendet eine Anfrage; read_fn(int) liest bis zu n Bytes
    Antwort. Beide sind Betreiber-/Adapter-Aufgaben (KEIN Serial im Kern).
    """
    adresse: int = DEFAULT_ADRESSE
    versuche: int = 3
    write_fn: Optional[Callable[[bytes], object]] = None
    read_fn: Optional[Callable[[int], bytes]] = None

    def lese(self, zeitstempel: Optional[str] = None) -> PzemMessung:
        if self.write_fn is None or self.read_fn is None:
            return PzemMessung(zeitstempel=zeitstempel, status=STATUS_FEHLER,
                               fehlermeldung="Transport nicht injiziert")
        anfrage = baue_leseanfrage(self.adresse)
        letzte_fehler = "keine Versuche"
        for _ in range(max(1, self.versuche)):
            try:
                self.write_fn(anfrage)
                roh = self.read_fn(FRAME_ANTWORT_LEN)
                daten = pruefe_antwort(roh, self.adresse)
            except PzemError as fehler:
                letzte_fehler = str(fehler)
                continue
            except Exception as fehler:  # Adapter-Fehler (z.B. Timeout) fail-closed
                letzte_fehler = "Transport: " + str(fehler)
                continue
            return _werte_aus_daten(daten, zeitstempel)
        return PzemMessung(zeitstempel=zeitstempel, status=STATUS_FEHLER,
                           fehlermeldung="Versuchsaufbrauch: " + letzte_fehler)


def _u16(daten: bytes, index: int) -> int:
    return daten[index * 2] | (daten[index * 2 + 1] << 8)


def _u32(daten: bytes, index: int) -> int:
    return _u16(daten, index) | (_u16(daten, index + 1) << 16)


def _werte_aus_daten(daten: bytes, zeitstempel: Optional[str]) -> PzemMessung:
    """Dekodiert 20 Datenbytes (VORLAGE != ECHTLAUF, s. Header)."""
    if len(daten) != 20:
        return PzemMessung(zeitstempel=zeitstempel, status=STATUS_FEHLER,
                           fehlermeldung="Datenblock != 20 Bytes")
    alarm = _u16(daten, 9) != 0
    return PzemMessung(
        zeitstempel=zeitstempel,
        spannung_v=round(_u16(daten, 0) * SKALA_SPANNUNG_V, 2),
        strom_a=round(_u32(daten, 1) * SKALA_STROM_A, 3),
        leistung_w=round(_u32(daten, 3) * SKALA_LEISTUNG_W, 1),
        energie_wh=round(_u32(daten, 5) * SKALA_ENERGIE_WH, 1),
        frequenz_hz=round(_u16(daten, 7) * SKALA_FREQUENZ_HZ, 1),
        leistungsfaktor=round(_u16(daten, 8) * SKALA_LEISTUNGSFAKTOR, 2),
        alarm_aktiv=alarm,
        status=STATUS_VALID,
    )


def zaehler_differenz(alt_wh: Optional[float],
                      neu_wh: Optional[float]) -> tuple:
    """Ehrliche Energie-Differenz. Ruecklauf = Ruecksetzer (kein Wert).

    Rueckgabe (differenz, status):
    - (neu-alt, VALID) wenn beide bekannt und neu >= alt
    - (None, ZAEHLER_RESET) wenn neu < alt (Ruecksetzer/Overflow unbekannt)
    - (None, NICHT_GEPRUEFT) wenn ein Wert fehlt
    NIE wird eine Differenz erfunden oder mit 0 ersetzt.
    """
    if alt_wh is None or neu_wh is None:
        return (None, STATUS_NICHT_GEPRUEFT)
    if neu_wh < alt_wh:
        return (None, STATUS_ZAEHLER_RESET)
    return (round(neu_wh - alt_wh, 1), STATUS_VALID)


def _selbstpruefung() -> int:
    """CI-Selbstpruefung: nur innere Konsistenz, keine Geraetemessung."""
    if crc16_modbus(b"123456789") != 0x4B37:
        print("SELFCHECK FAIL: CRC-Referenzvektor")
        return 1
    anfrage = baue_leseanfrage()
    if len(anfrage) != 8 or anfrage[0] != DEFAULT_ADRESSE:
        print("SELFCHECK FAIL: Anfrage")
        return 1
    try:
        pruefe_antwort(b"\x01\x84\x02" + b"\x00" * 2, DEFAULT_ADRESSE)
        print("SELFCHECK FAIL: Exception nicht erkannt")
        return 1
    except PzemError:
        pass
    les = PzemLeser()  # ohne Transport: fail-closed
    if les.lese().status != STATUS_FEHLER:
        print("SELFCHECK FAIL: Transportpflicht")
        return 1
    print("SELFCHECK PASS {\"geraetemessung\": \"NICHT_GEPRUEFT\"}")
    return 0


if __name__ == "__main__":
    import sys
    sys.exit(_selbstpruefung())