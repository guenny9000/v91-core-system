"""
Auswertung der Energie-Messung (Ausgabe von messe_energie.ps1).

Nutzung:  python auswerten.py [pfad_zur_csv]

- Zeitabstände werden aus den Zeitstempeln berechnet, nicht als feste
  1 Messung/Minute angenommen (Ruhezustand, Neustarts erzeugen Lücken).
- Zeilen mit NA werden nicht gewertet, aber gezählt.
- Lücken über 5 Minuten werden als Messlücke ausgewiesen.
"""

import csv
import statistics
import sys
from datetime import datetime, timezone

LUECKE_SEKUNDEN = 300


def lesen(pfad):
    zeilen = []
    with open(pfad, "r", encoding="utf-8") as f:
        for z in csv.DictReader(f):
            try:
                t = datetime.strptime(z["zeitstempel_utc"], "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)
            except (KeyError, ValueError):
                continue
            zeilen.append((t, z))
    return zeilen


def auswerten(pfad):
    zeilen = lesen(pfad)
    if not zeilen:
        print("Keine gültigen Zeilen gefunden.")
        return

    gpu = []
    na_gpu = 0
    luecken = []
    for i, (t, z) in enumerate(zeilen):
        if i > 0:
            dt = (t - zeilen[i - 1][0]).total_seconds()
            if dt > LUECKE_SEKUNDEN:
                luecken.append(dt)
        try:
            gpu.append((t, float(z["gpu_watt"])))
        except (ValueError, KeyError):
            na_gpu += 1

    print(f"Zeilen gesamt:      {len(zeilen)}")
    print(f"Ohne GPU-Wert (NA): {na_gpu}")
    print(f"Messlücken > 5 min: {len(luecken)}")
    if not gpu:
        print("Keine GPU-Werte vorhanden.")
        return

    werte = [w for _, w in gpu]
    print(f"GPU Mittelwert:     {statistics.mean(werte):.1f} W")
    print(f"GPU Median:         {statistics.median(werte):.1f} W")
    print(f"GPU Min / Max:      {min(werte):.1f} / {max(werte):.1f} W")

    # Energie: Trapezregel über die echten Zeitabstände (nur Paare ohne Lücke)
    kwh = 0.0
    for (t1, w1), (t2, w2) in zip(gpu, gpu[1:]):
        dt = (t2 - t1).total_seconds()
        if 0 < dt <= LUECKE_SEKUNDEN:
            kwh += (w1 + w2) / 2 * dt / 3600 / 1000
    dauer_h = (zeilen[-1][0] - zeilen[0][0]).total_seconds() / 3600
    print(f"Messzeitraum:       {dauer_h:.1f} h")
    print(f"GPU-Energie:        {kwh:.3f} kWh (nur gemessene Intervalle, nur GPU)")
    print()
    print("Hinweis: Das ist nur die GPU. Gesamtverbrauch braucht ein Steckdosenmessgerät.")
    print("Beleg für das Register: Dateiname der CSV, Messzeitraum und Anzahl gültiger Werte.")


if __name__ == "__main__":
    pfad = sys.argv[1] if len(sys.argv) > 1 else "C:/V91/energie_log.csv"
    auswerten(pfad)
