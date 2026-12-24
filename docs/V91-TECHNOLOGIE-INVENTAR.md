# V91 TECHNOLOGIE-INVENTAR (Issue #873)

Stand: 24.12.2026. Nur-lesendes Register fuer Technologievielfalt,
Standortpassung, Reparierbarkeit und Wissenserhalt. Das Modul misst
nichts, schaltet nichts ab und steuert keine Anlage. Es prueft
Eingaben des Aufrufers und macht Luecken sichtbar.

## 1. Zweck

V91 sucht nicht die eine "beste" Technologie. Es vergleicht
Technologieklassen nur dann, wenn Aufgabe, Metrik, Einheit und
Systemgrenze vergleichbar sind. Mechanische, elektromechanische,
analog-elektronische, digital-elektronische, optisch-photonische,
neuromorphe, biologisch inspirierte und hybride Ansaetze bleiben
parallel pruefbar. Dasselbe gilt fuer Energieerzeugung, Speicherung,
Waerme, Wasser und Wissensdokumentation.

Der Grundsatz lautet: Nicht das Neueste gewinnt, sondern die
nachweislich passende, sichere, ressourcenschonende, reparierbare
und langfristig verstaendliche Loesung am jeweiligen Ort.

## 2. Harte Regeln

- KEINE MONOKULTUR: mehrere Technologieklassen bleiben zulaessig.
- KEINE UNIVERSAL-BESTE: kein eingebauter Sieger, keine Rangliste.
- UNKNOWN != PASS: fehlende Angaben bleiben NICHT_GEPRUEFT.
- LABOR != FELD: Labormessungen sind keine Feldmessungen.
- INVENTAR != EINGRIFF: keine Beschaffung, Abschaltung oder Steuerung.
- MESSUNG != ENTSCHEIDUNG: der Bericht liefert Werte, keine Freigabe.
- WIRKUNG AUSSEN != REGISTRIEREN INNEN: der Bericht belegt nur die
  Eingabe, nicht die reale Wirkung.
- REPARIERBARKEIT und OFFLINE-FAEHIGKEIT sind eigene Pruefpunkte,
  keine Nebenbemerkung.

## 3. Felder je Technologie

Pflichtfelder:

- `id`: eindeutige Kennung, keine doppelte ID im Register.
- `domaene`: RECHNEN_KI, ENERGIEERZEUGUNG, ENERGIESPEICHERUNG,
  WAERME, WASSER, WISSEN_DOKUMENTATION oder HYBRID.
- `technologie_klasse`: z. B. MECHANISCH, DIGITAL_ELEKTRONISCH,
  OPTISCH_PHOTONISCH, BIOLOGISCH_FORSCHUNG, SOLAR, WIND,
  WASSERKRAFT, THERMISCH, ELEKTROCHEMISCH, KERNENERGIE,
  FOSSIL_RESERVE oder MANUELL.
- `aufgabe`: die konkrete Aufgabe, nicht das Produkt.
- `evidenz_status`: BELEGT, UNBELEGT oder NICHT_GEPRUEFT.

Optionale, aber fuer die Bewertung wichtige Felder:

- `reifegrad`: FORSCHUNG, LABORMUSTER, PILOT, SERIE oder
  NICHT_GEPRUEFT. Forschungsdemonstration != serienreifes Produkt.
- `standortbedingungen`: Liste der relevanten Bedingungen.
- `messungen`: Liste aus Metrik, Wert, Einheit, Kontext, Quelle,
  Datum und optionaler Unsicherheit.
- `offline_faehig`: true, false oder null.
- `manueller_notbetrieb`: true, false oder null.
- `reparierbarkeit`: 0 bis 5 oder null. Keine erfundene Punktzahl.
- `erforderliche_qualifikation`: Liste der noetigen Faehigkeiten.
- `ersatzteile`: true, false oder null.
- `offene_standards`: true, false oder null.
- `austauschoptionen`: Liste alternativer Technologien oder Pfade.
- `wissenspaket`: URI, Format, Lizenz und offline_lesbar.
- `quellen`: Liste der Belege.
- `zuletzt_geprueft`: Datum im Format YYYY-MM-DD.
- `bemerkung`: kurze, nicht bewertende Ergaenzung.

Ein fehlendes Feld ist kein negatives Urteil und kein PASS. Es wird
als Luecke ausgewiesen.

## 4. Messungen und Vergleich

Eine Messung ist nur dann ein Messwert, wenn Wert, Einheit, Kontext,
Quelle und Datum vorliegen. `null`, `UNKNOWN` und `NICHT_GEPRUEFT`
bleiben UNKNOWN. Nicht-endliche Zahlen werden fail-closed abgelehnt.

Verglichen werden nur Feld- oder Betriebsmessungen mit:

1. gleicher Aufgabe,
2. gleicher Metrik,
3. gleicher Einheit.

Der Bericht nennt Spanne und Einzelwerte, aber keine Rangliste.
Unterschiedliche Einheiten werden als EINHEITEN_NICHT_KOMPATIBEL
ausgewiesen. Weniger als zwei Feldmessungen gelten als
WENIGER_ALS_ZWEI_FELDMESSUNGEN. Eine Laborzahl ist kein Feldbeleg.

## 5. Wissenserhalt

Jede Technologie soll ein lokal und offline lesbares Wissenspaket
besitzen: Funktionsprinzip, Einsatzgrenzen, Zeichnungen,
Schaltplaene, Stuecklisten, Formeln, offene Schnittstellen,
Bedienung, Wartung, Fehlersuche, sichere Reparatur, Material- und
Ersatzteillisten, Software-/Firmware-Versionen, Build-Anleitung,
Pruefsummen, Lizenz, Messdaten, negative Ergebnisse und
Korrekturen.

Das Wissenspaket bleibt ohne das urspruengliche KI-Modell lesbar.
KI-generierte Anleitungen sind Vorschlaege, bis sie fachlich
geprueft sind. Gefaehrliche Reparaturen bleiben qualifizierten
Personen vorbehalten.

## 6. Bedienung

```bash
python -m controller.technologie_inventar --self-check
python -m controller.technologie_inventar --inventory register.json
```

Exitcodes: 0 = gueltiger Bericht oder Selbstpruefung bestanden,
1 = keine Eingabe, 2 = ungueltige Eingabe. Ein gueltiger Bericht mit
Luecken bleibt Exit 0; die Luecken stehen im Bericht.

## 7. Beispieldatensatz

`examples/technologie_inventar_beispiel.json` enthaelt vier
Technologieklassen fuer zwei Aufgaben. Alle Eintraege stehen auf
NICHT_GEPRUEFT und haben keine Messwerte. Der Datensatz zeigt das
Format, nicht den realen Bestand. Es wurden keine Zahlen erfunden.

## 8. Abgrenzung (NO_DUPLICATE)

- `controller/digitale_hygiene_inventar.py` bewertet Software- und
  Asset-Lebenszyklen.
- `controller/dienst_inventar.py` inventiert Dienste und Bindungen.
- `controller/legacy_inventar.py` inventiert Dateien.
- `controller/extern_scan.py` inventiert Netz-Rufstellen.
- `controller/max_best_rechner.py` bleibt alleinverbindlich fuer
  quantitative MAX-BEST-Formeln.

Dieses Modul ist das Register fuer Technologieklassen und
Aufgabenvergleiche. Es ersetzt keines der genannten Module.

## 9. Grenzen

- Ein gruener Lauf belegt die Schema- und Regelkonformitaet der
  Eingabe, nicht die reale Eignung einer Technologie.
- Der Beispieldatensatz ist kein Bestand und keine Messung.
- Die Vollstaendigkeit des Registers ist NICHT_GEPRUEFT.
- Es gibt keine automatische Beschaffung, keine Netzaktivierung und
  keine produktive Steuerung aus diesem Modul.
- Reale Eingriffe bleiben allowlist-pflichtig je Aktion.

Leitsatz: Altes Wissen bewahren, Neues erforschen, verschiedene
Technologien verbinden und den tatsaechlichen Nutzen messen.
