# V91 Menschenrechte-Due-Process-Gate (Issue #276, Faehigkeit 7) - 2026-12-25

Nur-lesendes Pruef-Gate fuer konsequente automatisierte Entscheidungen
(consequential automated decisions) und deren Auswirkungen auf Grundrechte.
Umgesetzt als `controller/menschenrechte_due_process_gate.py`
(Schema `v91.menschenrechte_due_process_gate.v1`), nur-lesend, fail-closed,
kein Daemon, keine Netz-Runtime, keine Ausfuehrung.

## Nachweisblock

- Ziel: menschenrechtliche/due-process-Invarianten konsequentialer
  automatisierter Entscheidungen pruefbar machen (Issue #276 F7:
  lawful speech, political participation, criticism, privacy,
  accessibility, appeal, independent review; meaningful human review
  for consequential automated decisions).
- Messgroesse: formale Pruefstaende der Antraege (keine Personen, keine
  Inhalte).
- Belegquelle: dieser PR + Tests (lokale Ausfuehrung); keine externe
  Messung behauptet.
- Status: IMPLEMENTIERT/TESTED (lokal + CI); SCRIPTED != INSTALLED,
  GATE != ENTSCHEIDUNG != AUTORISIERUNG != DURCHFUEHRUNG.
- Wiederherstellungspfad: PR revert; Modul ist read-only und additiv.

## Regeln (verbindlich im Gate)

- `menschenwuerde_gefaehrdet=True` -> VERWEIGERT (hard constraint;
  HUMAN_DIGNITY and FUNDAMENTAL_RIGHTS).
- NICHT_GEPRUEFT bei irgendeinem erforderlichen Nachweis ->
  NICHT_GEPRUEFT mit benannter `fehlende_nachweise`-Liste
  (UNKNOWN != PASS, KEIN 0-Ersatz, KEINE_IMPUTATION).
- UNBELEGT bei menschlicher Pruefung / unabhaengiger Pruefung /
  Rechtsbehelf (bei konsequential=True) oder DSFA (bei
  personenbezogene_daten=True) oder reversibel=False ->
  WEITERLEITEN_AN_MENSCH.
- Alle Pflichtnachweise BELEGT -> BESTANDEN_MIT_MENSCHLICHER_PRUEFUNG
  (reiner PRUEFSTAND; reale Eingriffe bleiben allowlist-pflichtig je
  Aktion, PRUEFBARKEIT != ZUGRIFF).

## Ehrliche Grenzen

- Das Gate prueft formale Evidenzstaende, nicht die inhaltliche
  Richtigkeit einer Entscheidung (STATUSFELD != WAHRHEIT).
- BELEGT heisst vom Antragsteller behauptet UND als belegt markiert;
  unabhaengige Pruefung muss ein unabhaengiger Pruefer sein (nicht die
  Quelle selbst), wird aber nur auf Status BELEGT geprueft.
- Keine Personen werden bewertet, keine Daten erhoben, keine Inhalte
  zensiert oder geaendert.
- WIRKUNG AUSSEN bleibt UNKNOWN (REALRUN_UNKNOWN != REALRUN_PASS);
  kein ballast_abbau behauptet.

## REUSE-Abgrenzung (NO_DUPLICATE_SYSTEMS)

safe_response_gate.py (F6), einfluss_transparenz_gate.py (F4),
evidenz_integritaet_record.py (F3), legacy_lifecycle_gate.py (F2) bleiben
alleinverbindlich; dieses Modul ist ausschliesslich F7.

## CLI

- `--self-check`: interne Sanity-Pruefung, Exit 0.
- `--antraege <datei.json>`: Exit 0 = kein NICHT_GEPRUEFT, 1 = mindestens
  ein NICHT_GEPRUEFT, 2 = ungueltige Eingabe (fail-closed).
