# Messpunkte (Vorlage, ehrlich)

Diese Liste beschreibt, welche Werte erfasst werden können. Ein Feld gilt nur als gemessen, wenn ein Gerät oder Befehl tatsächlich einen Wert liefert. Sonst steht `NA`. `NA` wird nie als 0 gewertet.

| ID | Was | Einheit | Quelle (Gerät/Befehl) | Verfügbar auf SOLAR-DESKTOP-01? |
|----|-----|---------|-----------------------|-------------------------------|
| VB-ENERGIE-01 | GPU-Leistung | W | `nvidia-smi --query-gpu=power.draw` | prüfen |
| VB-SYS-01 | CPU-Auslastung | % | `Get-CimInstance Win32_Processor` | ja (Windows) |
| VB-SYS-02 | RAM-Nutzung | MB | `Get-CimInstance Win32_OperatingSystem` | ja (Windows) |
| VB-NETZ-01 | Netz-Antwortzeit | ms | Ping auf festes Ziel | prüfen |
| VB-UMWELT-01 | Raumtemperatur | °C | externes Thermometer | nur mit Gerät |
| VB-ENERGIE-02 | Gesamtverbrauch Steckdose | W / kWh | Steckdosenmessgerät | nur mit Gerät |

## Regeln

1. Jede Zeile hat Zeitstempel (UTC), ID, Wert oder `NA`, und die Quelle.
2. `NA` bedeutet: nicht gemessen. Es wird nicht geschätzt.
3. Ein Wert ohne Quelle gilt als NICHT GEPRÜFT.
4. Für die Auswertung gilt die Messung nur über einen festen Zeitraum (z. B. 7 Tage).

## Status

- VB-ENERGIE-01 und VB-SYS-01/02: Skripte liegen in `energie_messung/messe_energie.ps1` vor, Lauf noch nicht geprüft.
- VB-NETZ-01, VB-UMWELT-01, VB-ENERGIE-02: noch nicht eingerichtet.
