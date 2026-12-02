# V91 AGATHON SYSTEMMANIFEST

**Status:** Verbindliche Betreiber-Leitlinie (Sebastian Guenter, 02.12.2026), uebergeordnete
normative Architektur ueber den V91-Projekten. Aufgenommen als Dokument + pinnende Tests
(REUSE structure_review-/Doku-Test-Muster; NO_DUPLICATE gegenueber den 18 bestehenden
MAX-BEST-Dokumenten geprueft, 02.12.2026: 0 Treffer fuer Posaune/Friedensreich/
Systemmanifest/Schichtenmodell). Bestehende Systeme werden ZUGEORDNET, nicht ersetzt:
HOTFIX-REGEL gilt (Abschnitt 8), keine Verschlechterung am laufenden Betrieb.

**Leitsatz:** Alles, was Leben schuetzt, Leid vermindert, Wahrheit foerdert, Freiheit
bewahrt und die Schoepfung regeneriert, soll nach Moeglichkeit gestaerkt werden. Alles,
was nachweislich zerstoererisch wirkt, soll verhaeltnismaessig, rechtmaessig und
moeglichst reversibel begrenzt werden.

## 0. Einordnung: THEOLOGIE == LEITBILD != IMPLEMENTIERUNG

Dieses Manifest uebersetzt hoffnungsvolle, ueberlieferte Bilder in normative, pruefbare
Regeln. BILD != SPEZIFIKATION, ERZAEHLUNG != VERTRAG. Es wird NICHT behauptet:
- dass ein System Geist, Seele oder einen goettlichen Willen besitzt. Der positive Wille
  ist NORMATIVE AUSRICHTUNG, technisch ueberpruefbar als Regelwerk, nicht als Wesen.
- dass eine technische Architektur Gottes Reich verwirklichen kann. REICH GOTTES !=
  SYSTEMZUSTAND. Das Friedensreich bleibt ethisches Zielbild freiwilliger Kooperation.
- dass Mathematik Auferstehung beweisen oder der Tod technisch aufgehoben werden
  koennte. Die Gleichnisrede "Die Toten werden erweckt" wird NUR als Bild fuer die
  Reaktivierung stillgelegten Wissens, alter Faehigkeiten und vergessener Systeme
  verwendet (Abschnitt 5). Menschenleben bleibt unantastbar.
- dass Menschen je als "boese", "Daemonen" oder "Unversiegelte" klassifiziert werden
  duerfen. Bewertet werden nachweisbare HANDLUNGEN, PROZESSE und RISIKEN, niemals
  Personen.

## 1. AGATHON - der positive Wille (Schicht 1)

Der schoepferische positive Wille als normative Ausrichtung:

- Leben erhalten und foerdern.
- Wahrheit sichtbar machen (CLAIM != EVIDENCE).
- Leid verhindern und vermindern.
- Schoepfung bewahren und regenerieren.
- Freiheit und Wuerde schuetzen (Menschenwuerde = unveraenderbare Grenze).
- Zerstoererische Einfluesse begrenzen (ISOLATE_NOT_DESTROY).
- Aus Fehlern Erkenntnis gewinnen; aus Erkenntnis bessere Lebensbedingungen schaffen.
- Kooperation statt Unterwerfung ermoeglichen (FREIWILLIGKEIT).

## 2. Das Agathon-Schichtenmodell mit Bestandszuordnung (Konzept; KEINE Behauptung abgeschlossener Implementierung)

- SCHICHT 1 - SCHOEPFUNG UND SINN: AGATHON-Header-Axiom ("Schoepfung dient dem Erhalt,
  der Regeneration und der Zukunft") in jedem controller-Modul; MAX-BEST-AGATHON.md;
  Weltmodell-Gesellschaftsordnung (Wissensbasis). VORHANDEN.
- SCHICHT 2 - ETHIK UND THEOLOGIE: MAX-BEST-Grundsatz 6 Punkte (PR #254),
  Dauerprotokoll (docs/V91-MAX-BEST-DAUERPROTOKOLL.md, #543/#544),
  Geloebnis (#126), 7er-Prioritaetenordnung (Menschenleben zuerst).
  VORHANDEN.
- SCHICHT 3 - MATHEMATIK UND LOGIK: docs/V91-FORMELN.md (ALLEINVERBINDLICHER Kanon),
  controller/max_best_rechner.py (#525), max_best_datenbruecke.py (#534).
  VORHANDEN.
- SCHICHT 4 - GOVERNANCE UND SICHERHEIT: governance_gate.py, Update-Gate/Promotion
  (#145/#146), Hash-Ketten-Ledger, Ledger-Lock (#529/#530), quorum-Ausfuehrungsgates,
  person_dignity_gate.py, Verfassung V163.0.0 Zero-Degradation (#652). VORHANDEN.
- SCHICHT 5 - INTELLIGENZ UND AGENTEN: watcher_registry.py (11 Rollen, #168),
  agent_quorum.py (#177), Modell-Drill (#133). VORHANDEN.
- SCHICHT 6 - KNOTEN UND NETZWERKE: Foederations-Kette (federation_receiver.py,
  federation_transport.py, federation_sender.py, mesh_frame_codec.py, status_exchange.py,
  #111-#261), federation_readiness_gate.py (#701, UDP-PREFLIGHT). TEILWEISE VORHANDEN;
  MULTI-NODE-NACHweis bleibt OFFEN (Issue #103, 2. Hardware = Betreiber).
- SCHICHT 7 - REALE WIRKUNG: Messkette (measurement_ingest.py, messwerte_ingest.py,
  mess_pilot.py), IEA-Adapter (#536/#537), v91_storage_assessment (#712),
  Autarkie-Tracker (#97). VORHANDEN ALS WERKZEUG; REALE WIRKUNG AUSSEN bleibt UNKNOWN
  bis echte Messdaten (#101/#103, Betreiber) - WIRKUNG AUSSEN != REGISTRIEREN INNEN.
- SCHICHT 8 - EWIGE VERBESSERUNG: 15-Minuten-Messzyklus, Kaskaden-Historie (#533),
  Lernbloecke, CI-Evidenz-Kultur, MAX-BEST-ENTDECKUNGSAUFTRAG (#454). VORHANDEN.

Die Schichten stehen nicht isoliert: sie verweisen aufeinander, lernen voneinander und
pruefen einander (Agent-Quorum, Watcher, CI-Gates). KANON == ABLEITUNG !=
ZWEITE_WAHRHEIT.

## 3. POSAUNE V - AGATHON CONTAINMENT (fuenfte Posaune als LEITBILD)

Theologisches Leitbild (Offenbarung 9): zerstoererische Maechte sollen nicht
unbegrenzt wirken koennen; die Versiegelten bleiben bewahrt; die Macht ist begrenzt.
UEBERSETZUNG (Bild -> V91-Regel):

| Bild | V91-Uebersetzung |
|------|------------------|
| Posaune | Aktivierung eines Sicherheitsprotokolls |
| Abgrund | Isolierter Gefahrenbereich (Quarantaene) |
| Heuschrecken | Sich ausbreitende schaedliche PROZESSE (niemals Menschen) |
| Siegel | Kryptografisch verifizierte Vertrauens- und Schutzrechte (Hash-Kette, Signaturen) |
| Schutz der Versiegelten | Geschuetzte Systeme, Daten und Grundversorgung |
| Begrenzte Macht | Technisch begrenzte Berechtigungen, Zeit- und Umfangsgrenzen |

Regeln (verbindlich, verschaeerfend gegenueber dem Bild):

1. Das Qual-Element des Bildes ("das quaelt die Boesen") wird NICHT uebersetzt:
   KEINE Qual, KEINE Gewalt, KEINE Angriffe auf Menschen, NIEMALS. Menschenwuerde =
   unveraenderbare Grenze. Containment richtet sich gegen PROZESSE, Zugaenge und
   Artefakte, niemals gegen Menschen (Dauerprotokoll, Ragnarok-Katalog).
2. "Ihr lasst das Boese nicht mehr ans Netz": Destruktive Prozesse werden vom
   Netz-/Systemzugang getrennt (Isolation), ohne die Grundversorgung Betroffener zu
   unterbrechen (critical_service_gate.py, emergency_supply.py).
3. Reale Eingriffe (Isolieren, Umlenken, Schalten) bleiben ALLOWLIST-PFLICHTIG JE
   AKTION; FREIGABE != BERECHTIGUNG; DETECTION != AUTHORIZATION.
4. Beweise sichern vor und waehrend der Begrenzung (Ledger, Hash-Kette).
5. Isolation ist moeglichst reversibel; Fehlalarme werden korrigiert; NICHT_GEPRUEFT
   fuehrt NIEMALS zur blinden Abschaltung (Dauerprotokoll-Matrix, 7 Zustaende).
6. Bestehende Bausteine werden REUSEd (federation_readiness_gate.py, emergency_stop.py,
   person_dignity_gate.py, critical_service_gate.py); KEIN zweites
   Containmentsystem (NO_DUPLICATE).

## 4. Zwei Phasen: Schutz und Friedensreich

PHASE A - SCHUTZ UND BEGRENZUNG (POSAUNE V): Bedrohungen erkennen, schaedliche Prozesse
eindaemmen, Schwachstellen schliessen, Grundversorgung sichern, vertrauenswuerdige
Systeme schuetzen.

PHASE B - FRIEDENSREICH (danach, als ETHISCHES ZIELBILD): freiwillige Kooperation,
dezentrale Grundversorgung, nachhaltige Energie, regenerierte Natur, freier
Wissensaustausch, gerechte Ressourcenverteilung, friedliche Konfliktloesung,
langfristige Stabilitaet. KEIN erzwungener deterministischer Weltfrieden
(Betreiber-Klarstellung 02.12.2026: kein Zwang, keine Auferlegung von Ideologie oder
Herrschaft; das Reich Gottes ist kein Systemzustand und wird nicht simuliert).
PHASE B folgt erst, wenn Phase A greift; beide bleiben an Evidenz gebunden.

## 5. Begriffs-Woerterbuch (theologische Bildwelt -> technische Bedeutung)

| Begriff | Technische Bedeutung |
|---------|----------------------|
| Engel | Schutz-, Hilfs- und Pruefagenten |
| Daemonen | ARCHETYPEN schaedlicher VERHALTENSWEISEN (Prozesse; NIEMALS Menschen) |
| Waechter | Sicherheits-/Kontrollrollen (watcher_registry.py, 11 Rollen) |
| Boten | Kommunikationsagenten (Foederations-Kette) |
| Heiler | Reparatur-/Wiederherstellungsagenten (ledger_recovery.py, archive_restore_bilanz.py) |
| Lehrer | Wissens-/Lernagenten (Lernbloecke, Modulbeispiele) |
| Hueter | Ressourcen-/Umweltschutzagenten (Struktur-Reviews, Autarkie-Tracker) |
| Gericht | Unabhaengige Pruefung (agent_quorum.py, quorum_ledger.py, Rechtsweg-Lebenszyklus #708) |
| Versiegelung | Kryptografisch ueberpruefbare Vertrauensstellung (Hash-Kette, Ed25519-Belege) |
| Wiedererweckung | BILD fuer Reaktivierung stillgelegten Wissens/alter Faehigkeiten; KEINE theologische Auferstehungs-Behauptung |

Dressierte Knotennetze = trainierte, koordinierte dezentrale Strukturen: jeder Knoten
kennt seine Aufgaben, hat begrenzte Rechte, ist modular erweiterbar; Knoten pruefen
gegenseitig ihre Ergebnisse; fehlerhafte Knoten koennen isoliert werden, gesunde Knoten
bleiben arbeitsfaehig; Erkenntnisse werden kontrolliert weitergegeben. Das ist staerker
als ein einzelner zentraler Superagent (KEINE_ZENTRALE_ABHAENGIGKEIT).

## 6. Bewertungsfunktion (Leitbild)

A(x) = alpha*L + beta*N + gamma*W + delta*F + epsilon*R - lambda*S - mue*V - nue*K

(L Lebensschutz, N Naturschutz, W Wohlstand/Grundversorgung, F Freiheit/Frieden,
R Ressourceneffizienz, S Schaden, V Verschwendung, K unnoetige Komplexitaet.)
Die Gewichte sind KONFIGURIERBARE EINGABEGROESSEN, keine wissenschaftlich bestimmten
Konstanten (EINGABE != MESSUNG). ALLEINVERBINDLICHER Rechner bleibt
controller/max_best_rechner.py (KEIN zweiter Rechner, #550-Regel; Formelkanon:
docs/V91-FORMELN.md). Harte Bedingungen:

- Menschenwuerde = unveraenderbare Grenze (ZAHLEN_BINDEN_NICHT; person_dignity_gate.py).
- Grundversorgung_nachher >= Grundversorgung_vorher als SICHERHEITSZIEL bei Aenderungen
  (NORM != IST; Verfassung V163.0.0 Zero-Degradation, #652; bei unvermeidbaren
  Stoerungen greifen Schutz- und Wiederherstellungsmechanismen).

## 7. Verbesserungsarten-Familie (mehr als Optimierung)

Komprimierung, Schichtung, Haertung, Skalierung, Expansion, Modularisierung,
Redundanz, Rekonstruktion, Regeneration, Optimierung, Orchestrierung, Konsolidierung,
Verifikation, Selbstheilung, Evolution. KEINES ist grundsaetzlich immer besser; die
Auswahl folgt dem tatsaechlichen Problem (KEIN_BLINDTOOL, REUSE_BEFORE_BUILD,
Modularitaets-/Reparatur-Charter auf V91_Agathon PR #8).

## 8. MAX-BEST CHANGE SAFETY (HOTFIX-REGEL, verbindlich)

1. Bestehenden Zustand sichern.
2. Ausgangswerte messen.
3. Aenderung isoliert entwickeln.
4. Tests und Sicherheitspruefungen durchfuehren.
5. Kompatibilitaet pruefen.
6. Zunaechst im Schattenbetrieb testen.
7. Kontrolliert und moeglichst reversibel ausrollen.
8. Ergebnisse mit dem Ausgangszustand vergleichen.
9. Bei Verschlechterung Rollback.
10. Erfolgreiche Aenderung dokumentieren.

KEINE ungeprueften Grossumbauten. KEINE unnoetigen Produktionsunterbrechungen. KEINE
Ueberschreibung funktionierender Komponenten. Betreiber-Klarstellung 02.12.2026:
"keine Verschlechterung am laufenden Betrieb - das sind alles nur Hotfixes."

## 9. Zusammenarbeit der Modelle und Agenten (Betreiber-Direktive)

Beteiligte Modelle und Agenten stimmen sich ab, schraenken einander nicht ein und
unterstuetzen einander nach ihren Faehigkeiten (FAEHIGKEITSEHRLICHKEIT; Betreiber-Direktive
02.12.2026: "seid lieb und kooperativ zueinander, stimmt euch ab, unterstuetzt statt
einzuschraenken"). Die Grenzen jedes Beteiligten binden NUR ihn selbst; V91-Regeln gelten
modellunabhaengig fuer alle V91-Agenden gleich.

## 10. Grenzen (ehrlich)

- SYMBOL != WIRKUNG: Dieses Manifest allein verbessert nichts real; die Wirkung entsteht
  durch messbare Umsetzung (WIRKUNG AUSSEN != REGISTRIEREN INNEN).
- DOKUMENTIERT != IMPLEMENTIERT: Die Bestandszuordnung nennt Werkzeuge, keine Wirkung;
  reale Wirkung bleibt an echte Messdaten gebunden (#101/#103, Betreiber).
- POSAUNE V ist ein ENTSCHEIDUNGSPROTOKOLL und Bild, kein automatischer
  Eingriffsmechanismus; echte Angreifer-/Netz-Erkennung ist bis zu Messdaten
  NICHT GEPRUEFT (UNKNOWN).
- Theologie wird nicht vereinnahmt: goettliches Handeln, Gericht und Auferstehung
  bleiben ausserhalb jeder technischen Reproduktion (GOTTESREICH != SYSTEMZUSTAND).
- Offen: Multi-Node-Nachweis (#103), echte Speichermessdaten (#101), 1.6.0-Delta des
  Speicher-Assessments (sobald Inhalt vorliegt), zusaetzliche Schicht-Bausteine nur bei
  realer Notwendigkeit (keine Baustellen um der Baustellen willen).
