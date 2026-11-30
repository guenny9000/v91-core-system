# V91 Ledger-Continuity-Audit (kein stilles PASS, Betreiber-Direktive 30.11.2026)

Status: VERBINDLICH ab 30.11.2026 (PR-Nummer siehe Aenderungslog-Zeile
dieser Marke).
Quelle: Betreiber-Direktive 30.11.2026 ("da war Kettenabbrueche ...
bring den Laden zum Laufen") + Fremd-Entwurf
"ledger_continuity_check_v2.py" (Modell-Report mit Vorher/Nachher-
Behauptungen und 3 Testfaellen).
Umsetzung: controller/ledger_continuity_audit.py + 18 Tests
(tests/test_ledger_continuity_audit.py) + diese Pins.

## Fremdbericht am Bestand nachgemessen

- ledger_continuity_check_v2.py EXISTIERT NICHT im Bestand (auch
  keine v1). Die Vorher/Nachher-Behauptungen des Berichts beschreiben
  einen Phantom-Entwurf, NICHT den Bestand (CLAIM != EVIDENCE). Der
  tragfaehige KERN der Regeln wurde uebernommen und am echten Bestand
  gebaut (Fremdbefund != V91-Messung, Kern uebernehmen).
- Phantom-Terminologie: "APPROVED/IDLE/VETO" existiert im Bestand
  nicht. Echt: Votes tragen approve (bool), Receipts tragen stance
  APPROVE/REJECT/ABSTAIN (quorum_evaluator/review_receipt).
- Phantom-Feld: "timestamp_utc" ist kein Ledger-Feld des Quorums.
  Echt: issued_at (int, Unix-Sekunden, Pflicht in beiden
  Record-Vertraegen quorum_vote und review_receipt).
- ECHT und bereits gefixt: der ReceiptStore-Sync-Pfad filterte
  Leerzeilen still (Luecke weggefiltert, stiller Pass moeglich).
  Behoben durch PR #680 (fail closed, plus Truncations-Pruefung,
  Nachverifikation auch bei unveraenderter Zeilenzahl). Die Regel
  "Leerzeile = Befund" gilt jetzt im Auditor genauso.

## Die 4 Betreiber-Regeln (im Auditor verriegelt)

1. ZEITSTEMPEL STRIKT: ohne gueltiges int-issued_at = NICHT_ZAHLBAR
   und BEFUND ZEITSTEMPEL_FEHLT. Ohne Zaehler, ohne Zeit, kein
   Ergebnis. NIEMALS 0-Ersatz, kein stiller Fenster-Pass.
2. KETTENBRUCH GENAU EINMAL: der erste prev-Mismatch ist DER
   KETTENBRUCH; danach bleibt chain_broken gesetzt, Folge-Eintraege
   zaehlen als NACH_BRUCH und erzeugen KEINEN zweiten falschen Bruch
   (kein Folge-Fehler gegen den alten Hash).
3. LEERZEILE = BEFUND: LUECKE_LEERZEILE, ZEILE_UNLESBAR,
   EINTRAG_UNVOLLSTAENDIG, ABGESCHNITTEN, HASH_UNPLAUSIBEL - nichts
   wird still uebersprungen.
4. SOLL-PROFIL != GESETZ: --soll-approve wird als SOLL-PROFIL gegen
   die MESSUNG gestellt ("Betreiber-Regel, KEIN Naturgesetz";
   ANNAHME != MESSUNG). Ein Profil wie 80/0/20 ist Betreiber-Regel,
   kein Welt-Gesetz.

## REUSE / NO_DUPLICATE_SYSTEMS

- quorum_ledger.py und receipt_store.py bleiben die fail-closed
  Lade-Kanaele (Manipulation = Lade-Abbruch). Der Auditor ERGAENZT
  eine read-only Diagnose, die ALLE Befunde auflistet statt beim
  ersten Fehler abzubrechen: AUDIT != LADEN.
- canonical_bytes spiegelt crypto_receipts.canonical_record_bytes
  (REUSE-Pin im Test; KANON == ABLEITUNG != ZWEITE_WAHRHEIT).
- Ed25519-Signaturpruefung bleibt bei review_receipt/crypto_receipts:
  der Audit prueft Struktur, Verkettung und Hash-Rechnung;
  AUDIT != WAHRHEIT.

## Betrieb (CLI, kein Daemon)

  python -m controller.ledger_continuity_audit PFAD \
      [--von SEK --bis SEK --soll-approve 0.8 --json]

Exitcodes: 0 = VERIFIZIERT (0 Befunde), 1 = BEFUNDE,
2 = NICHT_PRUEFBAR. Der Auditor schreibt NIEMALS
(AUDIT != EINGRIFF != VOLLZUG; BEFUND != PASS). Der konkrete
Ledger-Pfad auf SOLAR-DESKTOP-01 ist Betreiber-Sache (kein
Rechnerzugriff aus der Lauf-Sandbox); der Aufruf nimmt den Pfad
direkt als Argument.

## Ehrliche Grenzen

- BEFUND ist keine Freigabe und kein Eingriff; Reparatur bleibt am
  Bestand (fail-closed Kanaele) bzw. beim Betreiber.
- Fenster- und Profil-Aussagen gelten nur ueber zaehlbare Eintraege;
  NICHT_ZAHLBAR wird nie gezaehlt und nie versteckt.
- SIMULATION != ECHTLAUF; SCRIPTED != INSTALLED: ein gruenes
  Testergebnis ist KEIN Betriebsnachweis gegenueber realen
  Ledger-Dateien (reale Kettenzustaende: NICHT_GEPRUEFT bis Vorort-
  Messung).
