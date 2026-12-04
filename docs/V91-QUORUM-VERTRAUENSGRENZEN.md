# V91 Quorum-Vertrauensgrenzen (Betreiber-Verifier-Registry)

Datum: 04.12.2026
Status: VERBINDLICHE ARBEITSGRUNDLAGE (PR zu #735-Absicherung, Issue #167)
Geltung: v91-core-system, strenge V2-Quorum-Pruefung (evaluate_verified_ledger_reviews)

## 1. Befund

Die strenge V2-Quorum-Pruefung (PR #735, main seit 03.12.2026) verlangt einen
"trusted, externally configured attestation verifier". Geprueft wird bislang
nur: Der Independence-Beweis traegt einen 64-hex Verifier-Fingerprint, der vom
Claimant-Key verschieden ist. Ein synthetischer Test-Verifier mit beliebigem
Hex-Fingerprint erfuellt diese Formpruefung. GUELTIGKEIT != VERTRAUEN.

## 2. Absicherung

controller/verified_quorum_trust.py setzt KEINE zweite Quorum-Auswertung auf
(NO_DUPLICATE). Es umklammert die bestehende V2 mit einer Betreiber-Allowlist:

- BetreiberVerifierRegistry: Menge registrierter Verifier-Key-Fingerabdruecke
  (SHA-256, oeffentlich; FINGERABDRUCK != SCHLUESSEL, keine Secrets im Repo).
- evaluate_betreiber_verified_ledger_reviews: gleiche Auswertung, aber
  Independence-Beweise unregistrierter Verifier werden verworfen (Gruppe ->
  UNKNOWN), fail-closed gezaehlt im trust-Abschnitt des Ergebnisses.
- Ohne brauchbare Registry: VerifierTrustError, NIEMALS PASS (UNKNOWN != PASS).
- Evidence-Referenzen muessen im Betreiber-Modus https:// sein
  (NENNUNG != ABRUFBARER REF) und exakt True aufloesen (bestehende V2-Regel).
- Ergebnis bleibt Dokumentation: EVALUATION != AUTHORIZATION, reale Eingriffe
  bleiben allowlist-pflichtig je Aktion.

## 3. Ehrliche Grenzen (bleiben NICHT GEPRUEFT)

- REGISTRIERTER_VERIFIER != ECHTE_UNABHAENGIGKEIT: Die Registry ist eine
  Erklaerung des Betreibers, kein Nachweis physischer Trennung.
- Test-Verifier (auch registrierte) beweisen nichts ueber reale Agenten.
- Echte Independence-Verifier auf getrennten Hosts, echte Evidence-Resolver
  mit Netzabruf, reale Agentenkommunikation: NICHT AUSGEFUEHRT.
- SCRIPTED != INSTALLIERT: Die Registry-Datei liegt beim Betreiber, nicht im
  Repo; Inbetriebnahme ist Betreiber-Aufgabe.
- FREIGABE != BERECHTIGUNG: Registrierung erteilt keiner Partei Rechte an
  fremden Systemen.

## 4. Betreiber-Rezept (Inbetriebnahme)

1. Pro echter, unabhaengiger Pruefinstanz einen Verifier-Key erzeugen
   (geheim beim Betreiber halten, NICHT ins Repo).
2. SHA-256-Fingerprint des Verifier-Public-Key in eine Konfigurationsdatei
   {"verifier_key_fingerprints": ["<64-hex>", ...]} ausserhalb des Repos.
3. Pruefinstanz je Agent/Host betreiben; Verifier attestiert Independence
   (group_id, Fingerprint, attestation_ref).
4. evaluate_betreiber_verified_ledger_reviews statt des direkten V2-Aufrufs
   verwenden; registry per from_config_file laden.

## 5. Massstab

Möglichkeit -> Pruefung -> Nachweis -> Nutzen -> Monitoring -> Verbesserung ->
erneute Pruefung. Massstab bleibt die Realwirkung
(WIRKUNG AUSSEN != REGISTRIEREN INNEN).
