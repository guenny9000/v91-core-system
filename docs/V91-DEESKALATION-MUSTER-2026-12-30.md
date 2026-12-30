# V91 Deeskalations-Muster-Detektor (2026-12-30)

Status: AUF MAIN, SCRIPTED. CI-gruen am Merge-Head bedeutet NICHT
Produktivbetrieb (CI_PASS != PRODUCTION, GEMERGT != WIRKUNG).

## Zweck

Issue #899 vermerkte als offenen Rest: "echte NLP-Mustererkennung
(Muster sind aktuell AUFRUFER_ANGABEN)". Der Detektor
`controller/deeskalation_muster.py` schliesst den ersten, ehrlich
moeglichen Teil: eine NUR-LESENDE, regelbasierte lexikalische
Erkennung mit Belegstellen. Er ist KEIN NLP im ML-Sinne und behauptet
das nicht (MUSTER != GARANTIE, LEXIKON != NLP != SEMANTIK).

## Mechanismus

- Festes, kurzes, deutschsprachiges Lexikon je Gate-Kategorie
  (BESCHIMPFUNG, ENTMENSCHLICHUNG, DROHUNG, PAUSCHALE_ZUSCHREIBUNG,
  KATASTROPHISIERUNG, VERGELTUNGSAUFRUF, ZUSSPITZUNG); die Kategorien
  sind gegen `controller/deeskalation_kommunikation.py` ESKALATIONSMUSTER
  gepinnt (kein zweites Regel-Set, NO_DUPLICATE).
- Treffer nur mit Wortgrenzen und ohne Gross/Klein-Unterscheidung;
  JEDE Erkennung nennt ihre Belegstelle (CLAIM != EVIDENCE).
- `baue_antrag(...)` liefert EINEN Gate-faehigen Antrag: Detektor
  traegt NUR `eskalationsmuster` + Belege in `begruendung` bei;
  `mehrdeutig`, `akute_gefahr`, `externes_system`,
  `autorisierung_extern`, `aussage_status` und alle anderen
  Bewertungs-Felder bleiben zwingende AUFRUFER-ANGABEN
  (DETEKTION != BEWERTUNG != ENTSCHEIDUNG).
- DROHUNG erkannt -> Hinweis DROHUNG_BETREIBER_PRUEFEN; das Gate
  entscheidet daraufhin WEITERLEITEN_AN_MENSCH, NIEMALS automatische
  Umschreibung (Deeskalation != Wehrlosigkeit, Gefahren werden nicht
  weichgezeichnet).
- Sachliche Kritik, Warnungen und Fakten loesen KEIN Muster aus und
  bleiben unangetastet (KEIN_BEDARF ohne Muster, keine
  Zwangsneutralitaet).

## CLI

- `python controller/deeskalation_muster.py --self-check` (Exit 0)
- `python controller/deeskalation_muster.py --text "<text>"` (Exit 1
  wenn Muster erkannt, 0 wenn keine, 2 bei ungueltiger Eingabe)

## Tests

`tests/test_deeskalation_muster.py`, 34 Tests, self-contained, kein
Netz, kein Mock des Detektors: je Kategorie Positiv-Sonden,
Wortgrenzen-Negativsonden (z.B. "Brache" loest NICHT "Rache" aus),
False-Positive-Schutz fuer sachliche Kritik/Warnung, Fail-closed
(leer/kein String), Gate-Integration (DEESKALATIONS_BEDARF,
WEITERLEITEN_AN_MENSCH, KEIN_BEDARF), Feld-Trennung
(Detektor setzt akute_gefahr NIEMALS selbst), Determinismus,
Original-Unverandertheit, CLI-Exitcodes.

## Ehrliche Grenzen

- Deutsch-only, festes Lexikon; Sarkasmus/Ironie/Kontext: NICHT
  erkannt. False Positives moeglich (Wortliste kurz gehalten),
  False Negatives bewusst in Kauf genommen (ein unentdecktes Muster
  veraendert nichts, NICHT_GEPRUEFT != PASS bleibt sichtbar).
- KEINE Messung realer Friedenswirkung; jede Wirkungszahl bleibt
  NICHT_GEPRUEFT (WIRKUNG AUSSEN != REGISTRIEREN INNEN; Baseline,
  Stichprobe, Zeitraum bleiben Betreiber-Aufgabe, Issue #899).
- Deployment auf Betreiber-Hardware (#23/#101): NICHT_GEPRUEFT.

## Verweise

- Gate (alleinverbindliche Pruef-/Entscheidungsinstanz):
  `controller/deeskalation_kommunikation.py` (PR #900),
  CLI-Integration PR #902, Lernblock
  guenny9000-uni-lern-bloc PR #17.
- Issue #899, PR dieses Blocks siehe Regel-#138-Archivzeile.
