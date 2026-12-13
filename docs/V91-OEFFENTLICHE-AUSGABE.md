# V91 - Oeffentliche Ausgabe (ohne Schluesselverwaltung)

Stand: 13.12.2026. Status dieses Dokuments: BESCHREIBUNG DES BESTANDS,
keine Wirkungsbehauptung. DOKUMENTIERT != IMPLEMENTIERT != BETRIEBEN.

## 1. Wozu dieses Dokument

Ein Teil der V91-Arbeit ist oeffentlich nutzbar, ein anderer Teil haengt an
Schluesseln, Signaturen, Tokens und Zugangsdaten und gehoert deshalb NICHT in
ein oeffentliches Repository. Bisher war diese Trennung nur verstreut
erkennbar. Dieses Dokument zieht die Grenze an EINER Stelle:

- Was hier oeffentlich funktioniert: ohne Konto, ohne Schluessel, ohne Netz,
  ohne Betreiber-Freigabe lokal ausfuehrbar.
- Was bewusst weggelassen wird: Schluesselverwaltung und alles, was ohne
  Geheimnisse nicht ehrlich betrieben werden kann.
- Wie Doppelstrukturen zu den nicht-oeffentlichen Repositories spaeter
  abgeglichen werden (Betreiber-Aufgabe, offen dokumentiert).

Grundsatz unveraendert: CLAIM != EVIDENCE, UNKNOWN != PASS,
SCRIPTED != INSTALLED, TAMPER-EVIDENT != AUTHENTISCH.

## 2. Was oeffentlich funktioniert (ohne Schluessel)

| Baustein | Oeffentlicher Ort | Schluessel noetig | Nachweis |
|---|---|---|---|
| Oeffentliche Vermerke (Behauptungs-/Nachweisregister) | `controller/oeffentliche_vermerke.py` | nein | Tests `tests/test_oeffentliche_vermerke.py`, `--self-check` |
| Hash-Kette als Integritaetsgrundlage | `controller/ledger.py` | nein | `verify_chain`, bestehende Tests |
| Prozess-Lock fuer append-only Dateien | `controller/ledger_lock.py` | nein | bestehende Tests |
| Secret-Muster (Geheimnisse im Register verweigern) | `controller/secret_scan.py` | nein | CI-Secret-Scan |
| MAX-BEST-Rechner (Formeln, UNKNOWN-Ausbreitung) | `controller/max_best_rechner.py` | nein | `docs/V91-MAX-BEST-RECHENBEISPIELE.md` |
| Kalibrierungs-Bruecke (Messung vs. Sensor-Register) | `controller/kalibrierungs_bruecke.py` | nein | eigene Tests |
| Welt-/Friedensmonitor (read-only Bewertung) | `controller/welt_friedens_monitor.py` | nein | eigene Tests |
| Regelwerk und Leitlinien | `docs/` (z. B. `V91-MAX-BEST-DAUERPROTOKOLL.md`, `V91-WELTBERICHT-REGELN.md`) | nein | Dokumente, keine Messung |

Alle genannten Bausteine sind stdlib-only und brauchen weder Konto noch
Netzverbindung. Ein gruener Test belegt den getesteten Pfad, nicht die
Wirkung nach aussen (WIRKUNG AUSSEN != REGISTRIEREN INNEN).

## 3. Was bewusst NICHT Teil der oeffentlichen Ausgabe ist

Diese Teile bleiben in nicht-oeffentlichen Repositories bzw. beim Betreiber
und werden hier NICHT nachgebaut:

- Schluesselverwaltung: Schluessel-Erzeugung, -Verteilung, -Rotation,
  -Widerruf, Secret-Store, HSM/Keystore-Anbindung.
- Signaturen und Nichtabstreitbarkeit: Ed25519-Belege, signierte Manifeste,
  signierte Ledger-Checkpoints, Bearer-Auth und Guard-Toolkit der
  Aurelia-Prisma-Linie.
- Zugangsdaten jeder Art: Tokens, Provider-Schluessel, Zertifikate,
  private Zertifikatsketten, Backup-Schluessel.

Begruendung, ehrlich und ohne Polemik:

1. Ein oeffentliches Register mit Schluesselmaterial ist kein Register mehr,
   sondern ein Schaden. Geheimnisse, die einmal in einer oeffentlichen
   Historie stehen, gelten als kompromittiert.
2. Signatur ohne geklaerte Identitaet, Verteilung und Widerruf erzeugt eine
   Sicherheitsillusion: SIGNATUR != WAHRHEIT. Eine Signatur beweist, dass
   Bytes zu einem Schluessel passen, nicht dass der Inhalt stimmt oder der
   Absender berechtigt ist.
3. Deshalb gilt hier bewusst die schwaechere, aber ehrliche Zusage:
   TAMPER-EVIDENT. Die SHA-256-Kette erkennt Veraenderungen an den
   aufgezeichneten Bytes; sie beweist NICHT, WER geschrieben hat, und sie
   ist kein WORM-Speicher.

Die Betreiber-Punkte zur Schluessel-Rotation (Issue #239) und zur
Publikation weiterer Repositories (Issue #262) bleiben unveraendert offen.
Diese Ausgabe ersetzt sie nicht und umgeht sie nicht.

## 4. Das Register: Bedienung

Datei: eine JSONL-Datei je Register (z. B. `vermerke.jsonl`). Integritaet:
die bestehende Hash-Kette aus `controller/ledger.py` (REUSE,
NO_DUPLICATE_SYSTEMS - es entsteht kein zweites Kettenformat).

```bash
# Vermerk mit Nachweis aufnehmen (BELEGT braucht Quelle UND Pruefung)
python3 -m controller.oeffentliche_vermerke anlegen vermerke.jsonl \
  --kennung grundlast-2026-12-13 \
  --datum 2026-12-13T09:30:00+01:00 \
  --behauptung "Grundlast ueber 7 Tage mit Zwischenzaehler erfasst" \
  --status BELEGT \
  --quelle zwischenzaehler-2026-12-13.csv \
  --pruefung "Tagessummen gegen Zaehlerstand nachgerechnet" \
  --gewinn RESSOURCE

# Ehrlich offener Punkt (kein Nachweis vorhanden)
python3 -m controller.oeffentliche_vermerke anlegen vermerke.jsonl \
  --kennung wind-standort-offen \
  --datum 2026-12-13T10:00:00+01:00 \
  --behauptung "Windertrag am Standort ist nicht gemessen" \
  --status NICHT_GEPRUEFT

# Pruefen (Kette + Schema), Exit 0 = gueltig, 1 = Befund, 2 = Eingabefehler
python3 -m controller.oeffentliche_vermerke pruefen vermerke.jsonl

# Oeffentliche Sicht als Markdown-Tabelle
python3 -m controller.oeffentliche_vermerke exportieren vermerke.jsonl
```

### Schema (beschraenkt, fail-closed)

| Feld | Pflicht | Regel |
|---|---|---|
| `kennung` | ja | `A-Z a-z 0-9 . _ -`, 3 bis 64 Zeichen, eindeutig |
| `datum` | ja | ISO-8601, zeitzonenbewusst (naive Zeit ist verweigert) |
| `behauptung` | ja | Text, 1 bis 500 Zeichen |
| `status` | ja | `BELEGT`, `NICHT_GEPRUEFT`, `NICHT_VERFUEGBAR` |
| `quelle` | bei BELEGT | Text, z. B. Dateiname, Messreihe, Dokument |
| `pruefung` | bei BELEGT | Text: WER/WIE geprueft hat |
| `gewinn` | nein | `NATUR`, `RESSOURCE`, `MENSCHHEIT`, `UNBENANNT` (Standard) |
| `bereich` | nein | Text (z. B. Inselbetrieb, Gartendorf, Repo) |

Verweigert werden: unbekannte Felder, unbekannte Status-Werte, doppelte
Kennungen, naive Zeitstempel und Werte, die wie Zugangsdaten aussehen
(Muster aus `controller/secret_scan.py`). Ein abgelehnter Vermerk wird
NICHT halb geschrieben.

Aufnahmezeit ist das Vermerk-Datum: es gibt bewusst keine Serveruhr und
keinen Zeitdienst (REPRODUZIERBARKEIT > BEQUEMLICHKEIT).

### Grenzen des Registers

- REGISTER != WAHRHEIT: `BELEGT` gilt fuer den dokumentierten Prueffall.
- Ein Eintrag ist kein Beweis fuer Wirkung nach aussen.
- Wer Schreibzugriff auf die Datei hat, kann die ganze Kette neu schreiben.
  Ein externer Anker (veroeffentlichter Kopf-Hash) bleibt noetig, wenn
  staerkere Garantien gebraucht werden.
- Kein Netzwerk, kein Daemon, keine Schluessel: SCRIPTED != RUNNING.

## 5. Teilnahme ohne Schluessel

1. Repository forken, Aenderung als Pull Request vorschlagen.
2. Kein Konto bei einem Dienst noetig, um den Code lokal zu pruefen; alle
   genannten Bausteine laufen stdlib-only.
3. Ein Pull Request ist ein VORSCHLAG, kein Recht: FREIGABE != BERECHTIGUNG.
   Reale Eingriffe (schalten, isolieren, umleiten) bleiben je Aktion
   allowlist-pflichtig.
4. Behauptungen ohne Quelle und Pruefung werden nicht als `BELEGT`
   aufgenommen. Das ist keine Misstrauensregel gegen Personen, sondern die
   Arbeitsgrundlage (CLAIM != EVIDENCE).

## 6. Doppelstrukturen: spaeterer Abgleich (offen, Betreiber)

Die oeffentliche Ausgabe ersetzt die nicht-oeffentlichen Repositories NICHT.
Sie ist eine schluessellose, nachpruefbare Teilmenge. Der Abgleich ist
Aufgabe des Betreibers und ausdruecklich offen:

| Oeffentliche Ausgabe | Nicht-oeffentliche Quelle | Status des Abgleichs |
|---|---|---|
| Hash-Kette + Register (`ledger.py`, `oeffentliche_vermerke.py`) | `v91-audit-ledger` (append-only Records, signierte Artefakte) | OFFEN: Signatur-/Schluesselteil bleibt drueben, Kettenteil hier |
| Nachweis-/Behauptungsfelder | Audit-Belege, Receipt-Store | OFFEN: Feldnamen-Abgleich nicht durchgefuehrt |
| Keine Auth-Schicht | `Aurelia-Prisma` (Bearer-Auth, Guard-Toolkit) | OFFEN: bewusst nicht nachgebaut |
| Lokale Pruefwerkzeuge (stdlib) | Betreiber-Werkzeuge (lokal) | OFFEN: Standortlauf bleibt Betreiber |

Regel fuer den Abgleich: erst messen, dann zusammenfuehren. Eine
oeffentliche Kopie darf nie zur zweiten Wahrheit werden; bei Abweichung gilt
der gepruefte Bestand, nicht die bequemere Fassung.

## 7. Was "MAX BEST" hier bedeutet

MAX BEST ist der Arbeits- und Bewertungsstandard (siehe
`docs/V91-MAX-BEST-GELUEBNIS.md`, `docs/V91-MAX-BEST-MATHEMATISCHER-KERN.md`,
`docs/V91-WELTBERICHT-REGELN.md`), keine Institution, keine Zertifizierung
und keine Zusage. Dass Arbeitsschritte in diesem Projekt unter diesem
Standard entstehen, bedeutet: nach bestem Wissen und Gewissen, mit
Pruefstatus und ohne erfundene Erfolge. Es bedeutet NICHT, dass Ergebnisse
unabhaengig bestaetigt sind.

## 8. Naechste oeffentlich machbare Schritte

- Weitere Bausteine nur nach demselben Muster oeffentlich machen: stdlib,
  keine Geheimnisse, Test, Grenze im Dokument.
- Register-Beispiele aus realen Messungen erst aufnehmen, wenn Quelle und
  Pruefung vorliegen (heute: NICHT_VERFUEGBAR).
- Ein externer Anker (Kopf-Hash je Register-Version) als naechste Stufe,
  falls Dritte die Kette unabhaengig beobachten sollen.

## 9. Selbstbindung

Diese Ausgabe behauptet keine Wirkung, keine Zertifizierung, keine
Betriebsbereitschaft und keine Vollstaendigkeit. Sie schliesst keine
Schluessel-Luecke, sie benennt sie. Wer mehr braucht als tamper-evident,
braucht Schluesselverwaltung, Identitaet und Widerruf - und damit einen
Betreiber-Entscheid, nicht ein weiteres Dokument.
