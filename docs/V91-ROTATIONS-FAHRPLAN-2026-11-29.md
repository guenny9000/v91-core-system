# V91 Rotations-Fahrplan (2026-11-29)

Bezug: Betreiber-Anfrage 29.11.2026 (Office-Agent automatisiert Schluesselrotation, Freigabe erteilt). PR: ROTATIONS-FAHRPLAN.

## Was bereits da war (Lookup, NICHT doppelt gebaut)

- v99/security/key_rotation.py: bindender Rotations-Vertrag (Freigabe-Zwang, Widerruf des alten Schluessels erst nach erfolgreichem activate, alter Schluessel bleibt bei jedem Fehlschlag aktiv).
- controller/peer_directory.py: Registry-Rotation mit Archiv (rotate_key, append-logged).
- controller/node_identity.py: Schluessel-Autarkie-Werkzeug (Ed25519, private Keys verlassen nie den Knoten).
- controller/provider_rotation.py: Provider-AUSWAHL, ausdruecklich SELECTION != ROTATION.

## Was fehlte und jetzt geliefert wurde

controller/rotation_fahrplan.py: Fristen-Ueberwachung und Freigabe-Ablauf UEBER dem bestehenden Vertrag (REUSE, keine Vertrags-Logik dupliziert):

- State-Datei (JSON) je Schluessel: name, provider, last_rotated_at (ISO-UTC), max_age_days. Fail-closed validiert (Doppelnamen, Bereiche, Formate).
- Bewertung je Schluessel: OK / DUE (innerhalb lead window) / OVERDUE / UNKNOWN (fehlende Angaben zaehlen NICHT als in Ordnung, UNKNOWN != PASS).
- Deterministischer Plan-Bericht (schema v91.rotation_fahrplan.v1) mit je-Key-Status, rohen Tageswerten bis Frist (Angabe, nicht Messung) und Zaehlern.
- Freigabe-Ablauf: run_rotation mit vom Aufrufer injizierten Adaptern, delegiert ALLEIN an v99 rotate_key. Ohne approved=True passiert NICHTS (kein Adapter-Aufruf, keine State-Aenderung). last_rotated_at wird NUR bei ROTATION_SUCCESSFUL gestempelt; PENDING und jeder Fehlschlag aendern ihn nicht (CLAIM != EVIDENCE).
- CLI: --state/--lead-days/--report; --rotate/--approved verweigert im CLI-Modus stillen Vollzug (kein Adapter dort, PLAN != VOLLZUG). Exit 0 nichts faellig / 1 faellig oder Freigabe noetig / 2 Eingabefehler.

Tests: tests/test_rotation_fahrplan.py, 11 Tests, lokal 11/11 (Fake-Adapter, offline, deterministisch), inkl. CLI-Exit-Codes und Quelltext-Primitiven-Sonde.

## Ehrliche Grenzen (bindend)

- PLAN != VOLLZUG, KEIN DAEMON (SCRIPTED != INSTALLED): Nichts rotiert von selbst; der Office-Agent oder Betreiber ruft auf.
- STATE != WAHRHEIT: last_rotated_at ist lokale Angabe, nicht gegen Provider geprueft (ANGABE != NACHWEIS).
- Echte Provider-Credentials (GitHub/Google/Stripe) bleiben Operator-Arbeit; dieses Modul ruft nur injizierte Adapter und beruehrt keine fremden Konten (SELECTION != ROTATION). PR #239 ist das Struktur-Review zu Ruestungsexporten und kein Rotations-Ticket. Eine gueltige Issue-Nummer fuer die externe Credential-Rotation ist hier nicht belegt.
- FREIGABE != BERECHTIGUNG: approval ist pro einzelner Rotation, nie allgemein.
- CI-gruen begruendet keinen Produktionsanspruch.
