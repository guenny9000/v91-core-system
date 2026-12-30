# V91 Deeskalations-Pipeline: Deployment-Rezept (nur-lesend, opt-in)

Datum: 2026-12-30
Issue: #899 Rest (Produktivintegration, Rezept-Teil; Teile 1-3 = PR #900/#902/#907/#908/#909)
Schema-Bezug: v91.deeskalation_kommunikation.v1, v91.deeskalation_muster.v1

## Zweck

Dieses Dokument ist ein NUR-LESENDES Rezept, wie der Betreiber die
vorhandenen, bereits getesteten Deeskalations-Module lokal produktiv
einschalten kann. Es aendert keinen Code, aktiviert nichts von selbst
und ist kein Daemon. REZEPT != DEPLOYED; SCRIPTED != INSTALLED.

## Vorhandene Bausteine (REUSE, keine Duplikate)

- `controller/deeskalation_kommunikation.py` (PR #900): alleinverbindliche
  Pruef-/Entscheidungsinstanz (Gate), Schema v91.deeskalation_kommunikation.v1.
- `controller/deeskalation_muster.py` (PR #907): nur-lesender lexikalischer
  Muster-Detektor, liefert eskalationsmuster + Belege als VORSCHLAG.
- `controller/deeskalation_fundstellen.py` (PR #909): exakte Original-Spannen
  (start/end) zu jedem Detektor-Treffer, kanonische Wortgrenzen.
- `controller/v91_cli.py` (PR #902 + #908): optionaler Befehl
  `deeskalation-check --antrag DATEI [--muster-detektor]`.

## Voraussetzungen (Betreiber-seitig)

- Python 3.12 im Repo-Checkout, kein Netzwerk noetig, keine Secrets.
- Schreibzugriff nur auf lokale Ausgabedateien; das Gate schreibt
  weder Ledger noch Outbox.

## Schritte (opt-in, jeder einzeln pruefbar)

1. Selbstpruefung der Module (read-only):
   `python controller/deeskalation_kommunikation.py --self-check`
   `python controller/deeskalation_muster.py --self-check`
   Erwartung: Exit 0. Sonst NICHT weiter, NICHT_GEPRUEFT melden.
2. Lokaler Probelauf ohne Detektor (Default bleibt unveraendert):
   `python controller/v91_cli.py deeskalation-check --antrag antrag.json`
3. Optional mit Muster-Detektor (additiv, Original bleibt unveraendert):
   `python controller/v91_cli.py deeskalation-check --antrag antrag.json --muster-detektor`
4. Ergebnisse auswerten: Exit 0 = geprueft ohne VERWEIGERT/NICHT_GEPRUEFT;
   Exit 1 = mindestens VERWEIGERT oder NICHT_GEPRUEFT (weiterleiten an
   Mensch bzw. Nachweise nachreichen); Exit 2 = Eingabefehler fail-closed.
   WEITERLEITEN_AN_MENSCH und NACHFRAGEN bleiben sichtbare Ergebnisse,
   niemals automatische Umschreibung oder Veroeffentlichung.
5. Wirkungsmessung (Betreiber, Issue #899 Abschnitt Messung): Vorher-Baseline,
   Stichprobe, Zeitraum festlegen; ohne Baseline bleibt WIRKUNG UNKNOWN.

## Rollback / Wiederherstellung

- Kein Systemzustand wird veraendert: Schalter weglassen oder Merge
  reverten. Das Gate, seine Tests und alle Ledger bleiben unberuehrt.

## Ehrliche Grenzen

- Nur lokaler, manueller Aufruf; KEIN Dauerbetrieb/Daemon ohne
  Betreiber-Entscheidung und OS-Timer (separater Punkt, #23/#101).
- LEXIKON != NLP: keine Semantik, kein Sarkasmus, False Positives moeglich.
- KOMMUNIKATIONSQUALITAET != FRIEDENSWIRKUNG: WIRKUNG AUSSEN bleibt
  UNKNOWN ohne Betreiber-Messung (REALRUN_UNKNOWN != REALRUN_PASS).
- DETECTION != AUTHORIZATION != DURCHFUEHRUNG; FREIGABE != BERECHTIGUNG
  Dritter; keine Aktion gegen fremde Systeme.

## Nachweisblock

- Ziel: dokumentiertes, lokal testbares Rezept fuer opt-in Produktivaufruf.
- Messgroesse: Anzahl gepinnter Doku-Regeln und Referenzen (Tests unten).
- Belegquelle: tests/test_deeskalation_deployment_rezept.py (pinnt Doku und
  Existenz der referenzierten Module inkl. AGATHON-Header).
- Status: DOKUMENTIERT. DEPLOYED und reale Wirkung NICHT_GEPRUEFT.
