# V91 Voluntary-Federation-Gate (Issue #276, Faehigkeit 8) - 2026-12-27

Nur-lesendes Pruef-Gate fuer Foederations-Ansprueche zwischen V91-Knoten
(voluntary federation: each node retains local control over resources,
keys, policies, and participation; peer cooperation is opt-in and cannot
silently grant authority over another node). Umgesetzt als
`controller/voluntary_federation_gate.py`
(Schema `v91.voluntary_federation_gate.v1`), nur-lesend, fail-closed,
kein Daemon, keine Netz-Runtime, keine Ausfuehrung.

## Nachweisblock

- Ziel: F8-Invarianten freiwilliger Foederation pruefbar machen
  (Issue #276 F8; acceptance criterion 5: one node cannot alter another
  node's resources or policy without explicit authorization).
- Messgroesse: formale Pruefstaende der Antraege (keine Knoten-Inhalte,
  keine Schluessel, keine fremden Systeme).
- Belegquelle: dieser PR + Tests (lokale Ausfuehrung, 31/31 GRUEN);
  keine externe Messung behauptet.
- Status: IMPLEMENTIERT/TESTED (lokal + CI); SCRIPTED != INSTALLED,
  GATE != ENTSCHEIDUNG != AUTORISIERUNG != DURCHFUEHRUNG.
- Wiederherstellungspfad: PR revert; Modul ist read-only und additiv.

## Regeln (verbindlich im Gate)

- `fremde_autoritaet=True` -> VERWEIGERT (hard constraint; Peer-
  Kooperation kann NIEMALS Autoritaet ueber einen anderen Knoten
  verleihen, auch nicht stillschweigend).
- NICHT_GEPRUEFT bei opt_in_nachweis / autorisierung / evidenz_status
  -> NICHT_GEPRUEFT mit benannter `fehlende_nachweise`-Liste
  (UNKNOWN != PASS, KEIN 0-Ersatz, KEINE_IMPUTATION).
- UNBELEGT bei einem Pflichtnachweis, oder lokale_kontrolle_bleibt /
  participation_freiwillig / reversibel nicht True ->
  WEITERLEITEN_AN_MENSCH (REQUEST != AUTHORIZATION).
- Alle Nachweise BELEGT + lokale Kontrolle bleibt + freiwillig +
  reversibel -> BESTANDEN (reiner PRUEFSTAND; reale Eingriffe bleiben
  allowlist-pflichtig je Aktion, PRUEFBARKEIT != ZUGRIFF).

## Ehrliche Grenzen

- Das Gate prueft formale Evidenzstaende, nicht die inhaltliche
  Richtigkeit eines Foederations-Antrags (STATUSFELD != WAHRHEIT).
- BELEGT heisst vom Antragsteller behauptet UND als belegt markiert;
  das Gate kann die Echtheit nicht gegen externe Systeme nachweisen
  (keine fremden Systeme anfassen).
- Keine Knoten werden geaendert, keine Daten erhoben, keine
  Autorisierung erteilt.
- WIRKUNG AUSSEN bleibt UNKNOWN (REALRUN_UNKNOWN != REALRUN_PASS);
  kein ballast_abbau behauptet.

## REUSE-Abgrenzung (NO_DUPLICATE_SYSTEMS)

menschenrechte_due_process_gate.py (F7), safe_response_gate.py (F6),
verschwendung_inventar.py (F5), einfluss_transparenz_gate.py (F4),
evidenz_integritaet_record.py (F3), legacy_lifecycle_gate.py (F2),
technologie_inventar.py (#873) bleiben alleinverbindlich; dieses Modul
ist ausschliesslich F8.

## CLI

- `--self-check`: interne Sanity-Pruefung, Exit 0.
- `--antraege <datei.json>`: Exit 0 = kein NICHT_GEPRUEFT, 1 = mindestens
  ein NICHT_GEPRUEFT, 2 = ungueltige Eingabe (fail-closed).
