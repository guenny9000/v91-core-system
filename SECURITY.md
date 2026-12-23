# Security Policy (V91)

Status: DOKUMENTIERT, keine Installationsbehauptung. Die Aktivierung des
privaten Vulnerability Reportings in den Repo-Einstellungen ist eine
Betreiber-Aufgabe.

## Keine Zugangsdaten

- Keine Tokens, Keys oder Passwoerter in Code, Issues, PRs, Chats oder
  Commits einchecken.
- Vorhandene Scans: controller secret_scan (Arbeitsbaum), Gitleaks
  (Git-Historie, REPORT_ONLY bis Issue #239) und OSV Dependency-Scan
  (.github/workflows/v91_security_baseline.yml).

## Bei Verdacht auf geleakte Secrets

- Sofort beim jeweiligen Anbieter widerrufen und rotieren, nicht nur im
  aktuellen Commit loeschen.
- Bekannter Fall: Issue #239 (alte Credentials in oeffentlicher
  Historie). Die Rotation bleibt eine Betreiber-Aufgabe.

## Fail-Closed-Regel

- Ungepruefte Eingaben, fehlende Quellen oder fehlgeschlagene CI-Checks
  fuehren niemals zu einem Merge.
- CI muss am exakten Head vollstaendig gruen sein (UNKNOWN != PASS).

## Meldungen

- Sicherheitsluecken vertraulich ueber GitHub private vulnerability
  reporting / Security Advisories melden, sofern in den Repo-Einstellungen
  aktiviert.
- Keine oeffentlichen Issues fuer ungepatchte Sicherheitsluecken.

## Verwandte Dokumente

- docs/V91-GLOBAL-DISARMAMENT-AND-SPACE-SECURITY.md
- .github/workflows/v91_security_baseline.yml
