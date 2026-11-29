# V91 ESP32 HARD-OFF-Knoten: Firmware-Vorlage + Lastprofil-Matrix

Status: VORLAGE/TEMPLATE. SCRIPTED != INSTALLED. Vorlage != ECHTLAUF.
Quelle: Betreiber-Uebergabe 30.11.2026 (Fremd-Entwurf eines externen
Modells: ESP32/MicroPython-Knoten, Lastprofil-Matrix, Hardware-Regeln).
Erst nach Pruefung am Bestand aufgenommen; Regellogik-Kern bleibt
controller/hard_off_controller.py (#663) ALLEINVERBINDLICH (NO_DUPLICATE,
Kette MESSUNG -> ENTSCHEIDUNG -> AUTORISIERUNG -> VOLLZUG unveraendert).

## Lastprofil-Matrix (Behandlungsregeln je Last-Typ)

1. KERNLASTEN (Router, Messzaehler, Kuehlung, Sicherheit):
   Daueron (CORE_PROTECTED), niemals abschalten, unabhaengig vom
   Ueberschuss. Kernlast-Schutz liegt VOR dem Zaehler-Gate (#663).
2. TRAEGE/INDUKTIVE LASTEN (Waermepumpe, Kompressor, E-Auto-Lader):
   strenge Hysterese + Sperrzeit (AN ab 500 W, AUS unter 200 W,
   Min-ON 15-30 Min, Min-OFF 30-60 Min) gegen Verschleiss und
   Anlaufstroeme.
3. RECHENKNOTEN/SERVER/PERIPHERIE: HARD_OFF (nahe 0 W) bei Leerlauf
   ohne Ueberschuss; Wecken NUR per RTC-Timer oder Hardware-Impuls
   (Weckpfad-Nachweis-Pflicht, #663-Regel 3).
4. KLEINSTVERBRAUCHER (< 5 W) und DAUER-POLLING: NICHT schalten;
   Polling-Intervalle auf 10-60 s strecken. Begruendung: Schalt- und
   Relais-Energie kann die Ersparnis uebersteigen (NETTO-IMPACT-Regel).

## Hardware-Regeln (echte-0-Watt-Bedingungen)

- BISTABILE Relais (Latching): 50-ms-Impuls zum Umschalten, 0,0 W
  Haltestrom; Standard-Relais (0,5-1,5 W Spulenverbrauch) wuerden die
  Ersparnis auffressen.
- OPTISCHER IR-LESekopf (SML) oder Modbus RTU direkt am Zaehler: KEIN
  Cloud-Gateway. Signalausfall => meter_verified=False => KEINE
  Schaltung (UNKNOWN = Stopp).
- FOEDERATION NUR READ-ONLY: Status-JSON {node, state, surplus_w} an
  Nachbarknoten; KEIN Knoten akzeptiert eingehende SCHALT-Befehle
  (bestehende Status-Kette #111-#117/#261 bleibt alleinverbindlich).

## Firmware-Vorlage (MicroPython, VOR dem Flashen lokal anpassen)

    import time
    import machine

    RELAY_SET_PIN = 12      # Impuls bistabil: EIN
    RELAY_RESET_PIN = 13    # Impuls bistabil: AUS
    METER_UART_ID = 2       # UART zum Zaehler (IR-Lesekopf)
    CORE_LOAD_JUMPER = 14   # Pin auf GND = Kernlast (nie abschalten)

    ON_THRESHOLD_W = 500.0   # wie #663, KEINE zweite Wahrheit
    OFF_THRESHOLD_W = 200.0
    MIN_ON_SEC = 15 * 60
    MIN_OFF_SEC = 30 * 60
    WAKE_COST_WH = 5.0       # PROGNOSE-Parameter (ANNAHME != MESSUNG)
    IDLE_POWER_W = 40.0      # PROGNOSE-Parameter (ANNAHME != MESSUNG)

    relay_set = machine.Pin(RELAY_SET_PIN, machine.Pin.OUT, value=0)
    relay_reset = machine.Pin(RELAY_RESET_PIN, machine.Pin.OUT, value=0)
    core_pin = machine.Pin(CORE_LOAD_JUMPER, machine.Pin.IN, machine.Pin.PULL_UP)
    uart = machine.UART(METER_UART_ID, baudrate=9600, tx=17, rx=16)

    def pulse_bistable_relay(turn_on):
        pin = relay_set if turn_on else relay_reset
        pin.value(1)
        time.sleep_ms(50)
        pin.value(0)

    def read_verified_meter():
        # PLATZHALTER: bis der echte SML-OBIS-1.0:16.7.0- oder Modbus-
        # Parser des BETREIBERS eingebaut ist, liefert diese Funktion
        # FAIL-CLOSED (False, 0.0). Ein festkodierter Messwert wie
        # 550.0 waere FIKTIVE EVIDENZ und ist verboten.
        if not uart.any():
            return False, 0.0
        raw = uart.read()
        del raw  # noch kein Parser: Daten NICHT erdichten
        return False, 0.0

    def enter_hard_off_sleep(seconds):
        pulse_bistable_relay(False)
        machine.deepsleep(seconds * 1000)  # RTC-Weckpfad (Hardware)

    def main_loop():
        state_on = False
        last_switch = time.time() - MIN_OFF_SEC
        while True:
            if core_pin.value() == 0:      # 1. Kernlast-Schutz zuerst
                if not state_on:
                    pulse_bistable_relay(True)
                    state_on = True
                time.sleep(10)
                continue
            verified, surplus_w = read_verified_meter()
            if not verified:               # 2. UNKNOWN = Stopp
                time.sleep(10)
                continue
            now = time.time()
            elapsed = now - last_switch
            if not state_on:
                if surplus_w >= ON_THRESHOLD_W and elapsed >= MIN_OFF_SEC:
                    pulse_bistable_relay(True)
                    state_on = True
                    last_switch = now
            else:
                if surplus_w < OFF_THRESHOLD_W and elapsed >= MIN_ON_SEC:
                    off_h = MIN_OFF_SEC / 3600.0
                    if (IDLE_POWER_W * off_h) > WAKE_COST_WH:  # Netto-Regel
                        state_on = False
                        last_switch = now
                        enter_hard_off_sleep(MIN_OFF_SEC)
                        return
            time.sleep(10)                  # Poll-Disziplin: 10 s

    main_loop()

## Korrekturen gegenueber dem Fremd-Entwurf (dokumentiert)

- Entry-Gate mojibake (name == "mai_n") und ungueltige Anfuehrungs-
  zeichen in Docstrings behoben.
- Festkodierter surplus_w = 550.0 ENTFERNT: waere FIKTIVE EVIDENZ.
  read_verified_meter bleibt fail-closed, bis der echte Parser des
  Betreibers steht (Zaehlertyp ist NUR_BETREIBER-Angabe).
- Schwellen identisch zu #663 uebernommen (KEINE zweite Parameter-
  Wahrheit); Min-ON/Min-OFF wie Kanon.
- Nach enter_hard_off_sleep: return statt weiterem Polling (Deep-Sleep
  ist kein Loop-Durchlauf).

## Grenzen (bindend)

- Vorlage ist NICHT in CI pruefbar (MicroPython/Hardware fehlt im
  Runner); KEIN Test behauptet ECHTLAUF. TESTBAR != GEFLASHT.
- Vor dem realen Vollzug: Zaehlertyp-nennen (Betreiber) -> Parser ->
  lokaler Probelauf -> Allowlist-Erweiterung je Aktion (FREIGABE !=
  BERECHTIGUNG != DURCHFUEHRUNG). Echte Einsparung bleibt NICHT
  GEPRUEFT bis Vorher-Nachher-Zaehldaten im Ledger stehen (#101).
- Dauerbetrieb = OS-/RTC-Timer, kein Daemon im Repo.
