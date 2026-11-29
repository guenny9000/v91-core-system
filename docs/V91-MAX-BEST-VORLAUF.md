# V91 MAX-BEST-Vorlauf: Purge-Audit je Durchlauf (29.11.2026)

Betreiber-Direktive 29.11.2026: Vor jedem Steward-Durchlauf MAX-BEST
inkl. globalem Purge mit CO2-Ersparnis und weiteren Ressourcen.

## Umfang (gebaut und getestet)

controller/max_best_vorlauf.py (stdlib-only):

- scan_tree: ein Betreiber-Baum -> Purge-Kandidaten, nur gemessen:
  EXAKT-DUPLIKATE (SHA-256, ab 64 Bytes), GROSSDATEIEN (> 64 KiB,
  Report ohne Streichung), LEERDATEIEN (ohne .gitkeep/.keep).
  Symlinks werden nie gefolgt; Traversierung bleibt in der Wurzel.
- vorlauf_report: GLOBALER Hash-Abgleich UEBER alle uebergebenen Baeume
  hinweg (eine Datei in Repo A + identische Kopie in Repo B zaehlen als
  eine Duplikat-Gruppe). Ersparnis = Summe der redundanten Bytes
  (RECHNUNG != MESSUNG).
- co2_bilanz: CO2 NUR aus echter Messreihe (CSV Baseline vs. Nach)
  mit explizitem Emissionsfaktor, ausgewertet mit
  controller/impact.compute_impact [REUSE]. Ohne Messreihe bleibt CO2
  NICHT_GEPRUEFT; ungemessene CO2-Tonnen werden nie erfunden oder
  geschaetzt (UNGEMESSEN != GESCHAETZT, Betreiber-Vorgabe).
- CLI: python controller/max_best_vorlauf.py --baum core=/pfad
  [--baum agathon=/pfad ...]; JSON-Report, Exit 0/1/2.

## Bindende Regeln

- NUR_MELDEN_NICHT_LOESCHEN: das Modul loescht nichts. Jeder Purge
  wird als PR mit Blick entschieden (ISOLATE_NOT_DESTROY,
  DOCUMENTED != IMPLEMENTED).
- 'Global' = alle Betreiber-eigenen Repos, NIE fremde Systeme
  (FREIGABE != BERECHTIGUNG Dritter).
- Report-Evidenz ist keine Wirkung: WIRKUNG AUSSEN != REGISTRIEREN
  INNEN; RECHNUNG != MESSUNG; SCRIPTED != INSTALLED.

## Steward-Anbindung

Morgen- und Abend-Steward rufen den Vorlauf vor jedem Durchlauf auf:
Purge-Kandidaten pruefen (Lookup-vor-Bau), dann erst mergen/bauen.
Eine gefundene Duplikat-Gruppe fueert im selben Lauf zu einem
Purge-PR (ein Exemplar behalten, Vermerk im PR); Grossdateien werden
gemeldet und bleiben Betreiber-/Folgelauf-Entscheidungen.

## Ehrliche Grenzen

- Kein Host-Ressourcen-Monitoring: Byte-Zaehlung ueber Dateien ist
  keine Aussage ueber Laufzeit-Speicher oder Energie eines Hosts.
- CO2 braucht ECHTE Messreihen (Issue #101 Messpfad) und einen
  Emissionsfaktor mit Quelle; beides bleibt Betreiber-Aufgabe.
- Der Vorlauf ist ein Werkzeug, keine Wirkung: erst der ausgefuehrte
  Purge reduziert Ballast, und auch das ist REPO-INNERE Arbeit.
