# V91 Safe-Response-Gate (Issue #276, Faehigkeit 6: Safe response) - 2026-12-24

Nur-lesendes Pruef-Gate fuer geplante Reaktionen des Systems auf Ereignisse
(Meldungen, Alarme, Eskalationen, externe Anfragen). Das Gate bewertet nur den
formalen Pruefstand eines Antrags; es fuehrt keine Reaktion aus und greift
nicht in fremde Systeme ein.

## Modul

- `controller/safe_response_gate.py` (Schema `v91.safe_response_gate.v1`),
  CLI `--antraege <json>` / `--self-check`, Exit 0/1/2.
- `tests/test_safe_response_gate.py` (23 Tests, self-contained, stdlib only).

## Pflichtfelder je Antrag

`id`, `ausloeser`, `massnahme`, `ziel_system` (EIGENES/FREMDES),
`menschenleben_betroffen`, `grundversorgung_betroffen`, `reversibel`,
`menschliche_aufsicht`, `evidenz_status` (BELEGT/UNBELEGT/NICHT_GEPRUEFT).
Optionale Felder: `notfall_akute_lebensgefahr`,
`autorisierung_fremdes_system`, `begruendung`, `kontext`.
Unbekannte Felder oder fehlende Pflichtfelder -> fail-closed
(`AntragFehler`, CLI Exit 2).

## Entscheidungen

- `VERWEIGERT`: menschenleben_betroffen=True (dauerhafte Sperre, PR #446)
  oder FREMDES System ohne BELEGTE individuelle Autorisierung
  (FREIGABE != BERECHTIGUNG).
- `WEITERLEITEN_AN_MENSCH`: akute Lebensgefahr (Notfall nur menschliche,
  verhaeltnismaessige, lokale Entscheidung, PR #46/#123),
  Grundversorgung beeintraechtigt, oder nicht reversibel.
- `NICHT_GEPRUEFT`: evidenz_status oder menschliche_aufsicht nicht BELEGT,
  mit benannter `fehlende_nachweise`-Liste (UNKNOWN != PASS, KEIN 0-Ersatz).
- `BESTANDEN_MIT_MENSCHLICHER_AUFSICHT`: alle Nachweise BELEGT, reversibel,
  kein Schutzgut betroffen. Reiner PRUEFSTAND, niemals Ausfuehrungsfreigabe.

## Nachweisblock

- Ziel: pruefbare, fail-closed Sicherheitsbewertung geplanter Reaktionen.
- Messgroesse: Entscheidungsverteilung ueber Antraege; Anteil NICHT_GEPRUEFT
  bei unvollstaendigen Antraegen.
- Belegquelle: dieses Modul plus `tests/test_safe_response_gate.py` (lokal 23/23
  GRUEN, CI siehe PR).
- Status: SCHEMA_DEFINIERT und Mechanismus getestet; reale Antraege
  NICHT_GEPRUEFT (keine realen Ereignisse bewertet).
- Wiederherstellungspfad: PR-Branch revert-/loeschbar; keine persistenten
  Zustaende, keine Seiteneffekte.

## Grenzen (ehrlich)

- GATE != AUTORISIERUNG != DURCHFUEHRUNG: reale Eingriffe bleiben
  allowlist-pflichtig je Aktion; das Gate schaltet nichts.
- ANTRAG != REALE_WIRKUNG: ein BESTANDEN ist kein Erfolgsnachweis.
- UNKNOWN != PASS: NICHT_GEPRUEFT traegt immer eine benannte Liste.
- Keine Netz-, Datei- oder Geraetezugriffe im Modul (nur-lesend auf
  Aufruferangaben).

## REUSE-Abgrenzung (NO_DUPLICATE_SYSTEMS)

`legacy_lifecycle_gate.py`, `kalibrierungs_evidenz_gate.py`,
`einfluss_transparenz_gate.py`, `verschwendung_inventar.py` bleiben
alleinverbindlich fuer ihre jeweiligen Pruefaufgaben; Issue #520
(Alarm-Outbox) bleibt ein eigener Block.

Datum: 2026-12-24. CLAIM != EVIDENCE.
