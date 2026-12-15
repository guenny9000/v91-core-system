# V91 - Kopf-Hash-Anker fuer das oeffentliche Register (ohne Schluessel)

Stand: 15.12.2026. Status dieses Dokuments: BESCHREIBUNG DES BESTANDS,
keine Wirkungsbehauptung. DOKUMENTIERT != IMPLEMENTIERT != BETRIEBEN.

## 1. Wozu

Das oeffentliche Vermerk-Register (`controller/oeffentliche_vermerke.py`,
PR #814, Issue #815) liegt auf der bestehenden SHA-256-Hash-Kette
(`controller/ledger.py`). Die Kette ist TAMPER-EVIDENT, aber nicht
tamper-proof: wer Schreibzugriff auf die Datei hat, kann die ganze Kette
neu schreiben. Issue #815 fordert deshalb einen MITWIRK-PUNKT ohne
Schluessel: einen veroeffentlichbaren Kopf-Hash je Register-Version, damit
Dritte die Kette unabhaengig beobachten koennen.

`controller/kopf_hash_anker.py` setzt das um: schluessellos, stdlib-only,
fail-closed, REUSE der bestehenden Kette (kein zweites Ledger, kein
zweites Kettenformat).

## 2. Anker-Schema (v91.kopf_hash_anker.v1)

| Feld | Pflicht | Bedeutung |
|---|---|---|
| schema | ja | konstant `v91.kopf_hash_anker.v1` |
| register_id | ja | Kennung des Registers (A-Z a-z 0-9 . _ -, 3-64 Zeichen) |
| seq | ja | Anzahl der Register-Eintraege zum Anker-Zeitpunkt |
| kopf_hash | ja | SHA-256-Kopf-Hash der Kette (64 Hex Zeichen) |
| anker_datum | ja | ISO-8601, zeitzonenbewusst (naive Zeitstempel verweigert) |
| extern_ref | nein | Angabe, wo der Anker veroeffentlicht wurde (CLAIM, ungeprueft) |

Unbekannte Felder, fehlende Pflichtfelder, falsche Typen und
schluesselartige Werte (REUSE `secret_scan.HIGH_SIGNAL_PATTERNS`) werden
fail-closed verweigert.

## 3. Bedienung

```
python3 controller/kopf_hash_anker.py --self-check
python3 controller/kopf_hash_anker.py anker <register.jsonl> --register-id <id> --datum <ISO-8601-tz> [--extern-ref <wo veroeffentlicht>]
python3 controller/kopf_hash_anker.py pruefen <register.jsonl> --anker-json '<anker-json>'
```

Exit-Codes: 0 = Anker erstellt / Anker BESTAETIGT, 1 = Anker
NICHT_BESTAETIGT, 2 = Fehler (fail-closed). Der Selbsttest arbeitet mit
Fixtures im Tempdir; `reale_messreihe` bleibt NICHT_GEPRUEFT.

## 4. Ehrliche Grenzen

- ANKER != BEWEIS: geprueft wird nur, ob kopf_hash + seq zum Pruefzeitpunkt
  zur gueltigen Kette passen. Autorenschaft und Nichtabstreitbarkeit bleiben
  offen (TAMPER-EVIDENT != AUTHENTISCH).
- ANKER_PRUEFUNG != WIRKUNG: WIRKUNG AUSSEN bleibt UNKNOWN
  (WIRKUNG AUSSEN != REGISTRIEREN INNEN).
- extern_ref ist eine Angabe des Anker-Erstellers; die Verifikation der
  Veroeffentlichung ist Aufgabe Dritter.
- Ein Anker auf einem alten Kopf deckt spaetere Aenderungen NICHT ab
  (KOPF_HASH_ABWEICHEND / SEQ_ABWEICHEND); regelmaessige neue Anker sind
  Betreibersache.
- Kein Daemon, kein Netzwerk, keine Schluessel. SCRIPTED != RUNNING.
