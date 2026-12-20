"""
Append-only Ledger mit SHA-256-Hash-Kette (JSONL).

Jeder Eintrag enthält den SHA-256 des vorherigen Eintrags. Wird ein früherer
Eintrag verändert, gelöscht oder umsortiert, bricht die Kette bei der Prüfung ab.

Hinweis: Die Hash-Kette beweist nur Unveränderlichkeit gegen nachträgliche
Änderungen. Wer den ganzen Zeilensatz neu schreibt, erzeugt eine gültige neue
Kette. Echte Herkunft braucht zusätzlich Signaturen (siehe signed_heartbeat.py)
und eine externe Spiegelung der letzten Hash-Werte.
"""

import hashlib
import json
import os
from datetime import datetime, timezone

GENESIS_HASH = "0" * 64


def _hash_zeile(zeile_ohne_hash: dict) -> str:
    """SHA-256 über die kanonische Form des Eintrags (ohne das Feld 'hash')."""
    kanonisch = json.dumps(zeile_ohne_hash, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return hashlib.sha256(kanonisch.encode("utf-8")).hexdigest()


class Ledger:
    def __init__(self, pfad="ledger.jsonl"):
        self.pfad = pfad

    def _eintraege(self) -> list[dict]:
        if not os.path.exists(self.pfad):
            return []
        eintraege = []
        with open(self.pfad, "r", encoding="utf-8") as f:
            for nr, zeile in enumerate(f, start=1):
                zeile = zeile.strip()
                if not zeile:
                    continue
                try:
                    eintraege.append(json.loads(zeile))
                except json.JSONDecodeError as e:
                    raise ValueError(f"Ledger-Zeile {nr} ist kein gültiges JSON: {e}") from e
        return eintraege

    def anhaengen(self, typ: str, daten: dict) -> dict:
        """Hängt einen neuen Eintrag an. Vorher wird die bestehende Kette geprüft."""
        ok, meldung = self.pruefen()
        if not ok:
            raise RuntimeError(f"Anhängen abgebrochen, Kette ist defekt: {meldung}")

        eintraege = self._eintraege()
        vorher = eintraege[-1]["hash"] if eintraege else GENESIS_HASH

        basis = {
            "index": len(eintraege),
            "zeitstempel": datetime.now(timezone.utc).isoformat(),
            "typ": str(typ).strip(),
            "daten": daten,
            "vorher_hash": vorher,
        }
        basis["hash"] = _hash_zeile({k: v for k, v in basis.items() if k != "hash"})

        with open(self.pfad, "a", encoding="utf-8") as f:
            f.write(json.dumps(basis, sort_keys=True, ensure_ascii=False) + "\n")
        return basis

    def pruefen(self) -> tuple[bool, str]:
        """Prüft Index-Folge, Verkettung und Hash jedes Eintrags."""
        try:
            eintraege = self._eintraege()
        except ValueError as e:
            return False, str(e)

        erwartet_vorher = GENESIS_HASH
        for i, e in enumerate(eintraege):
            if e.get("index") != i:
                return False, f"Eintrag {i}: Index stimmt nicht (gefunden {e.get('index')})."
            if e.get("vorher_hash") != erwartet_vorher:
                return False, f"Eintrag {i}: Verkettung gebrochen (vorher_hash passt nicht)."
            berechnet = _hash_zeile({k: v for k, v in e.items() if k != "hash"})
            if berechnet != e.get("hash"):
                return False, f"Eintrag {i}: Inhalt wurde verändert (Hash stimmt nicht)."
            erwartet_vorher = e["hash"]

        return True, f"Kette intakt: {len(eintraege)} Einträge."

    def letzter_hash(self) -> str:
        """Kopf der Kette – diesen Wert extern spiegeln (z. B. in einer Notiz oder Mail)."""
        eintraege = self._eintraege()
        return eintraege[-1]["hash"] if eintraege else GENESIS_HASH


if __name__ == "__main__":
    import tempfile

    with tempfile.TemporaryDirectory() as tmp:
        pfad = os.path.join(tmp, "test_ledger.jsonl")
        l = Ledger(pfad)
        l.anhaengen("messung", {"knoten_id": "VB-Alsfeld-01", "messwert": 142.5, "einheit": "kwh"})
        l.anhaengen("freigabe", {"durch": "Operator", "aktion": "Test"})
        print("1. Unverändert:      ", l.pruefen())

        with open(pfad, "r", encoding="utf-8") as f:
            zeilen = f.readlines()
        zeilen[0] = zeilen[0].replace("142.5", "1.0")
        with open(pfad, "w", encoding="utf-8") as f:
            f.writelines(zeilen)
        print("2. Manipuliert:      ", l.pruefen())
