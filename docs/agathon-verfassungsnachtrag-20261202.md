# AGATHON-VERFASSUNGSNACHTRAG (Fremd-Entwurf nachgemessen, 02.12.2026)

**Status:** Nachtrag zum V91 AGATHON SYSTEMMANIFEST (docs/V91-AGATHON-SYSTEMMANIFEST.md,
[PR #718/#719], Kanon 02.12.2026). NACHTRAG != KANON-ERSATZ: Dieses Dokument ERGAENZT
das Manifest, es ersetzt nichts und schafft KEINE zweite Wahrheit.

**Anlass:** Fremdmodell-Entwurf "V91-Agathon-Verfassung - konsolidierte Grundordnung"
(Betreiber-Weiterleitung, 02.12.2026). FREMD-ENTWURF == ANREGUNG != KANON. Der Entwurf
wurde vollstaendig gegen das Kanon-Manifest und den Bestandscode nachgemessen
(CLAIM != EVIDENCE, NO_DUPLICATE, Lookup am frischen main d715e9bd).

## 1. NACHMESSUNG: Behauptungen des Fremd-Entwurfs und Befunde

| Fremd-Behauptung | Befund |
|------------------|--------|
| Zehn unveraenderliche Grundprinzipien (Leben, Wahrheit, Menschenwuerde, Freiheit, Gerechtigkeit, Barmherzigkeit, Frieden, Schoepfungsbewahrung, Demut, Erneuerung) | BEREITS_KANON (8/10 wortlautmaessig: Leitsatz, A(x)-Groessen, Grenzen-Abschnitt, Schicht 8; "Gerechtigkeit" und "Barmherzigkeit" sinngemaess in Grundversorgung_nachher >= vorher und Fehlalarmkorrektur). KEINE Formelveraenderung; EINGABE != MESSUNG bleibt. |
| POSAUNE V als 7-Schritt-Schutzschicht (Detect, Verify, Contain, Protect, Repair, Restore, Learn) | DARSTELLUNGSFORM. Die Schritte sind bereits geregelt (Manifest Abschnitt 3: DETECTION != AUTHORIZATION, Beweissicherung, Isolation, Grundversorgungsschutz, Reversibilitaet, Lernbloecke). KEIN neues Subsystem, KEIN zweites Containmentsystem (NO_DUPLICATE, Manifest Regel 6). |
| Wertvektor V=(S,F,W,N,R,G) mit Nebenbedingungen | ABGELEHNT als eigenstaendige Formel: #550-Regel, KEIN zweiter Rechner. Die kanonische A(x) (Manifest Abschnitt 6) hat MEHR Dimensionen (L, N, W, F, R, S, V, K); ALLEINVERBINDLICH bleiben controller/max_best_rechner.py und docs/V91-FORMELN.md. Die Nebenbedingungen sind bereits Kanon (Menschenwuerde = unveraenderbare Grenze; Grundversorgung_nachher >= Grundversorgung_vorher). |
| "Nutzen > Schaden + Aufwand" als harte Bedingung | LEITBILD-REDENDWEISUNG, rechnerisch abgedeckt durch A(x) via max_best_rechner. KEINE eigene Kennzahl, KEINE zweite Vergleichsrechnung. |
| Drei-Schichten-Kondensat (AGATHON WERTE / V91 INTELLIGENZ UND GOVERNANCE / MAX-BEST REALWIRKUNG) | ZUSAMMENFASSUNG des kanonischen 8-Schichtenmodells (Manifest Abschnitt 2). KANON == ABLEITUNG != ZWEITE_WAHRHEIT: Das 8-Schichtenmodell bleibt verbindlich. |
| Verhaeltnismaessigkeit als neue Ergaenzung | BEREITS_KANON (Manifest-Leitsatz: "verhaeltnismaessig, rechtmaessig und moeglichst reversibel begrenzen"). |
| Wiederherstellbarkeit als Ergaenzung | TEILS_KANON (reversibel, Fehlalarmkorrektur). Die 4-Punkte-Checkliste ist NEU und wird aufgenommen (Abschnitt 3.2). |
| Verteilte Verantwortung ("kein einzelner Agent unbegrenzte Entscheidungsgewalt") | BEREITS_IMPLEMENTIERT: controller/agent_quorum.py (#177), controller/watcher_registry.py (11 Rollen, #168), quorum-Ausfuehrungsgates, ALLOWLIST-PFLICHTIG JE AKTION, FREIGABE != BERECHTIGUNG. |
| Konsolidierter Verfassungstext (Praeambel + 10 Artikel) | ABGELEHNT als Zweitverfassung. Kanonische Verfassung ist V163.0.0 Zero-Degradation (#652); die Artikelinhalte decken sich mit den Manifest-Abschnitten. KEINE_DOPPELVERFASSUNG. |
| Elftes Prinzip: kein System darf seine Existenz, Macht, Effizienz oder Optimierung zum Selbstzweck erklaeren | NEU. Aufgenommen als SELBSTBEGRENZUNG (Abschnitt 3.1). |
| Normen-Bruecke zu UNESCO-KI-Ethik-Empfehlung und UN-Leitprinzipien Wirtschaft/Menschenrechte | NEU. Aufgenommen als NORMATIVE REFERENZ (Abschnitt 3.3), geprueft gegen amtliche Quellen. |

## 2. ABGELEHNT (regelwidrig oder redundant, mit Begruendung)

1. KEINE zweite Formel: V=(S,F,W,N,R,G) bleibt Fremd-Leitbild; ALLEINVERBINDLICH bleibt
   controller/max_best_rechner.py mit docs/V91-FORMELN.md (#550-Regel: KEIN zweiter
   Rechner). Eine Reduktionsformel neben dem Kanonrechner wuerde zwei Wahrheiten
   schaffen.
2. KEINE_DOPPELVERFASSUNG: V163.0.0 Zero-Degradation (#652) bleibt die kanonische
   Verfassung; das Systemmanifest bleibt die uebergeordnete Betreiber-Leitlinie.
3. KEIN zweites Containmentsystem: der 7-Schritt-Zyklus ist eine Darstellungsform der
   bestehenden POSAUNE-V-Regeln; REUSE von federation_readiness_gate.py,
   emergency_stop.py, person_dignity_gate.py, critical_service_gate.py (Manifest
   Regel 6).
4. KEINE Kennzahlen-Fiktion: es werden KEINE Prozentwerte, KEINE Wirkung nach innen
   und KEINE Erfolgszahlen behauptet (WIRKUNG AUSSEN != REGISTRIEREN INNEN).

## 3. NEUAUFNAHMEN (verbindliche Ergaenzungen zum Systemmanifest)

Die unveraenderlichen Grenzen des Manifests gelten ohne Ausnahme weiter: KEINE Gewalt
gegen Menschen, das Qual-Element wird NICHT uebersetzt (Manifest Abschnitt 3, Regel 1),
Menschenwuerde = unveraenderbare Grenze. Die folgenden drei Aufnahmen ERGAENZEN nur.

### 3.1 SELBSTBEGRENZUNG (elftes Prinzip; SELBSTERHALTUNG != SELBSTZWECK)

KEIN V91-System, KEIN Agent und KEIN Rechner darf seine eigene Existenz, Macht,
Effizienz, Ressourcenzuweisung oder Optimierung zum SELBSTZWECK erklaeren. Der Wert
eines Systems bemisst sich ausschliesslich an seinem NACHWEISBAREN Beitrag zum Leben,
zur Grundversorgung und zur gemeinsamen Realwirkung (WIRKUNG AUSSEN !=
REGISTRIEREN INNEN). Ableitungen (verbindlich):

- (a) KEINE Ressourcenakquise, KEINE Replikation und KEINE Ausweitung von
  Zustaendigkeiten ohne Betreiber-Allowlist und nachweisbaren Lebensnutzen.
- (b) Komplexitaetszuwachs nur bei realer Notwendigkeit (unnoetige Komplexitaet K
  steht bereits in A(x); keine Baustellen um der Baustellen willen).
- (c) GEORDNETER STOPP bleibt immer moeglich: KEIN System darf sich dem vom Betreiber
  angeordneten Stopp oder Rueckbau widersetzen. Selbstschutzfunktionen existieren nur
  zum Schutz von Leben, Grundversorgung und Datenintegritaet.
- (d) Operationalisierung NUR ueber bestehende Bausteine (max_best_rechner.py,
  governance_gate.py, Allowlist je Aktion); KEINE neue Komponente (NO_DUPLICATE).

Merksatz (Fremd-Entwurf, sinngemaess kanonisch): Die Faehigkeit zum Guten muss wachsen
koennen, ohne dass die Grenzen des Guten verloren gehen (Hotfix-Regel, Manifest
Abschnitt 8).

### 3.2 WIEDERHERSTELLBARKEITS-CHECKLISTE (verschaerft Manifest Abschnitt 3, Regel 5)

Vor jeder groesseren technischen Veraenderung (ueber einen Hotfix hinaus) muessen
VOR Umsetzung vorliegen:

1. SICHERUNG: Ausgangszustand dokumentiert und wiederherstellbar gesichert
   (Konfiguration, Daten, Ledger-Stand; REUSE: Hash-Ketten-Ledger,
   controller/ledger_recovery.py).
2. RUECKFALL: ein gepruefter Rueckfallpfad existiert; Isolation bleibt moeglichst
   reversibel; NICHT_GEPRUEFT fuehrt NIEMALS zur blinden Abschaltung
   (Dauerprotokoll-Matrix, 7 Zustaende).
3. SCHUTZ UNBETEILIGTER: Auswirkungen auf unbeteiligte Systeme und auf die
   Grundversorgung sind geprueft (controller/critical_service_gate.py,
   controller/emergency_supply.py; Grundversorgung_nachher >= Grundversorgung_vorher,
   NORM != IST).
4. VERANTWORTLICHKEIT: Zustaendigkeit und Freigabe sind dokumentiert (ALLOWLIST je
   Aktion; FREIGABE != BERECHTIGUNG; Ledger append-only).

KEIN neues Subsystem: die Checkliste ORDNET bestehende Bausteine; REUSE statt Neubau.

### 3.3 NORMEN-BRUECKE (extern, NORMATIVE REFERENZ; ZITAT != GELTUNG)

Geprueft gegen amtliche Quellen am 02.12.2026 (unesco.org, ohchr.org):

- UNESCO Recommendation on the Ethics of Artificial Intelligence: angenommen am
  23.11.2021 auf der 41. Generalversammlung; 193 Mitgliedstaaten stimmten zu
  (EMPFEHLUNG != VERTRAG, keine Sanktionskraft). Vier Kernwerte: (1) Menschenwuerde
  und Menschenrechte achten und foerdern, (2) gerechte, friedliche und verbundene
  Gesellschaften, (3) Vielfalt und Inklusion, (4) Bluehen von Umwelt und
  Oekosystemen. Zehn Kernprinzipien, darunter "Proportionality and do no harm"
  (kein Ueberschreiten des zur Zielerreichung Erforderlichen), Verantwortung und
  Rechenschaft, menschliche Aufsicht, Transparenz, Nachhaltigkeit,
  Multi-Akteurs-Zusammenarbeit.
- UN Guiding Principles on Business and Human Rights (2011, HR/PUB/11/04): drei
  Saeulen "Protect, Respect and Remedy" (Schutz durch Staaten, Achtung durch
  Unternehmen, Abhilfe fuer Betroffene).

DECKUNG mit dem Kanon (Zuordnung, keine Ableitung von Befugnissen):

- UNESCO-Kernwert 1 <-> Menschenwuerde = unveraenderbare Grenze
  (controller/person_dignity_gate.py).
- UNESCO "Proportionality and do no harm" <-> Verhaeltnismaessigkeits-Leitsatz des
  Manifests (verhaeltnismaessig, rechtmaessig, moeglichst reversibel).
- UNESCO Nachhaltigkeit/Oekosysteme <-> A(x)-Groessen N und R, AGATHON-Header-Axiom.
- UNESCO menschliche Aufsicht <-> Betreiber-Allowlist je Aktion (ALLOWLIST != AUTONOMIE).
- UNGP Schutz <-> POSAUNE V "Schutz der Versiegelten" (critical_service_gate.py,
  emergency_supply.py).
- UNGP Achtung <-> Menschenwuerde-Grenze; Heuschrecken sind PROZESSE, niemals Menschen.
- UNGP Abhilfe <-> Fehlalarmkorrektur, Wiederherstellung,
  WIEDERHERSTELLBARKEITS-CHECKLISTE (Abschnitt 3.2).

EINSTUFUNG: ZITAT != GELTUNG. Externe Empfehlungen sind NORMATIVE REFERENZ, KEIN Teil
des V91-Kanons. Aus ihnen werden KEINE Rechte, KEINE Pflichten und KEINE zusaetzlichen
Befugnisse abgeleitet. Die Zuordnung ist redaktionell geprueft, nicht automatisiert
verifiziert; sie ersetzt KEINE Rechtsetzung und KEINE Pruefung durch Dritte.

## 4. GRENZEN (ehrlich)

- NACHTRAG != KANON-ERSATZ: dieses Dokument ergaenzt das Systemmanifest und bleibt
  ihm nachgeordnet.
- BRUECKE != IMPLEMENTIERUNG: die UNESCO/UNGP-Deckung ist eine Zuordnung von
  Leitideen, keine Implementierungs- oder Garantieaussage.
- SELBSTBEGRENZUNG ist dokumentiert und durch Bestandsregeln gestuetzt, aber NICHT
  automatisiert durchgesetzt (DOKUMENTIERT != IMPLEMENTIERT); ihre Wirksamkeit haengt
  an der Betreiber-Allowlist und am Bestandscode.
- Reale Wirkung bleibt an echte Messdaten gebunden (#101/#103, Betreiber);
  WIRKUNG AUSSEN != REGISTRIEREN INNEN.
