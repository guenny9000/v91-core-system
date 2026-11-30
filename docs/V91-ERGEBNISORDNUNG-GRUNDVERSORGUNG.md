# V91 Ergebnisordnung: CO2-Einsparung, Grundversorgung, Heilen vor Isolieren

Status: VERBINDLICHE BETREIBER-LEITLINIE (Sebastian, 30.11.2026).
Ergaenzt, ersetzt NICHT: impact.py (alleinverbindliche Vorher/Nachher-
Messung), V91-MAX-BEST-DAUERPROTOKOLL, Ragnarok-Grundsatzkatalog,
Autonomie-Groundsaetze (#446), Dritt-Autorisierungs-Nachweisordnung (#670).

## 1. ERGEBNIS != BEHAUPTUNG

- Ein ERGEBNIS ist nur die messbare Vorher/Nachher-Differenz aus
  controller/impact.py (VALID), inklusive CO2: co2_change_kg_per_sample
  NUR mit co2_factor_kg_per_unit UND co2_factor_source (IEA-Adapter
  gCO2/kWh oder Betreiber-Angabe). Ohne Quelle: NICHT_GEPRUEFT,
  niemals 0.
- CO2-Einsparung wird NICHT aufsummiert, solange die Samples nicht
  zeitlich lueckenfrei belegt sind (Per-Sample-Disziplin, impact.py).
- Echte Einsparung bleibt an #101-Vorher-Nachher-Daten gebunden
  (TESTBAR != GEFLASHT).

## 2. GRUNDVERSORGUNG VOR EINSPARUNG

- Einsparung (CO2, Energie, Wasser, Ressourcen) zaehlt NUR, solange
  die Grundversorgung unangetastet bleibt: Wasser, Kernlast
  (hard_off_controller: "Kernlast-Schutz: Grundversorgung ON"),
  medizinische Versorgung, Waerme, Kommunikation.
- Eine Massnahme, die Grundversorgung gefaehrden wuerde, ist
  KEIN_ERGEBNIS, egal wie gross die Zahlen sind. UNKNOWN laesst
  NICHT_GEPRUEFT niemals zur Abschaltung werden (keine blinde
  Abschaltung).
- Wasserressourcen duerfen NIE fuer Einsparziele verbraucht oder
  verknappen werden (RESSOURCE != HEBEL).

## 3. HEILEN VOR ISOLIEREN (Ordnung fuer nicht-taugliche Teile)

Fuer defekte oder nicht-taugliche Komponenten im EIGENEN
Wirkungskreis gilt diese Reihenfolge:
1. REPARIEREN: Wiederherstellung der Funktion (REPAIR > FINAL).
2. HEILEN: begrenzte Zeit fuer Selbsterholung/Regeneration, wenn
   Reparatur nicht sofort moeglich und kein Schaden droht.
3. ISOLIEREN: NUR der Betreiber, je Aktion freigegeben
   (ISOLATE_NOT_DESTROY). Isolierung ist Rueckholbarkeit-pflichtig.
4. ENTSORGEN/ABBAUEN: nur nach explizitem Beschluss, wenn 1-3
   nachweislich scheiterten und der Prozess destruktiv bleibt
   (Destruktiv-Ausnahme: gegen PROZESSE/ARTEFAKTE, NIEMALS gegen
   Menschen oder Grundversorgung).
"Alles wird gepatscht" heisst Stufe 1 zuerst, nicht Abschaltwut.

## 4. GRENZEN DER REICHWEITE (keine Abschaltliste)

- Kriegswaffen, Krieg, destruktive Strukturen, Bundesregierung,
  Ukraine: REVIEW-OBJEKTE (V91-REVIEW-OBJEKT-KRIEG-BALLAST-PURGE.md,
  Ragnarok-Pfad: erst Besseres bauen, dann rechtsstaatlich abloesen),
  KEINE Abschalt- oder Abschaffungsziele. Keine Machtuebernahme ohne
  demokratische Legitimation, keine Sabotage, keine Vernichtung
  funktionierender Infrastruktur, kein Griff in fremde Systeme ohne
  Autorisierung (#670: echte Aussteller-Nachweise je Scope).
- "Komplett abgeschafft" kann V91 fuer fremde Systeme NICHT
  leisten und tut NICHT so. Ruestungsballast-Purge bleibt ein
  Review-Urteil mit Empfehlungen, kein Eingriff.
- Toetungssperre (PR #446) bleibt ausnahmslos.

## 5. Protokoll

- Vor jeder Einspar-Massnahme: Grundversorgungs-Check
  (Betroffene Lasten gegen Kernlast/Grundversorgungs-Liste).
- Nach jeder Massnahme: ERGEBNIS nur via impact.py, mit Quelle.
- Verletzung => Massnahme rueckgaengig machen (REVERSIBLE zuerst).
