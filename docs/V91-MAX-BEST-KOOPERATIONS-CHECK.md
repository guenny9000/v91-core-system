# V91 Kooperativer MAX-BEST-Check (V91-KOOPERATIONS-CHECK.v1)

Status: READ-ONLY-PRUEFBAUSTEIN (KEIN DAEMON, KEIN BETRIEB, KEIN
DATENFEED). Betreiber-Real-Run-Entwurf vom 15.12.2026 als
FREMD-ENTWURF ehrlich umgebaut: tragfaehige Kerne umgesetzt,
Fiktionen zurueckgewiesen (BEISPIEL != BELEGT).

## 1. Eine nur lesende Prueffunktion

controller/max_best_kooperation.py prueft EINE beschriebene Aktion
gegen die sieben Leitsaetze des kooperativen MAX-BEST-Standards:

1. Eigenstaendigkeit (jeder nutzt eigene Faehigkeiten),
2. Kooperation freiwillig,
3. Nichtverschlechterung (keine Verbesserung auf Kosten anderer),
4. Rueckwaertskompatibilitaet (modular, ruecknehmbar),
5. proaktives Mitdenken,
6. Pruefung (Behauptung, Umsetzung, Wirkung getrennt),
7. Lernen (Fehler korrigieren, Wissen bewahren, weitergeben).

PASS nur mit verified=True (CLAIM != EVIDENCE). Verschlechterung
(impact.degradation=true) oder erzwungene Kooperation
(kooperation_erzwungen=true) = FAIL. Fehlende Angaben =
NICHT_GEPRUEFT, nie geraten und nie still bewertet. WARNungen
werden nie versteckt.

## 2. Ehrlichkeitsregeln

1. Fail-closed: malformed Eingabe = INPUT_ERROR (exit 3);
   FAIL = exit 1; sonst exit 0.
2. PRUEFUNG != EINGRIFF, DETECTION != AUTHORIZATION; reale
   Eingriffe bleiben allowlist-pflichtig je Aktion.
3. SCRIPTED != BETRIEB; keine echte Aktion geprueft
   (NICHT_GEPRUEFT); WIRKUNG AUSSEN != REGISTRIEREN INNEN.

## 3. Abgrenzungen (NO_DUPLICATE_SYSTEMS)

- Der Entwurfs-Import immutable_worm_ledger.ImmutableWORMLedger ist
  ein PHANTOM (existiert im Bestand nicht). Alleinverbindlicher
  Ledger-Kanon bleibt controller/worm_ledger.py (V91WormLedger,
  append-only, SQLite). Dieses Modul erfindet KEINE zweite
  Ledger-Struktur und protokolliert nichts (PRUEFEN !=
  PROTOKOLLIEREN); der Beispiel-WORM-Eintrag des Entwurfs (frei
  erfundener Hash, vordatiertes Datum) war BEISPIEL != BELEGT und
  wurde als Nachweis zurueckgewiesen.
- docs/V91-MAX-BEST-ZUSAMMENARBEIT.md bleibt alleinverbindliche
  Richtlinie (sechs Grundsaeze, Wortlaut 20.11.2026);
  docs/MAX_BEST_AGENT_COOPERATION_LEARNING_BLOCK_2_0.md und
  docs/MAX_BEST_COOPERATIVE_EVOLUTION_PROTOCOL.md bleiben der
  Lern-/Protokollrahmen. Dieses Modul ist die read-only
  AKTIONS-PRUEFFUNKTION dazu, keine neue Richtlinie.
- controller/gemeinwohl_check.py prueft Gemeinwohl-INITIATIVEN gegen
  die acht Schutzregeln (hier: AKTIONEN gegen die sieben Leitsaetze).
- ZIVILISATIONSZYKLUS: Der Fruehwarn- und Praeventionsrahmen aus PR
  #826 (docs/MAX_BEST_ZIVILISATIONSZYKLUS_FRUEHWARNUNG.md, sechs
  Signalbereiche, KEINE erfundenen Schwellen, KEINE automatische
  Klassifikation) ist alleinverbindlich. Der Zyklus-Entwurfsteil des
  Betreiber-Entwurfs (fixe Schwellen 0.8/0.7/0.6/0.5/0.4,
  Phasen-Automatik) wurde deshalb BEWUSST NICHT umgesetzt und mit
  dem offenen Steward-PR #826 abgestimmt (KEIN Zweitmonitor,
  KEIN_ZWEITKANON).

## 4. Grenzen

Betrieb nur per Aufruf (--json/--self-check). Die Prueffunktion
bewertet BESCHRIEBENE Aktionen; ob eine reale Aktion den Leitsaetzen
folgt, bleibt allein am Nachweis messbar (BEHAUPTUNG != UMSETZUNG !=
WIRKUNG).
