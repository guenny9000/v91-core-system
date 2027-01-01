# V91 Peer Liveness Digest (read-only) - 2027-01-01

STATUS: IMPLEMENTIERT (controller/peer_liveness.py) + GETESTET
(tests/test_peer_liveness.py, CI am exakten PR-Head). KEIN Daemon,
KEIN Netzwerk, KEIN Schreibzugriff, KEINE Autorisierung.

## Zweck (Issue #37: resilient synchronization)

Eine fail-closed Antwort auf genau eine Frage: Wie viele Peers hat
DIESER Knoten gegenwaertig FRISCHE VERIFIZIERTE Evidenz (ALIVE_VERIFIED
zum Lesezeitpunkt), und ist ein konfiguriertes Minimum erreicht?

REUSE statt Neubau (NO_DUPLICATE_SYSTEMS): das Digest liest nur den
Export des bestehenden CooperationRegister
(controller/cooperation_register.py, export_report mit
include_event_log=False). Es gibt kein zweites Peer-Register, keine
zweite Health-Berechnung, kein zweites Quorum.

## Vertrag

- Eingabe: LOCAL_REGISTER_EXPORT (schema_version 1) oder direkt ein
  CooperationRegister (digest_register ruft export_report selbst).
- Zustaende: QUORUM_MET nur wenn alive_verified >= min_verified_peers
  UND mindestens ein Peer vorhanden; sonst QUORUM_NOT_MET mit grund.
  UNKNOWN/STALE zaehlen NIEMALS als alive. Leerer Register ->
  QUORUM_NOT_MET (UNKNOWN != PASS).
- Defekte Daten (falscher report_kind, fremde schema_version, unbekannter
  health-Wert, ungueltige open_conflicts) -> verdict NICHT_GEPRUEFT mit
  grund, nie eine geratene Zahl.
- Caller-Fehler (min_verified_peers <= 0 / bool / nicht int, kein
  Register) -> PeerLivenessError (fail-closed, nie NICHT_GEPRUEFT).
- CLI: --self-check (synthetische Daten, reale_peer_daten: NICHT_GEPRUEFT),
  sonst Exit 2.

## Ehrliche Grenzen

- LIVENESS != REMOTE_HEALTH: ALIVE_VERIFIED heisst "frische verifizierte
  Evidenz liegt lokal vor", nicht dass der Peer tatsaechlich gesund ist.
- DIGEST != BROADCAST: ein Digest weiterzugeben ist eine explizite,
  auditierte Caller-Entscheidung und gewaehrt keine Rechte
  (EXPORT != AUTHORIZATION, DETECTION != AUTHORIZATION).
- Open conflicts werden nur gezaehlt, nie auto-aufgeloest
  (ISOLATE_NOT_DESTROY).
- Register ist In-Memory-MVP; DIGEST != PRODUKTIONSBETRIEB.
- WIRKUNG AUSSEN: UNKNOWN (keine realen Peer-Daten in diesem Lauf).
