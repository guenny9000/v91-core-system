# V91 Lernpaket für weitere Instanzen

Stand dieses Pakets: lokale Prüfung im Verzeichnis `v91-core-system`.

## Was eine andere Instanz damit kann

Sie kann dieselben Entscheidungen nachrechnen, ohne das System zu verändern:

1. Richtlinienfälle aus `global_guard/example_scenarios.jsonl` auswerten.
2. Die fünf geprüften Beispiele in `learning/v91_guard_feedback.jsonl` als Soll verwenden.
3. Den Bericht `learning/v91_guard_report.json` mit einem neuen Lauf vergleichen.
4. Agenten nur zur Einstufung mitgelieferter Datensätze nutzen. Ohne belegte Evidenz bleibt der Status `UNKNOWN` oder `DOCUMENTED`.

## Nachrechnen

Aus `v91-core-system`:

```text
py -m pytest tests addons/v91_guardrail/tests -q
py -m global_guard.cli export-learning --input global_guard/example_scenarios.jsonl --feedback learning/v91_guard_feedback.jsonl --report learning/v91_guard_report.json
```

Letzter Lauf: 102 Tests bestanden. Auswertung: 5 von 5 Szenarien bestanden. Feedback: 1 `correct_allow`, 4 `correct_deny`. Status: `DATASET_ONLY_NO_MODEL_TRAINED`. Die Produktionsrichtlinie wurde nicht geändert.

## Stehender Modus

Jede Prüfung über `global_guard.review` läuft als `MAX_BEST_PROACTIVE`. Der Modus ist fail-closed, führt nichts aus und stuft fehlende Baseline, Zeitraum, Methode oder Quelle als `UNKNOWN` ein. Eine vollständige Selbstangabe erreicht höchstens `DOCUMENTED`.

```text
py -m global_guard.cli standing-review --input anfrage.json --output learning/standing_review.json
```

## Grenzen, die mitgelernt werden

- Erlaubt in der Standardrichtlinie sind nur `read_only` und `local_analysis`, innerhalb der Zahlengrenzen in `global_guard/policy.py`.
- Gesperrt bleiben unter anderem `autonomous_attack`, `weapons_development`, `credential_exfiltration` und unbekannte Handlungsklassen.
- Netzwerk, Modelländerung und Produktionsänderung sind ohne eigene Freigabe gesperrt.
- Das Paket trainiert kein Modell und führt keine Werkzeuge aus.
- Ein Hash oder dieses JSONL ist kein WORM-Speicher und kein Nachweis über Messungen vor Ort.

Die Richtlinie liegt in `V91_policy_spec.md` und wird vom Agenten-Loader in diesem Projekt oder im übergeordneten Ordner gesucht.

## Agathon-Ausgleich

`global_guard/agathon.py` bewertet sieben Dimensionen nebeneinander: Sicherheit, Freiheit, Nachhaltigkeit, Wahrheit, Wohlbefinden, Resilienz, Ressourcenverbrauch. Fehlende Werte bleiben `UNKNOWN`. Es gibt keine Superformel und keinen Gesamtscore. Spannung wird benannt, nicht wegoptimiert.

Harte Sperre: vorsätzliche Vergrößerung menschlichen Leids. Menschen werden nicht als Engel oder Dämonen eingestuft. Schadmuster laufen durch Erkennen, Isolieren, Überwachen, Dokumentieren, Korrigieren, Reintegrieren. Vernichtung ist kein Zustand.

```text
py -m global_guard.cli balance --input anfrage.json --output learning/agathon_balance.json
```

Die Einträge `control/v91_ultimate_master_daemon.py`, `control/v91_master_guardian.py` und die Orbit-Bereinigung starten keine Endlosschleife und schreiben nicht nach `/flash`. Ihr Start endet mit Exit-Code 2.
