# V91 Energie-Bedarfsrechnung V1 (ENERGIE_BEDARF_V1)

Status: IMPLEMENTED (Mechanismus) | Messung: NICHT_GEPRUEFT
Ausfuehrbare Form: controller/energie_bedarf.py, Tests: tests/test_energie_bedarf.py
Fachkontext: Garten Edendorf (Issue #779), Vogelsberg-Anwendungsfall (OFFEN).

## Zweck

Aus Betreiber-ANGABEN maschinenpruefbare Planungswerte berechnen:
Energiebedarf, spezifischer Bedarf, gleichzeitige Last (ANSATZ) und
Speicher-Ueberbrueckung. Damit werden Standort- und Bedarfswerte
aus docs/GARTEN_EDENDORF_REGIONAL_RESILIENCE.md rechenbar statt nur
textlich dokumentiert.

## Eingabeschema (v91.energie_bedarf.v1, JSON)

- personen: int > 0 (fail-closed)
- lastkategorien_kwh_person_tag: dict Kategorie -> kWh/(Person*Tag), Zahlen >= 0
  (z. B. warmwasser, kuehlung, kommunikation, licht, medizinisch)
- gemeinsame_lasten_kwh_tag: Zahl >= 0 (gemeinschaftliche/stationaere Lasten)
- gleichzeitigkeit: 0 < G <= 1 (Gleichzeitigkeitsfaktor)
- speicher_kwh_nutzbar: Zahl >= 0 (nutzbarer Speicher; optional)

Je Szenario (Alltag, Notbetrieb, Krise) wird eine EIGENE Eingabemenge
angelegt (SZENARIO != FAKTOR), statt Ergebnisse mit Faktoren zu dehnen.

## Formeln

- bedarf_kwh_tag = sum(kategorien) * personen + gemeinsame_lasten
- spezifisch = sum(kategorien) [kWh/(Person*Tag)]
- gleichzeitige_last_kw = bedarf / 24 h * G (ANSATZ, LASTPROFIL != MITTELWERT)
- speicher_ueberbrueckung_h = speicher_kwh_nutzbar / gleichzeitige_last_kw
  (Nenner 0 oder UNKNOWN: NICHT_GEPRUEFT, niemals 0, niemals inf)

## Ehrlichkeitsregeln (verriegelt durch Tests)

- ANGABE != MESSUNG: der reale Bedarf bleibt NICHT_GEPRUEFT, bis echte
  Zaehler-/Messdaten vorliegen (Messpfad Issue #101).
- UNKNOWN propagiert; niemals 0-Ersatz, niemals geraten.
- Domainverletzungen werfen EnergieBedarfError (fail-closed, KEIN Clampen).
- RECHNEN != ENTSCHEIDEN: dieses Modul schaltet NICHTS ab und greift
  in NICHTS ein; reale Eingriffe bleiben je Aktion freigabepflichtig.

## NO_DUPLICATE / REUSE

Gesamtnutzen, Risiko, Effizienz: controller/max_best_rechner.py
(alleinverbindlich). Material-/Lebenszyklus: controller/material_
circularity.py. Dieses Modul liefert NUR Energiebedarfsmetriken als
Eingaben dafuer und legt keine zweite Status-Taxonomie an.

## CLI

  python controller/energie_bedarf.py --self-check   # Fixture-Pruefung
  python controller/energie_bedarf.py --eingabe datei.json

Exitcodes: 0 = VALID, 1 = Domain-/Eingabefehler, 2 = NICHT_GEPRUEFT.

## Offene Punkte (NICHT_GEPRUEFT)

- Reale Lastprofile und Zaehldaten (Betreiber/Messpfad #101).
- Nutzbarer Speicher, G-Faktor und Kategorien fuer einen konkreten
  Standort (Garten Edendorf: Standort offen, Issue #779).
- Vogelsberg-Energiesystem: nur dokumentierter Anwendungsfall,
  keine Dimensionierung gebaut (SCRIPTED != INSTALLIERT).
