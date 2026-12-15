# V91 Block 23a – Integrationsprüfung und Härtungsplan

**Status:** AUDITFUND / UMSETZUNG AUSSTEHEND  
**Prüfbasis:** Kompetenzregister und Berufsfelder-Katalog auf `main` nach PR #829 und #830.  
**Änderungsumfang:** Nur diese Prüfdokumentation. Keine bestehende Funktion, kein Ledger und kein Status wird verändert.

## 1. Ergebnis in Kürze

Die drei Bausteine sind einzeln strukturiert und getestet. Zwischen Katalog, Kompetenzregister und tatsächlicher Gültigkeit einer Freigabe bestehen jedoch noch Integrationslücken. Deshalb gilt:

- Ein grüner Strukturtest belegt nicht, dass die Regeln über alle Module hinweg durchgesetzt werden.
- Ein Registerstatus `BELEGT` darf nicht als behördliche, berufliche oder gesetzliche Berechtigung ausgelegt werden.
- Die nachstehenden Punkte sind Härtungsbedarf, keine Behauptung eines bereits eingetretenen Schadens.

## 2. Befund A – Berufsfeldgrenze ist noch nicht durchgängig erzwungen

**Beobachtung**

Der Katalog (`controller/garten_berufsfelder.py`) führt je Feld `dorf_vermittelbar`, Verantwortungsstufe und Qualifikationsgrenze. Das Kompetenzregister (`controller/garten_kompetenzregister.py`) kann dagegen Module anmelden und nach Praxisnachweis plus Vier-Augen-Freigabe den Status `BELEGT` ausweisen, ohne eine verbindliche Berufsfeld-ID gegen diese Katalogentscheidung zu prüfen.

Damit kann die Katalogaussage „nicht im Dorf vermittelbar“ technisch von einem unabhängig angelegten Registermodul entkoppelt werden.

**Härtungsziel**

- Eine eindeutige Berufsfeld-ID muss beim Anlegen eines berufsfeldbezogenen Lernmoduls referenziert werden.
- Vor einer internen Lehr- oder Praxisfreigabe muss die Katalogregel geprüft werden.
- `dorf_vermittelbar = false` muss interne Ausbildung/Freigabe blockieren, darf aber die datierte Erfassung einer extern erworbenen Qualifikation nicht verhindern.
- Externe Qualifikation, interne Vermittlungsbefugnis und beobachtete praktische Kompetenz müssen getrennte Aussagen bleiben.
- Unbekannte oder nicht zuordenbare Berufsfelder bleiben `UNKNOWN` und dürfen nicht stillschweigend als zulässig gelten.

## 3. Befund B – Prüfrhythmus ist Metadatum, noch keine Ablaufprüfung

**Beobachtung**

Der Katalog leitet für Stufe 2 und 3 Prüfrhythmen von 24 bzw. 12 Monaten ab. Die Statusableitung im Kompetenzregister prüft derzeit, ob irgendwann ein Praxisnachweis und irgendwann eine Vier-Augen-Freigabe gespeichert wurden. Eine zeitliche Gültigkeit, ein Ablaufdatum, eine Rücknahme oder eine erneute Freigabe wird dort nicht ausgewertet.

Ein alter Nachweis plus eine alte Freigabe kann deshalb weiterhin `BELEGT` ergeben. Der Katalog-Prüfrhythmus allein verhindert das nicht.

**Härtungsziel**

- Gültigkeit aus dem Datum des jeweils maßgeblichen Nachweises und der geltenden Prüffrist ableiten.
- Überfällige Nachweise sichtbar als `ABGELAUFEN` oder `ERNEUTE_PRUEFUNG` markieren; niemals weiter stillschweigend `BELEGT` anzeigen.
- Rücknahme, Sperre, Interessenkonflikt und Wiederfreigabe als nachvollziehbare Ledger-Ereignisse abbilden.
- Ereignisreihenfolge beachten: eine spätere Sperre darf nicht durch einen älteren positiven Eintrag überstimmt werden.
- Prüffristen als lokale Richtwerte kennzeichnen und vor produktiver Nutzung fachlich/rechtlich validieren.

## 4. Befund C – Digest ist Pseudonymisierung, keine garantierte Anonymisierung

**Beobachtung**

Prüfernamen werden als gekürzter, deterministischer SHA-256-Digest gespeichert. Geschützte Meldungen werden als SHA-256-Digest des normalisierten Kurztextes gespeichert. Die Hashes enthalten keinen Klartext, sind aber nicht geheimnisgeschützt. Bei Namen und kurzen oder vorhersehbaren Meldungstexten sind Wörterbuch- oder Rateangriffe möglich. Gleiche Eingaben erzeugen außerdem gleiche Digests.

**Härtungsziel**

- Die Dokumentation darf diese Digests nicht als anonym oder nicht personenbezogen bezeichnen.
- Vor produktiver Nutzung Datenschutz-Folgen, Zweck, Zugriff, Aufbewahrung und Löschung prüfen.
- Wenn ein stabiler Identitätsvergleich wirklich erforderlich ist, eine geprüfte keyed-HMAC-Lösung mit geschütztem Schlüssel, Schlüsselrotation und klarer Zuständigkeit evaluieren.
- Wenn kein stabiler Vergleich nötig ist, zufällige, nicht aus Namen oder Meldungstexten abgeleitete Kennungen bevorzugen.
- Für Meldungen prüfen, ob überhaupt ein Inhaltsdigest gebraucht wird; häufig genügt eine zufällige Vorgangs-ID plus minimale Metadaten.
- Keine Klarnamen, Meldungstexte oder Schlüssel in Logs, Tests, Beispieldaten oder öffentlichen Artefakten ablegen.

## 5. Verbindliche Abnahmetests vor einer Implementierung

1. Ein als nicht dorfvermittelbar markiertes Berufsfeld kann nicht als internes Lernangebot freigegeben werden.
2. Eine externe Qualifikation kann dokumentiert werden, ohne daraus eine interne Ausbildungsbefugnis abzuleiten.
3. Ein überfälliger Nachweis führt nicht mehr zu einem gültigen Status `BELEGT`.
4. Eine spätere Sperre oder Rücknahme überstimmt ältere positive Ereignisse.
5. Eine erneute, gültige Prüfung kann den Status nachvollziehbar wiederherstellen.
6. Fehlende Berufsfeld-ID, fehlende Datumsangabe oder unbekannte Prüffrist führen zu `UNKNOWN`/Fail-Closed, nicht zu `PASS`.
7. Aus gespeicherten Digests darf keine Anonymisierung behauptet werden; die Tests dürfen keine echten Personen- oder Meldungsdaten enthalten.
8. Bestehende Ledger bleiben lesbar. Migrationen müssen rückwärtskompatibel, append-only und separat getestet sein.

## 6. Sichere Reihenfolge der Umsetzung

1. Zuerst Tests und Statusmodell für Ablauf, Sperre und Wiederfreigabe entwerfen.
2. Dann Berufsfeld-ID und Katalogentscheidung als verbindliche Schnittstelle integrieren.
3. Datenschutzkonzept für Identitäts- und Meldungsdigests festlegen, bevor ein Schlüssel- oder Identitätsmechanismus produktiv wird.
4. Bestehende Datensätze nur lesend inventarisieren; keine rückwirkende Aufwertung alter Einträge.
5. Jede Änderung separat auf einem Branch prüfen; Merge erst nach Diff-Review und vollständig grünen CI-Prüfungen.

## 7. Betriebsgrenze

Diese Prüfung ist eine Code- und Strukturprüfung. Sie belegt weder einen realen Ausbildungsbetrieb noch Personen, Qualifikationen, Messwerte, rechtliche Zulassungen oder die Wirksamkeit vor Ort.

**Leitsatz:** Kataloggrenze, Kompetenzstatus, zeitliche Gültigkeit und Datenschutz müssen gemeinsam durchgesetzt werden. Wenn eine dieser Prüfungen fehlt, bleibt die betreffende Aussage offen – `UNKNOWN != PASS`.
