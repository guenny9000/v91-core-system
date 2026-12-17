# V91 Digest-Datenschutzkonzept (Kompetenzregister, Befund C aus PR #831)

**Status:** verbindliches Konzept [DESIGN]  
**Betroffene Module:** controller/garten_kompetenzregister.py  
**Datum:** 17.12.2026

## Zweck

Dieses Dokument beantwortet Befund C aus PR #831: deterministische
SHA-256-Digests sind Pseudonymisierung, keine garantierte Anonymisierung.
Es beschreibt ehrlich, was das Register speichert, was ein Digest leistet
und was er nicht leistet.

## Was gespeichert wird

- Keine Klartextnamen, keine Kontaktwege, keine Adressen.
- Prueferinnen/Pruefer: nur `pruefer_digest` (16 Hex-Zeichen, SHA-256 des
  normalisierten Namens, gekuerzt).
- Geschuetzte Meldungen: nur `thema` und `fassung_digest` (SHA-256 der
  normalisierten Kurzfassung), `klartext_gespeichert=False`.
- Alles in der pruefbaren Hash-Kette des Registers (Manipulationsschutz).

## Was ein Digest NICHT leistet (Ehrlichkeitsgrenzen)

- PSEUDONYMISIERUNG != ANONYMISIERUNG: ein deterministischer Digest ohne
  Schluessel kann durchprobiert werden. Fuer kleine Namensuniversen
  (Dorf, Kursgruppe) ist Re-Identifizierung mit vertretbarem Aufwand
  moeglich (Rainbow-Tabellen, Woerterbuchangriffe).
- Die fruehere Formulierung "DIGEST != PERSONENBEZUG" war zu stark und
  ist korrigiert: ein personenbezogener Digest bleibt personenbezogene
  Information, solange Re-Identifizierung mit vernuenftigen Mitteln
  moeglich ist.
- Die Kuerzung auf 16 Hex-Zeichen erhoeht die Kollisionswahrscheinlichkeit
  und verringert nicht die Re-Identifizierbarkeit bei bekannten Namen.
- HASH != GEHEIMNIS: Schuetzwuerdig ist das Register nur so lange, wie
  niemand die Zuordnung Digest->Name ausserhalb fuehrt.

## Konsequenzen fuer den Betrieb (NUR BETREIBER-Entscheidungen)

1. Datenminimierung bleibt Pflicht: nur Digests speichern, keine
   Klartext-Rueckschluesse in Notizen, Tickets oder Foren.
2. Wer echte Anonymisierung braucht, benoetigt ein anderes Verfahren
   (z. B. Schlusseldigest/Pepper ausserhalb des Repos). Ein Pepper wuerde
   alle bisherigen Digests ungueltig machen und ist eine
   Betreiber-Entscheidung inkl. Migrationskonzept; dieses Repo fuehrt
   KEINE Schluessel (KEINE GEHEIMNISSE IM REPO, fail-closed).
3. Loeschbarkeit: Digest-Zeilen sind als personenbezogen zu behandeln;
   ein Loeschkonzept (Bereinigung des Registers) ist ein separater,
   noch offener Betreiber-Punkt.
4. Zugriff: das Register ist lokal zu betreiben; keine Weitergabe der
   Digestzeilen an Dritte ohne Betreiber-Freigabe.

## Verriegelung im Code

- Modul-Docstring nennt die Grenze (PSEUDONYMISIERUNG != ANONYMISIERUNG).
- `pseudonym()`-Docstring nennt die Grenze.
- Der Vier-Augen-Hinweis lautet korrigiert:
  "DIGEST != ANONYMISIERUNG (NUR PSEUDONYMISIERUNG)".
- Tests in tests/test_digest_datenschutz.py pinnen alle Aussagen dieses
  Dokuments gegen den echten Modulkern (KEIN Mock).

## Grenzen dieses Konzepts

DOKUMENTIERT != IMPLEMENTIERT != GETESTET != PRODUKTIV: das Konzept
beschreibt den Ist-Zustand des Moduls und die Pflichten des Betreibers.
Es gewaehrt keine Rechtssicherheit und ersetzt keine
datenschutzrechtliche Pruefung durch eine fachkundige Person.
