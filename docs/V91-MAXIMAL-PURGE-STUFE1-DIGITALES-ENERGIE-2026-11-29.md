# V91-MAXIMAL-PURGE STUFE 1: DIGITALES und ENERGIE (Betreiber-Manifest 29.11.2026)

**Status:** BETREIBER-NORM, uebernommen 29.11.2026 (Manifest
"Maximal-Purge Stufe 1 - Digitales & Energie"). DIRECTIVE !=
VOLLZUG: Dieses Dokument vollstreckt nichts. Rang: unter der
Verfassung (docs/V91-VERFASSUNG-RESSOURCENSCHUTZ.md, V163.0.0);
APLP-Grenze und Betreiber-Direktive bleiben unberuehrt.

## 1. Grundsatz des Dauerlaufs

Alles, was keinen unmittelbaren, nachweisbaren Nutzen fuer
Sicherheit, Grundversorgung oder den aktiven Auftrag liefert,
wird aus dem Dauerlauf genommen: gestoppt, bereinigt, isoliert.
Massnahme bleibt von Meldung getrennt (MASSNAHME != MELDUNG);
jede Massnahme ist separat autorisiert und rueckrollbar
(ISOLATE_NOT_DESTROY, REVERSE vor FINAL).

## 2. Zielkomponenten (Norm-Katalog, Ausfuehrung ehrlich zugeordnet)

| Zielkomponente | Norm | Ausfuehrungs-Status |
|---|---|---|
| Unbekannte, unklassifizierte Dienste | START_STOPP_BEI_UNKNOWN: keine automatischen Starts fuer nicht verifizierte Skripte, Poller, experimentelle Konnektoren | OPERATOR-SCHRITT auf dem Betreiber-Host; hier NICHT ausgefuehrt |
| WSL2- und Docker-Subprozesse | ISOLATE und REDUCE: nicht benoetigte Container stoppen, ungenutzte Images und Volumes bereinigen, WSL bei Leerlauf herunterfahren | OPERATOR-SCHRITT auf dem Betreiber-Host; hier NICHT ausgefuehrt |
| Temporaere Daten und Caches | SIMPLIFY und RETIRE: verwaiste Logs, Build-Artefakte, Temp-Verzeichnisse entfernen | OPERATOR-SCHRITT; Repo-seitig bleibt controller/max_best_vorlauf.py (NUR_MELDEN_NICHT_LOESCHEN) und controller/waste_reduction_audit.py massgeblich (REUSE) |
| Netzwerk- und Cloud-Sync | REDUCE: dauerhafte Hintergrund-Synchronisation und redundante Polling-Schleifen abschalten; Abruf nur ereignisgesteuert | OPERATOR-SCHRITT auf dem Betreiber-Host; hier NICHT ausgefuehrt |
| Grundversorgung und Ledger | KEEP, hart verriegelt: Basissystem, thermische Lueftersteuerung, SHA-256-Pruefpfad, append-only Ledger bleiben aktiv | Bestehende Regel, siehe DAUERPROTOKOLL Abschnitt 2 |

Das im Manifest genannte lokale Cleanup-Skript des Betreibers
existiert NICHT in diesem Repository (Lookup 29.11.2026 belegt);
es bleibt ein Host-lokales Betreiber-Werkzeug und wird hier nicht
vorbehaltslos nachgebaut (SCRIPTED != INSTALLED).

## 3. UNKNOWN-Kollision eindeutig aufgeloest

START-Verweigerung bei UNKNOWN ist fail-closed und gilt fuer
NEUE Starts. Davon getrennt bleibt die Bestandsregel des
DAUERPROTOKOLLS unverletzt: NICHT_GEPRUEFT loest NIEMALS eine
blinde Abschaltung Bestehender aus; dafuer gilt die Pruefliste
des MAX-BEST-Vorlaufs je Kandidat (siehe
docs/V91-MAX-BEST-PURGE-2026-11-29.md).

## 4. Vorher-Nachher-Protokoll (nur mit echten Messwerten)

Vier Messwerte je Purge-Massnahme, vor und nach, als
Operator-Baseline:

- Leistungsaufnahme in Watt: Vorher UNKNOWN, Nachher UNKNOWN.
- RAM-Auslastung in GB und Prozent: Vorher UNKNOWN, Nachher UNKNOWN.
- Datentraeger-I/O im Leerlauf in Prozent: Vorher UNKNOWN, Nachher UNKNOWN.
- Freigegebener Speicherplatz in GB: UNKNOWN.

Bis der Betreiber am Host misst, bleiben ALLE Werte UNKNOWN
(UNKNOWN != PASS, UNGEMESSEN != GESCHAETZT). Ein Ledger-Eintrag
erfolgt NUR mit echten Messwerten; keine Watt-, RAM- oder
Speicherzahl wird geschaetzt oder erfunden. Die vier Werte sind
zugleich die Baselines, die der Tagesbericht Teil D WIRKUNG und
die Verfassung fuer den Wirkungsnachweis verlangen: eine
belegte Purge-Massnahme wird als Wirkungseintrag mit Behauptung,
Quelle, Datum und Ballast-Abbau gefuehrt.

## 5. Pseudo-Status-Token nicht uebernommen

Der Abschluss-Block des Manifests (kompakte Token-Formen fuer
Status, Begrenzung, Qualitaet, Stabilitaet, Drift, Gueltigkeit,
Sequenz und Verifizierung) wurde als Fiktions-Marker-Familie
erkannt und NICHT uebernommen: Solche Token sind selbst
zugeschriebene Pseudo-Evidenz (CLAIM != EVIDENCE) und duerfen
gemaeß controller/fiction_scan.py nie in Code, Konfiguration
oder Tests landen. Der ehrliche Status dieses Dokuments ist:
DOKUMENTIERT, NICHT VOLLZOGEN, Messwerte UNKNOWN.

## 6. Vollzug

Vollzug bleibt Betreiber-Aktion am eigenen Host. Jede ausgefuehrte
Stufe-1-Massnahme wird mit den vier Messwerten belegt und als
Wirkungseintrag im Tagesbericht Teil D gefuehrt
(DOKUMENT != VOLLZUG).
