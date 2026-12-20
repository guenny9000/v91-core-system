# V91 Autarkie-Kennzahlen AUTARKY-KPI V1.0 (20.12.2026)

Betreiber-Definition von Sebastian Guenter, 20.12.2026 ("alles und falls nicht
drin auch Sebastian"). Dieses Modul ist NUR definierend und pruefend: Es
berechnet KEINE Autarkiegrade selbst und nimmt KEINE System-Messwerte an.
Alle 14 Kennzahlen starten mit NULL und UNKNOWN, bis echte Messungen nach dem
Messvertrag vorliegen (UNKNOWN != PASS, KEINE_IMPUTATION).

## Grenzen (immer gueltig)

- SPECIFIED != INSTALLED != RUNNING.
- PLANZIELE sind Planungsziele, KEINE nachgewiesenen Istwerte und keine
  allgemeinverbindlichen gesetzlichen Mindeststandards.
- Ein Autarkiegrad ist eine JAHRHUNDERTMITTEL-Rechnung; er sagt NICHTS darueber,
  ob das System bei einem Ausfall weiterlaeuft (INSELBETRIEB != MITTELWERT).
- BELEGT ist ein Beleg-Nachweis, kein Wahrheitsbeweis.
- WIRKUNG_AUSSEN = UNKNOWN.

## Die 14 Kennzahlen

| Bereich | metric_id | Formel | Einheit | Richtung |
|---|---|---|---|---|
| Strom | elektrischer_autarkiegrad | 1 - Netzbezug / Gesamtstromverbrauch | % | HOEHER_BESSER |
| Strom | eigenverbrauchsquote | Lokal genutzter Solarstrom / lokal erzeugter Solarstrom | % | HOEHER_BESSER |
| Strom | notstromautonomie | Nutzbares gespeicherte Energie / kritischer Leistungsbedarf | h | HOEHER_BESSER |
| Waerme | waermeautarkie | Lokal gedeckter Waermebedarf / gesamter Waermebedarf | % | HOEHER_BESSER |
| Wasser | wasserautarkie | Sicher lokal bereitgestelltes Wasser / Gesamtwasserbedarf | % | HOEHER_BESSER |
| Wasser | trinkwasserreserve | Nutzbares Trinkwasser / taeglicher Mindestbedarf | d | HOEHER_BESSER |
| Nahrung | ernaehrungsautarkie | Lokal gedeckter Nahrungsbedarf / Gesamtbedarf | % | HOEHER_BESSER |
| Nahrung | lebensmittelreserve | Verfuegbare Lebensmittel / taeglicher Mindestbedarf | d | HOEHER_BESSER |
| IT | offlinefaehigkeit | Offline nutzbare kritische Funktionen / alle kritischen Funktionen | % | HOEHER_BESSER |
| IT | wiederherstellungszeit | Zeit bis zur Wiederherstellung kritischer Funktionen | min | NIEDRIGER_BESSER |
| Reparatur | lokale_reparaturfaehigkeit | Lokal reparierbare Defekte / untersuchte Defekte | % | HOEHER_BESSER |
| Ressourcen | materialunabhaengigkeit | Lokal wiederverwendete oder gewonnene Materialien / Materialbedarf | % | HOEHER_BESSER |
| Versorgung | kritische_versorgungssicherheit | Tatsaechlich gedeckte kritische Bedarfsmenge / erforderliche Bedarfsmenge | % | HOEHER_BESSER |
| Kooperation | lieferantenabhaengigkeit | Anteil des groessten externen Lieferanten am Gesamtbezug | % | NIEDRIGER_BESSER |

Wichtig (Betreiber-Regel): Jede Quote braucht eine eindeutige Systemgrenze und
einen gemeinsamen Messzeitraum. Ohne beides ist der Wert NICHT_GEPRUEFT.

## Pilot-Prioritaeten (Planziele, keine Istwerte)

| Prioritaet | metric_id | Planziel |
|---|---|---|
| 1 | kritische_versorgungssicherheit | 100 Prozent |
| 2 | notstromautonomie | mindestens 24 Stunden |
| 3 | trinkwasserreserve | mindestens 3 Tage |
| 4 | offlinefaehigkeit | 100 Prozent der als unverzichtbar definierten Funktionen |
| 5 | elektrischer_autarkiegrad | steigern, OHNE Versorgungssicherheit zu verschlechtern |

## Rechenbeispiel (ANGENOMMEN, kein Messwert)

Angenommen: Gesamtstromverbrauch 1000 kWh, Netzbezug 300 kWh, lokal gedeckt
700 kWh. Dann: Autarkiegrad = (1 - 300/1000) * 100 = 70 Prozent elektrische
Autarkie. Diese Werte sind AUSDRUECKLICH ANGENOMMEN. 70 Prozent Mittel heisst
NICHT, dass das Gebaeude bei einem Stromausfall weiterbetrieben werden kann;
dafuer sind zusaetzlich Inselbetriebsfaehigkeit, Umschaltung, verfuegbare
Leistung und Energiereserven zu pruefen (NUR_BETREIBER vor Ort).

## Messvertrag (10 Pflichtfelder je Messung)

metric_id, unit, system_boundary, period_start, period_end, source_id,
measured_value, measurement_uncertainty, calibration_status, evidence_hash.

Regeln: unit muss der Registry-Einheit entsprechen; Zeitraum ISO-8601 mit
Zeitzone, start <= end, Dauer > 0; messwert endlich und nicht-negativ;
messunsicherheit endlich und nicht-negativ; kalibrierungs_status in
(KALIBRIERT, UNKALIBRIERT, NICHT_GEPRUEFT); evidenz_hash 64 Hex-Zeichen
(SHA-256). Fehlt ein Feld oder ist ein Wert ungueltig: die Messung wird
KOMPLETT verworfen (fail-closed), NICHT teilweise uebernommen.

## VERIFIED-Tore fuer Verbesserungen (6 Tore, alle muessen erfuellt sein)

1. Ausgangs- und Endwerte tatsaechlich gemessen (gemaess Messvertrag).
2. Systemgrenzen identisch, Messzeitraume vergleichbarer Dauer.
3. Kritische Versorgung erhalten geblieben (Attestierung).
4. Verbesserung groesser als die relevante Messunsicherheit.
5. Umweltfolgen und zusaetzliche Ressourcenverbraeuche bedacht (Attestierung).
6. Keine problematische Abhaengigkeit nur verlagert (Attestierung).

Richtung wird je Kennzahl geprueft: HOEHER_BESSER oder NIEDRIGER_BESSER.
Fehlende Daten bleiben UNKNOWN, NIEMALS automatisch null.

## NO_DUPLICATE-Abgrenzung (REUSE vor Neubau)

- controller/autarky_metrics.py (Issue #83): BERECHNET elektrische Autarkie
  aus echten Messreihen. Dieses Modul hier berechnet NICHTS, es definiert
  Kennzahlen und PRUEFT Messvertraege. Keine Ueberlappung der Berechnung.
- controller/digital_autarky_assessment.py: Dry-Runs fuer digitale Autarkie
  (voraussetzungsbasiert), keine physischen 14-Kennzahl-Registry.
- controller/impact_area_registry.py: WIRD WIEDERVERWENDET. Statusmodell
  (BELEGT / NICHT_GEPRUEFT / NICHT_VERFUEGBAR), IndicatorDefinition,
  MeasurementClaim, EvidenceBundle, UnavailableClaim und assess_indicator
  kommen von dort; dieses Modul erweitert sie nur um den Messvertrag.

## Integration und naechster Schritt

Das Modul ist die maschinenlesbare Definition (CLI: --spezifikation liefert
das JSON, alle Werte null, measurement_status UNKNOWN). Betreiber-
Empfehlung: Zuerst Strom, Wasser und Offlinefaehigkeit messen, weil diese
drei Autarkie und tatsaechliche Versorgungssicherheit gemeinsam bewerten.
Echte Messungen vor Ort (Grundlast, Trinkwasser, Restore-Test echte Hardware)
bleiben NUR_BETREIBER (#101/#103, Restore-Test).

Leitsatz des Betreibers: "So autark wie sinnvoll, so vernetzt wie noetig,
so nachhaltig wie moeglich."

Gesamtstatus: 14 Kennzahlen definiert, 5 priorisiert, reale Messwerte UNKNOWN.
Ohne Gewaehr fuer noch nicht gemessene Betriebs- und Versorgungswerte.
