# V91-PZEM-TREIBER (nur lesend, Modbus RTU)

Status: IMPLEMENTIERT (Modulkern + Tests) - SCRIPTED != INSTALLIERT.
Reale Geraetemessung: NICHT_GEPRUEFT (kein PZEM am Laufzeitpfad angeschlossen;
echter Anschluss bleibt Messpfad-Arbeit, vgl. Issue #101 Alsfeld, #100).

## Quelle und Ehrlichkeit

Fremd-Entwurf-Relay: V167-Bericht vom 10.12.2026 (Modell ohne Connector,
7/7 eigene Tests des Fremd-Entwurfs laut Bericht, hier NICHT uebernommen,
sondern nach Spezifikation NEU gebaut und EIGEN gemessen: 25 Tests lokal).
Der fremde V167-Master-Daemon-Entwurf bleibt ABGELEHNT (PR #761);
dieses Modul ist ein eigenstaendiger, NUR LESENDER Baustein.

## Kern

- Datei: controller/pzem_treiber.py
- Modbus RTU, CRC-16 (Poly 0xA001, Init 0xFFFF), Referenzvektor b"123456789" -> 0x4B37
- Leseanfrage Funktion 0x04, Register 0x0000..0x0009 (10 Register)
- Framelaenge Antwort 25 Bytes; Exception-Frames (Funktion | 0x80) fail-closed
- Kontrollierte Wiederholungen (Default 3 Versuche), danach STATUS FEHLER,
  alle Werte None: NIE erfundene Nullmesswerte (KEINE_FIKTIVEN_NACHWEISE)
- Zaehlerdifferenz zaehler_differenz(alt, neu): Ruecklauf -> ZAEHLER_RESET
  mit Differenz None; fehlende Werte -> NICHT_GEPRUEFT; NIE 0-Ersatz
- Transport injiziert (write_fn/read_fn): KEIN Serial, KEIN Netz im Modulkern
- CLI-Selbstpruefung: python3 controller/pzem_treiber.py -> SELFCHECK PASS,
  Geraetemessung bleibt NICHT_GEPRUEFT

## Nachmessung gegen den Fremd-Bericht (CLAIM != EVIDENCE)

- Fremd-Bericht: "Standardadresse 0xF8 fuer die Werkseinstellung."
  Nachmessung an Protokolldoku: Werkseinstellung ist 0x01; 0xF8 ist die
  Sonderrufadresse fuer Adressbefehle (SET_ADDRESS) und wird vom Leser
  NICHT angefragt. DEFAULT_ADRESSE = 0x01, BROADCAST_ADRESSE = 0xF8 nur
  als dokumentierte Konstante.

## Grenzen (bindend)

- VORLAGE != ECHTLAUF: Frame-Layout und Scaler (0.1 V, 0.001 A, 0.1 W,
  1 Wh, 0.1 Hz, 0.01) sind NUR_BETREIBER-Angaben je Geraet und Muessen
  vor Produktivnutzung am ECHTEN Geraet validiert werden.
- KEIN Schreibzugriff (LESEN != SCHREIBEN, KEINE Adressaenderung, KEIN Reset).
- KEIN Dauerbetrieb im Modul (Dauerbetrieb = OS-Timer).
- Echte Messreihe: NICHT_GEPRUEFT; Integration ins HashChainLedger:
  OFFEN (REUSE controller/measurement_ingest.py erst NACH ECHTLAUF).

## Betreiber-Rezept (nur Rezept, hier nicht ausfuehrbar)

import serial
from controller.pzem_treiber import PzemLeser
ser = serial.Serial("/dev/ttyUSB0", 9600, bytesize=8,
                    parity="N", stopbits=1, timeout=1)
leser = PzemLeser(write_fn=ser.write, read_fn=ser.read)
messung = leser.lese()  # status pruefen, NICHT_GEPRUEFT/FEHLER nie als 0 deuten

## Abgrenzung (NO_DUPLICATE)

- controller/esp32_meter_parsers.py: dekodiert Mitschnitte von Zaehler-
  Protokollen (SML/Modbus-Datenblock) OHNE Transport/Wiederholung;
  pzem_treiber baut Anfragen, prueft Rahmen inkl. CRC und fuehrt
  Wiederholungen aus. Keine zweite Dekodierlogik fuer dieselben
  Register in diesem Modul: PZEM-Werte werden NUR hier dekodiert.