# V91 Energy-Charts-Ledger-Export (durchgaengige Kette auf ECHTEN Daten)

STATUS: DOKUMENTIERT - SCRIPTED != INSTALLED. Dieses Modul ist reiner
Determinismus ohne Installation; ein taeglicher Lauf ist
Betreiber-Inbetriebnahme. CLAIM != EVIDENCE gilt fuer jede Zeile hier.

## Zweck

Der Betreiber-Auftrag RESOURCE_DAILY (29.11.2026) hat ein ECHTES
HashChainLedger aufgebaut (docs/ledgers/energy-charts-pilot-*.jsonl,
echte Abrufe bei Fraunhofer ISE / energy-charts, Datenbasis ENTSO-E
Transparency, Lizenz CC BY 4.0). Bisher endete diese echte Datenquelle
im Ledger: Der Impact-Kern (controller/impact.py, CLI
`v91_cli.py impact`) verlangt Baseline-/After-CSVs, und es gab KEINE
deterministische Bruecke vom Ledger in dieses Format.

controller/energy_ledger_export.py schliesst genau diese Luecke:

    echter Abruf (energy_charts_adapter.poll_once)
      -> HashChainLedger-JSONL (ledger.py, verify_chain)
      -> energy_ledger_export (diese Bruecke, nur lesend)
      -> CSV timestamp,value,source_type
      -> v91_cli.py impact (compute_impact, VALID/NOT_SIGNIFICANT)

Damit laeuft die Kette vom echten oeffentlichen Angebot bis zur
Wirkungs-Rechnung durchgaengig, deterministisch und ohne jede
Werte-Erfindung.

## Betrieb (Skript-Modus, kein Daemon)

Selbstpruefung ohne Netz und ohne Ledger:

    python3 controller/energy_ledger_export.py --self-check

Export einer Metrik aus einem echten Ledger:

    python3 controller/energy_ledger_export.py \
        --export netzlast_mw \
        --ledger docs/ledgers/energy-charts-pilot-2026-11-29.jsonl \
        --out baseline.csv

Danach wie bisher:

    python3 controller/v91_cli.py impact netzlast_mw \
        --baseline baseline.csv --after after.csv --unit MW [...]

Exit-Codes: 0 ok, 1 Eingabe-/Integritaetsfehler (fail-closed),
3 Betriebsfehler.

## Ehrlichkeit (verriegelt per Tests)

- REUSE, keine zweiten Systeme: Ketten-Verifikation bleibt bei
  ledger.verify_chain; Schreiben bleibt beim Adapter; VALIDITAET bleibt
  bei impact.py. Der Export bewertet nichts und erfindet nichts.
- KEINE_IMPUTATION: Records mit status != VALID werden gezaehlt und im
  Report ausgewiesen (ausschluss_nach_status), nie still ersetzt.
- UNKNOWN != PASS: Unbekannte Metrik oder 0 nutzbare Records ergeben
  status NICHT_GEPRUEFT, keinen Fehler und keine Erfindung.
- ANBIETERWERT != EIGENE MESSUNG: source_type ist Parameter, Default
  "calculated" (Vertrauensstufe 0.90 in impact.SOURCE_CONFIDENCE);
  die/provider-Herkunft bleibt im Report ausgewiesen.
- Naive Zeitstempel, fehlende Schluessel, nicht-endliche Werte und
  Werte ausserhalb der eigenen validierungs_grenzen: fail-closed
  (ValueError), nie Rueckschluss oder Reparatur.
- Wenige Records sind ECHT: compute_impact braucht Baseline- UND
  After-Fenster je min_samples. Mit wenigen Tages-Records ist das
  ehrliche Ergebnis UNZUREICHEND/NOT_SIGNIFICANT - das ist der
  korrekte Zustand, kein Defekt. Mit jedem taeglichen RESOURCE_DAILY-
  Lauf waechst die Reihe; VALID-Wirkung entsteht dann aus Messung,
  nicht aus Behauptung.

## NUR_BETREIBER (bleibt Betreiber-Arbeit)

- Taeglicher Abruf- und Export-Lauf auf einem echten Host
  (Inbetriebnahme, SCRIPTED != INSTALLED).
- Baseline-/After-Fenster-Definition fuer den konkreten Use-Case.
- Lokale Messpfade #101/#103 bleiben der staerkste Hebel: EIGENE
  Messungen (direct_sensor, Vertrauen 1.00) schlagen jeden
  Anbieterwert.

Stand: tests/test_energy_ledger_export.py pinnen 19 Verhalten inkl.
fail-closed-Kette, Imputationsschutz und impact-Kompatibilitaet.