# V91 CI-Fail-Reporter (31.12.2026)

## Problem

Stewards (Agenten-Sessions) haben keinen Zugriff auf CI-Logs: keine
Log-Tools, die Annotations-API ist blockiert. Am 31.12.2026 hat ein
transienter roter Head auf PR #913 rund eine Stunde Diagnose gekostet,
weil nur "rot, 44 Sekunden" sichtbar war, nicht aber welcher Schritt
oder welcher Test fehlschlug.

## Loesung

Neuer Workflow `.github/workflows/ci-fail-report.yml`:

- Trigger: `workflow_run` mit `types: [completed]` fuer alle acht
  bestehenden V91-Workflows.
- Nur bei `conclusion == 'failure'`.
- Aufloesung der PR-Nummer ueber den Head-SHA
  (`commits/{sha}/pulls`). Laeuft der Workflow auf main oder per
  Schedule, gibt es keine PR und es wird kein Kommentar gepostet.
- Kommentar im PR listet ausschliesslich fehlgeschlagene Job-Namen
  mit ihren URLs plus den Run-Link. Keine Log-Inhalte, niemals.
- Idempotent: pro Run-ID hoechstens ein Kommentar (Marker
  `CI-Fail-Report Run-ID <id>` wird vor dem Posten per grep geprueft).

## Sicherheitsregeln

- Nur `gh` CLI in `run:`-Schritten, keine Drittanbieter-Actions
  (keine `uses:`-Zeilen, nichts Ungepinntes).
- Minimale Berechtigungen: `contents: read`, `pull-requests: write`.
- Token ausschliesslich aus `secrets.GITHUB_TOKEN`.
- Kein Log-Download (`/logs`-Endpunkt wird nicht benutzt), damit keine
  Secrets oder Log-Inhalte in PR-Kommentare gelangen koennen.
- ASCII-only, damit Secret- und Fiction-Scan sauber bleiben.

## Grenzen (ehrlich)

- Bei Fork-PRs ist der GITHUB_TOKEN read-only; der Kommentar kann dann
  nicht gepostet werden. Same-Repo-Branches (alle Steward-PRs) sind
  davon nicht betroffen.
- Der Kommentar nennt Jobs, nicht die fehlschlagende Zeile. Die
  Annotations-Ausgabe des Audit-Pipeline (`::error::` auf pytest
  FAILED/ERROR) bleibt die genauere Quelle, sobald Log-Zugriff
  besteht.
- REPORTER != REPARATUR: der Workflow meldet rote Runs frueh, er fixt
  sie nicht selbst.

## Verifikation

- `tests/test_ci_fail_reporter_20261231.py` pinnt: Datei existiert,
  ASCII, Trigger, Failure-Guard, minimale Permissions, keine
  Dritt-Actions, kein Log-Download, Idempotenz-Marker, keine
  Secret-Literale, Doku vorhanden.
- Lokaler Lauf der Testfunktionen vor dem Push: 8/8 gruen.
