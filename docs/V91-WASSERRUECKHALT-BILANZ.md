# V91 Wasserrueckhalt-Bilanz (Issue #779, Baustein Wasser)

Status: IMPLEMENTIERT ALS WERKZEUG (SCRIPTED != INSTALLIERT). Dieses
Modul verbindet keinen Sensor, misst keinen Niederschlag und beweist
keine reale Wirkung (WIRKUNG AUSSEN UNKNOWN, GEMERGT != WIRKUNG).

## Zweck

Der fehlende Struktur-/Ableitungsschritt zwischen dem fachlichen
Rahmen (docs/GARTEN_EDENDORF_REGIONAL_RESILIENCE.md Abschnitt 4) und
dem Zaehler-Messpfad (controller/wasser_totalizer.py):

1. Speichernutzung: Fuellstand / Nennvolumen einer Zisterne als
   Zustandsanteil.
2. Regen-Ertrag: Niederschlags-ANGABE x Flaeche in Litern
   (1 mm auf 1 m2 = exakt 1 L, Definition, keine Schaetzung).

## REUSE statt Neubau (NO_DUPLICATE_SYSTEMS)

- Zaehlerstaende/Verbrauch: `controller/wasser_totalizer.py`
  (Zustand vs. Verbrauch bleibt dort geregelt).
- Mess-Validierung/Ledger: `controller/measurement_ingest.py`,
  `controller/measurement_pipeline.py` (eine Rohablesung -> GENAU EIN
  Ledger-Record).
- Fachlicher Rahmen Wasser: GARTEN_EDENDORF Abschnitt 4 (fuenf
  Qualitaets-/Nutzungsstufen, Einzugsgebiet-Regel).
- KPI-Kontext: docs/V91-REGIONAL-RESILIENCE-MONITOR.md (KPI-Katalog).
- KEINE zweite Pipeline, KEIN zweites Ledger, KEINE
  Hochwasser-Ableitungsbilanz hier.

## Vertrag (fail-closed)

1. Alle Strukturdaten (Nennvolumen, Flaeche, Art) sind
   BETREIBER_ANGABEN mit Pflichtfeld `quelle`.
2. Fehlende Messwerte -> `NICHT_GEPRUEFT`, NIEMALS 0-Ersatz
   (REALRUN_UNKNOWN != REALRUN_PASS).
3. Ungueltige Angaben (negativ, 0, unendlich, unbekannte Art, leere
   Quelle, fehlender Zeitstempel) -> `WasserrueckhaltInputError`,
   kein Clampen, keine stille Korrektur.
4. Fuellstand > Nennvolumen ist ein WIDERSPRUCH -> Fehler; der
   Betreiber klaert, ob Nennvolumen oder Messung unzutreffend ist.
5. Jede Niederschlags-ANGABe braucht `quelle` UND `quelle_ts`
   (ANBIETERWERT != EIGENE MESSUNG; LAGEMELDUNG != MESSUNG).
6. `ABGELEITET != GEMESSEN`: Benetzungs-, Verdunstungs-, Ueberlauf-
   und Ableitungsverluste sind NICHT enthalten und werden NICHT
   geschaetzt. Der Ertrag ist eine obere Denkgrenze, keine Bilanz.
7. Keine Einsparungs-Behauptung: ein Regenertrag ist kein
   eingespartes Volumen, solange kein Zaehler- oder
   Bezugswert-Differenznachweis existiert (Ballast-Abbau bleibt
   separat zu belegen, WIRKUNG VOR AKTIVITAET).

## Messplan (Operator, vor Ort)

| Messpunkt | Geraet/Weg | Groesse | Wiederholung |
|---|---|---|---|
| Zisternen-Fuellstand | Totalizer #714 / Pegel | Liter | Basisablesung, dann je Lauf |
| Niederschlag vor Ort | Regenmesser (eigene Messung) | mm je Ereignis | je Ereignis |
| Niederschlag Referenz | DWD-Station (Angabe, mit Quelle+Datum) | mm | je Ereignis |
| Dach-/Sammelflaechen | Massband/Vermessung | m2 | einmalig |
| Nennvolumen Speicher | Datenblatt/Eichschein | L | einmalig |
| Versickerungsmulden | Einfuellversuch (Liter bis Staustand) | L | einmalig, je Mulde |

Mindest-Operator-Schritt fuer den ersten Wirkungseintrag (Teil D):
Nennvolumen + EINE Fuellstand-Basisablesung der Zisterne Alsfeld
(Liter + Datum, Issue #101). Erst DANN wird
`speichernutzung` von NICHT_GEPRUEFT zu ABGELEITET.

## CLI

`python3 controller/wasserrueckhalt_bilanz.py --self-check`
(Werkzeugpruefung mit Fixture; `reale_messreihe` bleibt
NICHT_GEPRUEFT). Exit 0 bei Mechanismus-OK, 2 bei Fehlbedienung.

## Grenzen (ehrlich)

- Einzugsgebiets-Betrachtung (Hochwasser, Unterlieger) bleibt im
  fachlichen Rahmen, NICHT in diesem Rechner.
- Grundwasser, Trinkwasserqualitaet, Aufbereitung: nicht Teil dieses
  Moduls (GARTEN_EDENDORF Abschnitt 4 Stufen 1-2).
- SCRIPTED != RUNNING: kein Daemon, kein Timer (Dauerbetrieb =
  OS-Timer des Betreibers).
