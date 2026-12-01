# V91 Bounded-Retry (Issue #8-Rest: Bounded-Retry, Ressourcen-Limits) - 2026-12-01

STATUS: SCRIPTED (CI-geprueft) | SCRIPTED != INSTALLED | CLAIM != EVIDENCE
Zielmodul: controller/bounded_retry.py
Tests: tests/test_bounded_retry.py

## Warum dieser Baustein (Issue #8-Rest)

Issue #8 nennt als offene Facharbeit ausdruecklich Bounded-Retry und
Ressourcen-Limits. Vor diesem PR gab es KEINE geteilte Retry-Politik:
Backoff-Logik existiert vereinzelt (u. a. alarm_outbox.py,
alarm_delivery_adapter.py), neue Adapter (IEA/FAO/WHO/Energy-Charts)
haben keine gemeinsame Grenz-Disziplin. 0 Code-Treffer vor Bau
("bounded retry"-Politik-Modul), Lookup-vor-Bau am main.

## Vertrag (fail-closed)

- KEIN_ENDELOS: versuche ist int >= 1, alles andere ist ein Fehler.
- Deterministischer Backoff OHNE Jitter:
  min(grundverzoegerung_s * 2**(n-1), maximalverzoegerung_s)
  (REPRODUZIERBARKEIT > SCHNELLIGKEIT, Prinzip aus PR #537).
- KEIN_TOTES_WARTEN: hoechstens (versuche - 1) Schlafzyklen.
- Optionales Warte-Budget gesamtverzoegerung_s: eine geplante
  Verzoegerung, die das Budget sprengt, beendet die Wiederholung VOR
  dem naechsten Versuch (BUDGET_ERSCHOEPFT im Verlauf). Das Budget
  begrenzt nur Wartezeit, nicht die Versuche selbst.
- Ergebnis IMMER explizit: ERFOLG (wert) oder AUFGEGEBEN
  (letzter_fehler). AUFGEGEBEN ist keine Erfolgsmeldung und kein
  0-Ersatz (UNKNOWN != PASS, CLAIM != EVIDENCE).
- KeyboardInterrupt wird durchgereicht (kein Abbruch-Schlucken).
- Schlafe-Funktion injizierbar: Tests warten nie wirklich
  (Dauerregel PR #525: Tests nutzen nichts ausserhalb tempfile).

## REUSE / NO_DUPLICATE

- alarm_outbox.py und alarm_delivery_adapter.py behalten ihre
  Domain-Logik UNANGETASTET (never touch a running system). Dieser
  Baustein ist die geteilte Politik fuer NEUE Adapter und den
  #8-Rest; eine spaetere Migration bestehender Module ist ein
  eigener PR je Modul mit eigenen Tests.
- WIRKUNG: keine. Das Modul wiederholt nur, was der Aufrufer
  uebergibt (WERKZEUG != VOLLZUG, REGISTER != WIRKUNG).

## Ehrliche Grenzen

- POLITIK != ERREICHBARKEIT: Der Selbstcheck beweist die Grenzen mit
  Stub, nicht die Verfuegbarkeit irgendeines Dienstes.
- Das Modul oeffnet KEINE Verbindungen, kennt KEIN Netz, keinen
  Subprocess (nur der Test-Selbstcheck startet das Modul selbst).
- Betriebsrezept (NUR_BETREIBER / spaetere Adapter-PRs): Adapter
  uebernehmen die Politik, indem sie begrenzte_wiederholung(fn=...)
  aufrufen und AUFGEGEBEN ehrlich als NICHT_GEPRUEFT-Record
  behandeln (Muster iea_stats_adapter: 3 Fehlabrufe = 3 UNKNOWN).

## Verification

- Lokal vor Push: py_compile OK, N/N Tests gruen (unittest, stdlib).
- CI am exakten PR-Head (3 Workflows) - siehe PR-Beschreibung.
- Post-Merge: Bytetreue und Archiv-Zeile im Nachtrag-PR.
