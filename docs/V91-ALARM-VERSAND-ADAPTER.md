# V91 Alarm-Versand-Adapter – Betreiber-Runbook (Issue #520-Rest)

Status dieses Dokuments: [IMPLEMENTIERT] – Code vorhanden, CI am exakten Head
gefordert. Kein echter Versand ist damit behauptet oder gelaufen: Die reale
Auslieferung an ein echtes Ziel ist NICHT_GEPRUEFT (SCRIPTED != INSTALLED,
SYNTHETISCH != MESSUNG).

## Was dieser Adapter ist

`controller/alarm_delivery_adapter.py` schließt die Lücke zwischen
Outbox-Kern (`controller/alarm_outbox.py`: Ereignis, Dedup, Zustände,
Backoff, Dead-Letter) und Delivery-Guard
(`controller/alarm_delivery_guard.py`: Allowlist, HTTPS, SSRF,
Redirect-Ablehnung, Grenzen). Der Adapter ist die AUSFÜHRUNGS-Instanz:

1. Terminal-Prüfung (VERSANDT/CANCELLED/DEAD_LETTER bleiben Terminal).
2. Deadline-Prüfung VOR jedem Transport (verstrichene Frist -> DEAD_LETTER,
   ohne den Transport zu berühren).
3. Ohne injizierten Transport: NICHT_AUSGEFUEHRT, alles bleibt lokal
   (Netzverfuegbarkeit blockiert lokale Pruefungen nie; Issue #520 Nr. 7).
4. Guard-NACHPRÜFUNG vor jedem Versuch (TOCTOU: Allowlist, HTTPS, Grenzen,
   SSRF der aktuellen Aufloesung; REUSE von plan_delivery/bewerte_aufloesung,
   keine zweite Logik).
5. Transport-Aufruf INJIZIERT (send_fn(plan, payload)); Erfolg -> Uebergang
   VERSANDT; Fehlschlag -> retry_count+1 mit Backoff und neuer Frist;
   max_retries -> DEAD_LETTER. NIE endlos.

## Was der Adapter NICHT ist

- Kein Daemon, kein Timer, kein Polling (SCRIPTED != INSTALLED).
- Keine Autorisierung: PLAN != VERSANDT != FREIGABE; REQUEST !=
  AUTHORIZATION; DETECTION != AUTHORIZATION.
- Kein offizieller Warnkanal: MoWaS, Cell Broadcast, Sirene, Rettungsdienst
  oder Drittanbieter bleiben ausgeschlossen ohne Autorisierung der
  zustaendigen Stelle UND einen getrennt geprueften Adapter.
- Keine personenbezogenen oder medizinischen Daten im Payload
  (Datenminimierung, Redaktion durch den Outbox-Kern, begrenzte Retention).

## Betreiber-Schritte (nur Sebastian)

1. Ereignis entsteht lokal im Outbox (create_event, Dedup-geprueft).
2. Versandplanung nur mit EXPLIZITER Ziel-Allowlist (HTTPS; Guard
   prueft Redirect-Ablehnung, Timeout <= 30 s, Payload <= 8192 Bytes).
3. Adapter-Aufruf mit konfiguriertem Transport. Die mitgelieferte
   `http_transport(...)`-Factory (stdlib, HTTPS, keine Redirect-Folge,
   strikter Timeout) wurde NICHT gegen ein echtes Ziel ausgefuehrt:
   Vor dem ersten Echtlauf ist der Transport gegen das FREIGEGEBENE Ziel
   zu pruefen und das Ergebnis im Laufbericht zu belegen
   (REPORTED != INDEPENDENTLY_VERIFIED).
4. Fehlschlaege wiederholen sich begrenzt (Backoff mit Jitter, neue
   Frist); nach max_retries bzw. verstrichener Frist bleibt der Brief
   als DEAD_LETTER auditierbar liegen (ISOLATE_NOT_DESTROY).

## Verifikation

- `python3 controller/alarm_delivery_adapter.py --self-check`
  (synthetisch, SYNTHETISCH != MESSUNG).
- `tests/test_alarm_delivery_adapter.py`: 13 Tests, alle offline mit
  injizierten Mock-Transporten (Erfolg, Idempotenz, lokal-ohne-Netz,
  Retry/Backoff, max_retries->DEAD_LETTER, Deadline ohne Transport-Call,
  Terminal-Verweigerung, Allowlist-Verstoß, SSRF/Rebinding, Redaktion,
  Payload-Limit, unbekanntes Event).
- CI muss am exakten Head 3/3 grün sein, bevor dieser Stand als
  [GETESTET] gilt.

## Zuordnung

- Kern: `controller/alarm_delivery_adapter.py` (neu, stdlib-only).
- Outbox-Erweiterungen (additiv): Uebergang VERSANDT, oeffentliche
  `lade_records`, Deadline-Aggregation in `current_state`.
- Issue #520: Anforderungen 3, 4 (Rest: Adapter-Ausfuehrung), 7 (lokal
  ohne Netz), 9 (Runbook + CI). Anforderungen 1, 2, 5, 6, 8 sind durch
  Outbox-Kern, Guard und Durability-/Restore-Drill-Tests abgedeckt
  (siehe docs/V91-ALARM-OUTBOX-DURABILITY.md).

HEURISTIK != WAHRHEIT; UNKNOWN != PASS; PLAN != VERSANDT; CLAIM != EVIDENCE.
