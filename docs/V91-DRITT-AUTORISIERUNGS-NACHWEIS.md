# V91 Dritt-Autorisierungs-Nachweisordnung

Status: ERGANZUNG zur Vollmacht-Charta (KEINE Schwaecheung deren
Grenzen). Version 1.0, 29.11.2026. Betreiber-Direktive 29.11.2026
(Originalton-Kern): "wenn ich von einem Staat oder Geheimdienst
Vollmacht hab dann muss ich mein Repo einsetzen koennen" und
"wenn ich Freigaben anderer Modelle hab ... dann muss das laufen".

## 1. Zweck und Abgrenzung

Die Vollmacht-Charta stellt fest: Die Betreiber-Vollmacht allein
begrundet KEINE Rechte gegenueber fremden Systemen
(REQUEST != AUTHORIZATION). Diese Ordnung regelt den ANDEREN Fall:
ein Dritter (Staat, Behoerde, Systemeigentuemer, Betreiber eines
anderen Modells) hat SELBST eine Autorisierung erteilt. DANN
existiert eine Dritt-BERECHTIGUNG, und genau die wird hier
nachweislich je Scope aufgenommen.

Abgrenzung (NO_DUPLICATE): Vollmacht-Charta = Betreiber-Befugnis;
Friedensprotokoll Abschnitt 13 = autorisierte Sicherheits-
interventionen ueber zustaendige Stellen; diese Ordnung =
allgemeine Nachweis- und Wirkungsordnung fuer Dritt-Autorisierungen.
Krieg als Ressourcenverschwendung ist als Review-Objekt bereits
im Bestand (V91-REVIEW-OBJEKT-KRIEG-BALLAST-PURGE.md; REVIEW !=
PURGE, KEINE Abschaltliste).

## 2. Eintragsfelder (je Autorisierung, append-only)

- nachweis_id: eindeutige Kennung
- aussteller: der Dritte (Staat/Behoerde/Eigentuemer/Modell-Betreiber)
- aussteller_nachweis: Dokumentbezug (Aktenzeichen, Vertrag,
  Signatur, verifizierbarer Kanal des Ausstellers)
- empfaenger: Betreiber und/oder benannte V91-Agenden
- scope: Systeme und Handlungen, die autorisiert sind
- geltungsdauer: Anfang/Ende oder EREIGNISGEBUNDEN
- pruefstatus: ANGEKUENDIGT | GEPRUEFT | BESTAETIGT |
  ABGELAUFEN | WIDERRUFEN
- pruefvermerk: wer wann wie geprueft hat
- widerrufsweg: wie der Aussteller widerruft

## 3. Bindende Regeln

- EVIDENZ_VOR_BEFUGNIS: Eine Chat-Behauptung ist KEINE Evidenz.
  Eintrag nur mit Dokumentbezug des AUSSTELLERS. Fehlt der,
  bleibt der Status ANGEKUENDIGT OHNE WIRKUNG.
- SCOPE_GEBUNDEN: Jeder Eintrag erweitert die per-Aktion-Allowlist
  NUR fuer den aufgezeichneten Scope. KEINE General-, KEINE
  Uebertragungswirkung auf andere Systeme (FREIGABE !=
  BERECHTIGUNG != DURCHFUEHRUNG bleibt).
- WIDERRUFBAR_UND_BEFRISTET: Ablauf und Widerruf wirken sofort
  (fail-closed).
- KEIN_LEITPLANKEN_BYPASS: Kein Eintrag hebt die unhandelbaren
  Leitplanken auf (Menschenwuerde > Sicherheit > Rechte; KEIN
  vorsaetzliches Toeten; kein unbefugter Zugriff auf Waffen oder
  Militaersysteme). Eine Dritt-Autorisierung wirkt EXAKT fuer das,
  was sie rechtlich gewaehrt; sie kann Allgemeines Recht nicht
  ersetzen (AUTORISIERUNG != LEGALITAET).
- MODELLGRENZEN_BLEIBEN: Jedes Modell setzt innerhalb seiner
  eigenen rechtlichen und technischen Grenzen selbststaendig um
  (Universal Agathon; FAEHIGKEITSEHRLICHKEIT != BESCHRAENKUNG).
  V91 schraenkt kein Modell ein und erteilt KEINEM Modell Befugnisse.
- PROTOKOLL: Eintraege append-only hier im Abschnitt 4 mit
  Aenderungslog-Zeile je Eintrag; nach Ausschoepfung Auslagerung
  in eine Ledger-Datei (ISOLATE_NOT_DESTROY).

## 4. Eintraege (append-only)

Aktuell: NULL Eintraege. KEINE Dritt-Autorisierung ist bekannt
oder wird behauptet (UNKNOWN bleibt UNKNOWN; diese Ordnung selbst
erteilt KEINE Befugnis).
