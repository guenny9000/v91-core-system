# V91 Digitale-Hygiene-Inventar (2026-12-20)

Issue #276, Faehigkeit 1 ("Per-node autonomous review"): Inventar von
Software, Firmware, Protokollen, exponierten Diensten, Identitaeten,
Privilegien, Schluesseln, Datenfluessen, Speicher, Abhaengigkeiten,
Energieverbrauch und Wartungslast formal klassifizieren.

## Was das Modul leistet

`controller/digitale_hygiene_inventar.py` bewertet eine Bestandsliste
aus AUFRUFER_ANGABEN (JSON-Liste) und ordnet jedem Eintrag einen
Lebenszyklus-Status zu:

- `SUPPORTED`: vollstaendige, BELEGT-gekennzeichnete Angaben, keine
  EOL-Meldung; oder Notfall-/Barrierefreiheits-/Gesundheitsfunktion
  (geschuetzt, nie RETIRE).
- `REPLACE`: EOL-Meldung MIT verfuegbarem Migrationsplan UND Rollback.
- `RETIRE`: hohe Wartungslast UND keine aktiven Abhaengigkeiten.
- `NICHT_GEPRUEFT`: unvollstaendige Angaben, UNBELEGT/NICHT_GEPRUEFT
  Evidenz, EOL ohne Migrationsplan oder ohne Rollback.

Fail-closed: unbekannte Kategorie, unbekanntes Feld, ungueltige
Evidenz-Kennung, leere oder nicht-Listen-Eingabe fuehren zum
`InventarFehler` (CLI-Exit 2), niemals zu einem stillen Default.

## Ehrliche Grenzen (verbindlich)

- KLASSIFIKATION != EINGRIFF: das Modul schaltet nichts ab, deinstalliert
  nichts, isoliert nichts. Jede Aenderung bleibt Betreiber-autorisiert
  mit Migrationsplan und Rollback (Issue #276-Kernregel).
- Notfall-, Barrierefreiheits- und Gesundheitsfunktionen werden NIE als
  RETIRE klassifiziert (Schutzregel im Code und in Tests verriegelt).
- INVENTAR != GESCANNTE REALITAET: ob die Bestandsliste das echte
  System vollstaendig abbildet, bleibt NICHT_GEPRUEFT. Das Modul scannt
  nicht und hat keine Netz-Runtime.
- AUFRUFER_ANGABEN != EIGENE MESSUNG: Energieverbrauch und Wartungslast
  sind Angaben; echte Messreihen laufen ueber controller/impact.py bzw.
  legacy_radar (REUSE, NO_DUPLICATE).
- ISOLATE bleibt Status fuer manuelle, dokumentierte Folgestufen des
  Betreibers; das Modul vergibt ihn in v1 bewusst NICHT automatisch.

## Betrieb

```
python3 -m controller.digitale_hygiene_inventar --inventory bestand.json
python3 -m controller.digitale_hygiene_inventar --self-check
```

Exit 0 = Bewertung erstellt, 1 = Argumentfehler, 2 = fail-closed.
Tests: `tests/test_digitale_hygiene_inventar.py` (18, self-contained).

## Nachweisblock

- Ziel: digitale Hygiene transparent machen (Legacy-Reduktion #276).
- Messgroesse: Anteil NICHT_GEPRUEFT / klassifizierte Eintraege.
- Belegquelle: AUFRUFER_ANGABEN Bestandsliste (Betreiber, vor Ort).
- Status: MECHANISMUS GETESTET (18/18), REALE BESTANDSLISTE
  NICHT_GEPRUEFT (kein Inventar-Datensatz eines echten Systems vorhanden).
- Wiederherstellungspfad: Modul ist nur-lesend; keine Ruecknahme noetig.

## Teil-D-Einordnung (WIRKUNG VOR AKTIVITAET)

Kein ballast_abbau: das Modul ist ein Bewertungs-Getriebe, kein
Abbau-Nachweis. WIRKUNG AUSSEN bleibt UNKNOWN, bis ein Betreiber eine
echte Bestandsliste anlegt und eine Vorher/Nachher-Messung existiert.
