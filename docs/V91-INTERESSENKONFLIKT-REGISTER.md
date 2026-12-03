# Interessenkonflikt-Register (Betrieb und Grenzen)

Status: SCRIPTED (Modul + Tests auf main), NICHT INSTALLED.
Basis: Issue #276 Punkt 4 (Abuse and influence transparency),
Betreiber-Prioritaet Weltlage/Lobbyismus vom 02.12.2026.

## Zweck

Maschinenpruefbare, sachliche Dokumentation von Interessenkonflikten,
Mandaten, Beteiligungen und Auftragsbeziehungen aus OEFFENTLICHEN
Quellen. Das Register beschreibt, es bewertet nicht und verurteilt
niemals (BESCHREIBUNG != ANKLAGE).

## Vertrag (fail-closed)

- Jeder Eintrag braucht akteur, rollen (>= 1 aus der festen Liste),
  beschreibung, quelle_url (http/https), quelle_titel, quelle_datum
  (ISO-8601). Fehlt etwas: InteressenkonfliktError, kein Ersatz.
- pruefstatus nur BELEGT_FREMDQUELLE oder NICHT_GEPRUEFT.
  BELEGT_FREMDQUELLE ist NIE ein Schuldspruch: FREMDQUELLE !=
  EIGENE MESSUNG, BELEG != BEWERTUNG.
- Anklagende Wortwahl wird abgelehnt, nicht bereinigt
  (KEINE_STUMME_KORREKTUR).
- KEINE Score, KEIN Urteil, KEINE automatische Massnahme
  (REGISTER != STRAFVERFOLGUNG, REGISTRIERT != GEPRUEFT_GEHALTEN).
- Duplikate (akteur + quelle_url) werden abgelehnt
  (NO_DUPLICATE_SYSTEMS).

## Betrieb (bleibt Betreiber)

- `python3 controller/interessenkonflikt_register.py --self-check`
  (SYNTHETIC_TEST_DATA, Exit 0 nur bei Formkontraktion).
- Eintraege: eigene JSON-Datei je Anwendungsfall; das Register selbst
  ist nur lesend und verfolgt nichts, ruft kein Netz, startet nichts.
- Echte Eintraege entstehen nur aus oeffentlichen Quellen, mit Datum
  und Titel; unaufgearbeitete Behauptungen bleiben NICHT_GEPRUEFT.

## REUSE (kein Zweitbewertungssystem)

- structure_review.py bleibt Validator fuer Struktur-Lagebilder.
- gemeinwohl_check.py bleibt Bewertungswerk.
- Dieses Register ist NUR die Konflikt-Dokumentationsschicht.

## Grenzen

DOKUMENTIERT != IMPLEMENTIERT, DOKUMENTIERT != BEWIESEN,
WIRKUNG AUSSEN != REGISTRIEREN INNEN. Konsequenzen aus Eintraegen
bleiben Betreiber-/Gesellschaftsentscheide; reale Eingriffe bleiben
allowlist-pflichtig je Aktion.
