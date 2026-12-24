# V91 Verschwendungs-Inventar (Issue #276, Faehigkeit 5: Waste reduction)

Status: IMPLEMENTIERT + GETESTET (20/20 lokal, CI am PR-Head).
NICHT DEPLOYED, NICHT INSTALLIERT, KEINE reale Bestandsliste erhoben,
KEINE Ressource entfernt, KEINE Einsparung beansprucht
(WIRKUNG AUSSEN UNKNOWN).

## Zweck

Nur-lesende Kandidaten-Erkennung fuer Verschwendung in digitalen
Umgebungen gemaess Issue #276 Faehigkeit 5:

1. DUPLIKAT_SYSTEM - doppelte/parallele Systeme
2. UNGENUTZTER_DIENST - ungenutzte Dienste
3. DATENRUECKHALT - unnoetige Datenrueckhaltung
4. ABO - vermeidbare Abonnements
5. INEFFIZIENTE_RESSOURCEN - ineffiziente Compute/Storage/Network
6. VERALTETE_SCHNITTSTELLE - obsolete Schnittstellen

Modul: controller/verschwendung_inventar.py
Schema: v91.verschwendung_inventar.v1

## Verbindliche Regeln (in Tests verriegelt)

- KANDIDAT != ENTFERNUNG: Ausgabe ist eine Kandidatenliste; jede
  Entfernung bleibt Betreiber-autorisiert NACH
  controller/legacy_lifecycle_gate.py (Faehigkeit 2).
- MESSUNG_VOR_ENTFERNUNG: VOLLSTAENDIG nur bei belegter
  Nutzungsmessung (letzte 90 Tage, Wert 0), belegter
  Lebenszyklus-Kostenmessung UND belegter Dienstauswirkungsmessung.
- UNKNOWN != PASS: fehlende/unbelegte Felder bleiben NICHT_GEPRUEFT,
  niemals 0-Ersatz (KEINE_IMPUTATION).
- Notfall-/Barrierefreiheits-/Gesundheitsfunktionen sind NIE
  Kandidaten (Schutzregel Issue #276).
- Nutzung groesser 0 ist KEIN Kandidat (NUTZUNG_VORHANDEN).
- Ungueltige Nutzungsmessung (bool, negativ) fail-closed.

## REUSE-Abgrenzung (NO_DUPLICATE_SYSTEMS)

- digitale_hygiene_inventar.py: Lebenszyklus-Klassifikation (F1).
- legacy_lifecycle_gate.py: Gate fuer JEDE Aenderung (F2).
- evidenz_integritaet_record.py: 5-Stufen-Evidenz-Klassifikation (F3).
- einfluss_transparenz_gate.py: F4-Invarianten.
- file_count_guard.py: Repository-Struktur-Frueherkennung.
- legacy_radar.py / impact.py / observer.py: echte Messreihen.

## Nachweisblock

- Ziel: Verschwendung identifizieren, bevor Kosten/Aufwand entstehen.
- Messgroesse: Verschwendungs-Kandidaten (VOLLSTAENDIG) je
  Bestandsliste; nur mit belegten Messungen zaehlbar.
- Belegquelle: dieses Modul + Tests am PR-Head; KEINE reale
  Bestandsliste vorhanden.
- Status: NICHT_GEPRUEFT (reale Bestandsliste fehlt).
- Wiederherstellungspfad: entfaellt (nur-lesend, keine Aenderung).

## Grenzen

- INVENTAR != GESCANNTE REALITAET: Vollstaendigkeit der
  Bestandsliste ist NICHT_GEPRUEFT.
- AUFRUFER_ANGABEN != EIGENE MESSUNG: alle Feldwerte stammen vom
  Aufrufer, das Modul misst nichts selbst.
- GEMERGT != WIRKUNG: keine Einsparung, kein Ballast-Abbau belegt.
