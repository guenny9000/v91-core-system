# V91 Ressourcen-Limits (Issue #8-Rest: Ressourcen-Limits)

Datum: 2026-12-31 | PR: siehe Archivzeile [VIBE-CLXXXXXXXXXXXXXXXCXVIII] | Block: Morgen-Steward-Lauf 31.12.2026 (voll-autonom, Betreiber-Standing-Freigabe "immer alles erlauben" vom 24.11.2026)

## Ziel

Issue #8 (Local-first resilience core) nennt als offenen Restpunkt
"Ressourcen-Limits" neben Bounded-Retry (implementiert:
controller/bounded_retry.py) und Offline-Netzstresstest (echtes
Netz/hardware, Betreiber). Dieser Block liefert EINE geteilte,
stdlib-only, fail-closed Grenzpolitik fuer Eingabe- und Laufzeit-
begrenzungen neuer Offline-Kernwerkzeuge.

## Bestand (controller/ressourcen_limits.py, Schema v91.ressourcen_limits.v1)

- RessourcenLimits(max_bytes, max_zeilen, max_eintraege, max_laufzeit_s):
  MINDESTENS EINE Grenze Pflicht; nicht-int, bool, NaN, inf, 0 oder
  negativ = UNGUELTIGE_GRENZE (fail-closed, keine still akzeptierte
  Grenze). Uhr injizierbar (kein echtes Schlafen im Test).
- pruefe_bytes/pruefe_zeilen/pruefe_eintraege: einzelne Grenzpruefungen,
  Ueberschreitung = LIMIT_UEBERSCHRITTEN.
- pruefe_laufzeit(): injizierte monotone Uhr, je Iteration aufrufbar,
  KEIN_ENDELOS.
- lies_begrenzt(pfad): sequenzielles Textlesen mit Byte-/Zeilen-/
  Laufzeitgrenze; Ueberschreitung = Fehler, NIEMALS stilles Kuerzen
  (eine still gekuerzte Eingabe waere unbegrenzte Eingabe als Erfolg:
  UNKNOWN != PASS). Messung (bytes, zeilen) in jedem Ergebnis.
  DATEI_NICHT_LESBAR (OSError), DEKODIERFEHLER (Nicht-UTF-8) fail-closed.
- CLI: --self-check (Exit 0/1), --text mit --max-bytes/--max-zeilen
  (Exit 0/1/2). Kein Netz, kein Subprocess, keine Ledger-/Outbox-
  Schreibzugriffe, keine Registrierung von Daemons (CLAIM != EVIDENCE).

## REUSE statt Neubau (NO_DUPLICATE_SYSTEMS)

- bounded_retry.py = geteilte Wiederholungspolitik (unberuehrt).
- resource_admission.py = Host-Kapazitaetsmessung und Zulassung
  (Issue #47 Stage 3, unberuehrt); misst CPU/RAM/Platte und entscheidet
  Zulassung; dieses Modul begrenzt EINGABEN und Schleifenlaeufe eines
  Werkzeugs und misst KEINE Hostressourcen.
- archive_restore_bilanz.py = Domain-Limits beim ZIP-Restore (unberuehrt).
- Bestehende gruene Werkzeuge werden NICHT angefasst (Betreiber-
  Arbeitsregel 15.12.2026); Integration erfolgt je Werkzeug als eigener
  kleiner Block. DOKUMENTIERT != UEBERALL_IMPLEMENTIERT.

## Pruefung / Nachweis

- tests/test_ressourcen_limits.py: 26 Tests, lokal 26/26 GRUEN
  (python3 3.12, unittest), py_compile OK, self-contained (nur
  tempfile/eigene Erzeugnisse, Dauerregel PR #525).
- CI: 6/6 success am exakten PR-Head (siehe Verifikationskommentar im PR;
  Merge nur mit CI 2/2 bzw. 6/6 am exakten Head, expectedHeadSha).
- Header-Policy: V91-SYSTEM-HEADER (AGATHON-SEALED v2.4) mit
  Pflichtzeilen in den ersten 15 Zeilen (test_agathon_header.py).

## Nachweisblock

- Ziel: Begrenzte Eingabe-/Laufzeit Ressourcen fuer Offline-Kernwerkzeuge.
- Messgroesse: bytes_gelesen, zeilen_gelesen, eintraege_gezaehlt je Lauf;
  Grenzverletzungen als Fehlerereignis (Kennzeichen).
- Belegquelle: tests/test_ressourcen_limits.py (26/26), CI am exakten
  Head, dieser Bericht.
- Status: IMPLEMENTIERT_AUF_MAIN (Code+Tests+Doku). Reale Nutzung durch
  produktive Werkzeuge NICHT_GEPRUEFT; Integration in Bestandswerkzeuge
  erfolgt einzeln.
- Wiederherstellungspfad: Modul ist additiv und nur-lesend; Rueckbau =
  Loeschen von controller/ressourcen_limits.py + Tests + Doku in einem
  Revert (keine Daten, keine Migration).

## Grenzen (ehrlich)

- LIMIT != ABSICHERUNG gegen bewusst zu hoch gesetzte Grenzen.
- Textmodus UTF-8; Binaerdateien NICHT_GEPRUEFT (DEKODIERFEHLER).
- GATE/PRUEFGRENZE != ENTSCHEIDUNG != AUTORISIERUNG != DURCHFUEHRUNG;
  reale Eingriffe bleiben allowlist-pflichtig je Aktion.
- WIRKUNG AUSSEN: UNKNOWN (REALRUN_UNKNOWN != REALRUN_PASS); dieser
  Block ist Werkzeugbau, kein belegter ballast_abbau.

## Betreiber-Punkte (unveraendert, NUR Sebastian)

#239 Provider-Rotation, #262 Publikation, #581 Branch-Schutz,
Branch-Cleanup gh CLI, Windows-Lock #23, Messdaten #101/#103,
IEA-Inbetriebnahme, Baselines vor Ort, #858-Entscheidung,
Lernblock-PR #17 Merge.
