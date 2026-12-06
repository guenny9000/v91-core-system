# V91-AGATHON-AXIOM & SYSTEM-HEADER RICHTLINIE

Jede neu erstellte Python‑Datei im Verzeichnis `controller/` (bzw. im gesamten Repository) muss mit dem folgenden verbindlichen System‑Header (Docstring) beginnen, **vor allen Imports**.

```python
"""
V91-SYSTEM-HEADER (AGATHON-SEALED v2.4)
---------------------------------------------------------------------
STATUS: ACTIVE | VERIFICATION: REQUIRED (CLAIM != EVIDENCE)
AXIOM: Schöpfung dient dem Erhalt, der Regeneration und der Zukunft.
---------------------------------------------------------------------
"""
```

Danach folgt optional das **AGATHON‑Apple‑Axiom** als Kommentar‑Block:

```python
# =====================================================================
# V91-AGATHON-AXIOM: DAS PRINZIP DES LEBENDEN KREISLAUFS (DER APFEL)
# "Leben erhält sich nicht durch Verbrauch, sondern durch Weitergabe 
# und Erneuerung. Ein gutes System erkennt man nicht daran, wie mächtig 
# es heute ist, sondern daran, welche Welt es morgen hinterlässt."
# =====================================================================
```

## Grundsätze für alle Module
* **CLAIM != EVIDENCE** – Keine Funktion behauptet Erfolg ohne messbare Prüfung.
* **Fail‑Closed** – Bei fehlenden Daten oder ungültigen Signaturen bricht das Modul sicher ab (State `UNKNOWN` oder `ERROR`).
* **Lebenserhalt & Nachhaltigkeit** – Code dient Transparenz, Ressourcenschonung und Sicherheit.

---

*Dieses Dokument ist die verbindliche Referenz für alle CI‑Checks und für jedes neue Modul.*