# V91 ESP32 Zaehler-Parser: SML + Modbus RTU (Vorlage)

Status: VORLAGE. controller/esp32_meter_parsers.py ist die HOST-
testbare Form (stdlib-only, CI-geprueft); die Firmware-Integration
auf dem ESP32 bleibt docs/V91-ESP32-HARD-OFF-KNOTEN.md (#671)
vorbehalten und ist NICHT ECHTLAUF.

Quelle: Betreiber-Uebergabe 30.11.2026 (Fremd-Entwurf, SML- und
Modbus-Parser mit CRC-Zwang und Vorzeichenkonvention).

## Bausteine

- parse_sml_verified(raw): IR-Lesekopf 9600 Baud 8N1; prueft Start-
  /End-Sequenz und CRC16-X25; extrahiert OBIS 1-0:16.7.0*255
  (Gesamtwirkleistung). SML: negativ = Einspeisung -> surplus_w
  positiv; Bezug => 0.0. Jeder Fehler => (False, 0.0) = UNKNOWN.
- build_modbus_read_request + parse_modbus_float32_verified:
  RS485 (z.B. SDM630/Carlo Gavazzi), Function Code 0x04, Float32
  Big Endian (high-word-first gemaess Datenblatt pruefen).

## Bindende Grenzen

- REAL != SYNTHETIC: Die Unit-Tests pruefen NUR innere Konsistenz
  (CRC-Algorithmus, Rahmen, Vorzeichen, fail-closed-Pfade) mit
  SYNTHETISCHEN Fixtures. KEIN Test behauptet echte Zaehlerdaten.
- SML-Abgrenzung (CI-Fehlerbehebung, innen konsistent): End-
  Sequenz (5 Bytes) + 3 Padding-Bytes, dann CRC16 am Telegramm-
  Ende (CRC an [end_idx+8 : end_idx+10]). Diese Lage folgt der
  SML-Strukturannahme; VOR jedem echten Schalten: Mitschnitt des
  realen Zaehlers (Betreiber) gegenpruefen; weicht die Struktur ab,
  wird NUR die Abgrenzung korrigiert, nicht erfunden.
- Scaler (0,1 W vs 1 W) und Registeradresse je Modell sind
  NUR_BETREIBER-Angaben (Zaehlertyp nennen).
- Schaltkette unveraendert: MESSUNG (dieser Parser) ->
  ENTSCHEIDUNG (#663) -> AUTORISIERUNG (Allowlist je Aktion) ->
  VOLLZUG (vor Ort). TESTBAR != GEFLASHT. Echte Einsparung
  NICHT_GEPRUEFT bis #101-Vorher-Nachher-Daten im Ledger.

## Reproduktion

    python -m pytest tests/test_esp32_meter_parsers.py -q
