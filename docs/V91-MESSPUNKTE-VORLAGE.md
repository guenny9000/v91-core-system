# V91 Messpunkte-Vorlage (Vertrags-Entwurf, ehrlich)

Status: VORLAGE, keine installierte Messung. SCRIPTED != INSTALLED.
Provenienz: positiver Kernteil aus dem nicht gemergten PR #858
(energie_messung/messpunkte.md), eigenstaendig als 1-Ziel-PR neu eingereicht.
Die PowerShell-Umsetzung aus #858 ist NICHT Teil dieses Dokuments
(Security-Befund #858, nicht uebernommen).

Diese Liste beschreibt, welche Werte erfasst werden koennen. Ein Feld gilt
nur als gemessen, wenn ein Geraet oder Befehl tatsaechlich einen Wert
liefert. Sonst steht NA. NA wird nie als 0 gewertet (UNKNOWN != PASS).

| ID | Was | Einheit | Quelle (Geraet/Befehl) | Verfuegbar auf SOLAR-DESKTOP-01? |
|----|-----|---------|------------------------|----------------------------------|
| VB-ENERGIE-01 | GPU-Leistung | W | nvidia-smi --query-gpu=power.draw | pruefen |
| VB-SYS-01 | CPU-Auslastung | % | Get-CimInstance Win32_Processor | ja (Windows) |
| VB-SYS-02 | RAM-Nutzung | MB | Get-CimInstance Win32_OperatingSystem | ja (Windows) |
| VB-NETZ-01 | Netz-Antwortzeit | ms | Ping auf festes Ziel | pruefen |
| VB-UMWELT-01 | Raumtemperatur | Grad C | externes Thermometer | nur mit Geraet |
| VB-ENERGIE-02 | Gesamtverbrauch Steckdose | W / kWh | Steckdosenmessgeraet | nur mit Geraet |

## Regeln

1. Jede Zeile hat Zeitstempel (UTC), ID, Wert oder NA, und die Quelle.
2. NA bedeutet: nicht gemessen. Es wird nicht geschaetzt und nie als 0
   gewertet.
3. Ein Wert ohne Quelle gilt als NICHT_GEPRUEFT.
4. Fuer die Auswertung gilt die Messung nur ueber einen festen Zeitraum
   (z. B. 7 Tage).

## Status und Grenzen

- Alle Messpunkte: NA (nicht gemessen). Es liegen keine Messwerte vor.
- Keine Skripte sind Teil dieses Dokuments.
- Die Einrichtung auf SOLAR-DESKTOP-01 ist eine Betreiber-Aufgabe
  (Issue #101); diese Vorlage belegt keinen Lauf vor Ort.
- WIRKUNG AUSSEN != REGISTRIEREN INNEN: Diese Vorlage ist ein Vertrag,
  kein Wirkungsnachweis.
