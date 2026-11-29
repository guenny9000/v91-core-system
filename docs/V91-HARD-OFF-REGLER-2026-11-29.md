# V91 HARD_OFF-Schaltentscheidungskern (29.11.2026)

Status: MECHANISMUS GETESTET. SCRIPTED != INSTALLED. ENTSCHEIDUNG != VOLLZUG.
SIMULATION != ECHTLAUF. Reale Einsparung bleibt NICHT GEPRUEFT bis ein
echter Zaehler vor Ort misst (Issue #101/#100/#103, NUR_BETREIBER).

## Auftrag

Betreiber-Durchlauf 29.11.2026 (Regelkreis HARD_OFF + REAL WORLD CONTROL)
mit den Regeln:

1. Kein Schalten ohne `meter_verified=True` (UNKNOWN = Stopp).
2. Kernlast nie abschalten: Grundversorgung/Schutz bleibt ON, hoechste
   Prioritaet, schlaegt auch das Zaehler-Gate.
3. Kein HARD_OFF ohne nachgewiesenen Hardware-Weckpfad (RTC, Zaehlerimpuls,
   Schaltmodul).
4. Hysterese: AN erst ab 500 W Ueberschuss, AUS erst unter 200 W
   (300 W Totband gegen Wolken-Flattern).
5. Mindestlaufzeiten: mind. 15 Min ON, mind. 30 Min OFF.
6. Netto-Regel des Betreibers: Wenn Aufwecken mehr kostet als die Prognose
   einspart, ist es KEINE Ersparnis. Dann bleibt es ON.

## Baustein

`controller/hard_off_controller.py`: zustandsbasierter Regelkreis
(Regelkreis-Klasse, eine Entscheidung je Aufruf, rein funktional, kein
Netz, kein Datei-I/O, keine Schalthardware im Modul). CLI `--self-check`
laeuft das Referenzszenario (Exit 0/1). `tests/test_hard_off_controller.py`
prueft 29 Szenarien, lokal und in CI (pytest faehrt unittest-Faelle).

## Korrektur Min 60 (Fehler im manuellen Durchlauf)

Der Betreiber-Durchlauf meldete bei Minute 60 (620 W, 40 Min Auszeit)
"Bleibt HARD_OFF, weil Mindest-Auszeit 30 Min noch nicht erreicht war".
Nachmessung gegen die eigenen Regeln: 60 - 20 = 40 Min >= 30 Min und
620 W >= 500 W, also Weckfall ON, kein Block. Der Kern korrigiert genau
diesen Punkt und nagelt ihn in zwei Tests fest
(test_min60_ist_der_weckfall_kein_block, Referenzszenario Punkt 6).
Minute 45 (25 Min Auszeit, 620 W) bleibt dagegen korrekt HARD_OFF.

## Haertung gegenueber dem Betreiber-Entwurf

- UNKNOWN = Stopp: surplus_w muss endlich und numerisch sein
  (None/NaN/inf/String/bool => GESPERRT, kein Zustandswechsel).
- meter_verified/wake_path_verified/is_core_load muessen echte bools sein
  (kein 1/0/"yes"-Gleiten).
- Zeitregression abgewiesen (Minute < letzter Wechsel => GESPERRT, kein
  Stillstandszaehler-Fake).
- Konfiguration fail-closed (HardOffConfigError, KEIN Clampen): Totband
  muss positiv sein, alle Parameter endlich und > 0 wo gefordert.
- Kernlast-Schutz vor dem Zaehler-Gate: Grundversorgung geht ohne
  verifizierten Zaehler wieder an (Menschenleben/Schutz zuerst).
- Ergebnis ist ein reines ENTSCHEIDUNGS-dict mit Grund-Spur
  (minute, zustand, aktion, grund, surplus_w, vergangen_min).

## REUSE-Abgrenzung (NO_DUPLICATE_SYSTEMS)

- `controller/verbund_arbeitszyklus.py` (pruefe_steueraktion) bleibt die
  alleinverbindliche AUTORISIERUNGSSCHICHT fuer Steueraktionen. Dieser Kern
  erzeugt nur die physikalische Entscheidung und prueft KEINE Policy doppelt.
- V91_Agathon `src/v91/control_adapter.py` bleibt die AUSFUEHRUNGSSEITE
  (pause/isolate/restore, nur registrierte Komponenten, fail-closed ohne
  Audit-Journal).
- `controller/energy_charts_adapter.py` bleibt DATENQUELLE (Anbieterwerte).
  Dieser Kern konsumiert Ueberschuss nur als EINGABE.
- Kette: MESSUNG (Zaehler, Betreiber) -> ENTSCHEIDUNG (dieser Kern) ->
  AUTORISIERUNG (verbund_arbeitszyklus + Allowlist je Aktion, Betreiber) ->
  VOLLZUG (lokal vor Ort). Kein Schritt darf uebersprungen werden.

## Grenzen (bindend)

- ANNAHME != MESSUNG: idle_power_w (40 W), wakeup_cost_wh (5 Wh) und
  expected_off_minutes (60) sind PROGNOSE-Parameter. Die Rechnung
  0,960 kWh - 0,010 kWh = 0,950 kWh aus dem Betreiber-Durchlauf bleibt ein
  Rechenbeispiel, KEINE gemessene Einsparung.
- KEINE Hardware-Adapter in diesem Baustein. MQTT/Shelly/Modbus/Home
  Assistant und der Weckpfad (RTC/ESP32/WOL/Smart-Plug) bleiben offene
  Betreiber-Angaben; jeder reale Vollzug braucht die Allowlist-Erweiterung
  je Aktion (FREIGABE != BERECHTIGUNG, DETECTION != AUTHORIZATION).
- Dauerbetrieb ist ein OS-Timer/Task des Betreibers, kein Daemon hier.
- Wirkung aussen bleibt UNKNOWN bis echte Zaehrvorher-nachher-Daten im
  Ledger stehen (WIRKUNG AUSSEN != REGISTRIEREN INNEN).

## Reproduktion

    python -m controller.hard_off_controller --self-check   # Exit 0/1
    python -m pytest tests/test_hard_off_controller.py -q   # 29 Tests

Selbstpruefung druckt das 8-Punkte-Referenzszenario mit Minute, Zustand,
Aktion und Grund und endet mit der Grenz-Erinnerung SIMULATION != ECHTLAUF.
