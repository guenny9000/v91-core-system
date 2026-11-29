#!/usr/bin/env python3
"""
V91-SYSTEM-HEADER (AGATHON-SEALED v2.4)
---------------------------------------------------------------------
STATUS: ACTIVE | VERIFICATION: REQUIRED (CLAIM != EVIDENCE)
AXIOM: Schöpfung dient dem Erhalt, der Regeneration und der Zukunft.
---------------------------------------------------------------------
HARD_OFF-Entscheidungslauf: verbindet den Schaltentscheidungskern
(controller/hard_off_controller.py) mit (a) einem manipulations-
gesicherten Entscheidungs-Ledger (HashChainLedger aus controller/
ledger.py, REUSE, Verifikation beim Oeffnen fail-closed), (b) der
Autorisierungsschicht des Verbund-Vertrags (controller/verbund_
arbeitszyklus.py pruefe_steueraktion, REUSE, KEINE zweite Policy-
Wahrheit) und (c) einer 15-Minuten-Ueberschuss-Messreihe als
EINGABE (JSONL, v91.hard_off.series.v1).

Kette: MESSUNG (Eingabe) -> ENTSCHEIDUNG (Regelkreis) ->
AUTORISIERUNG (Verbund-Vertrag, NUR fuer SCHALT-Aktionen) ->
BEFEHL-VERBUCHUNG (Ledger-Record). Die AUSFUEHRUNG bleibt
ausserhalb dieses Moduls: kein Adapter, kein Netz, keine
Schalthardware; jeder Record traegt ausfuehrung =
NICHT_GEPRUEFT_KEIN_ADAPTER (ENTSCHEIDUNG != VOLLZUG,
SCRIPTED != INSTALLED).

Aktions-Map (Vertrag, offen dokumentiert):
- SCHALT_AUS -> ABSCHALTEN (Betreiber-Freigabe-Pflicht bleibt
  Vertragsregel: die Freigabe ist ein EINMALIGER Registry-Eintrag
  des Betreibers, NICHT je Lauf angefragt; FREIGABE != je-Aktion-
  Klick, aber FREIGABE != BERECHTIGUNG fuer andere Ziele).
- SCHALT_AN  -> NEUSTARTEN (Weckfall: Komponente wieder an).
KEINE/GESPERRT-Entscheidungen fragen KEINE Autorisierung an
(kein unnoetiger Registry-Kontakt).

Betreiber-Direktive 29.11.2026: jeder Beteiligte macht autark, was
er kann; Software-Ketten vollstaendig bauen und testen, OHNE auf
Betreiber-Angaben zu warten. Was diesem Modul fehlt, ist allein
die physische Schaltseite (Schnittstelle + Weckpfad), NICHT
irgendein Software-Rest.

Grenzen: SIMULATION != ECHTLAUF (Eingabedaten sind Messpunkte,
keine Einsparungs-Behauptung), LEDGER-ZEITSTEMPEL = MESSZEITPUNKT
(deterministisch, NICHT Wanduhr), Unlesbare Messpunkte werden als
GESPERRT-Record verbucht, NIEMALS uebersprungen (UNKNOWN = Stopp).
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any, Callable, Dict, List, Mapping, Optional, Sequence, Tuple

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from controller.hard_off_controller import (  # noqa: E402
    AKTION_GESPERRT,
    AKTION_KEINE,
    AKTION_SCHALT_AN,
    AKTION_SCHALT_AUS,
    HardOffConfigError,
    Regelkreis,
    SystemConfig,
)
from controller.ledger import HashChainLedger, verify_chain  # noqa: E402
from controller.verbund_arbeitszyklus import pruefe_steueraktion  # noqa: E402

SERIES_SCHEMA = "v91.hard_off.series.v1"
ENTSCHEIDUNG_SCHEMA = "v91.hard_off.entscheidung.v1"
AUSFUEHRUNG_STATUS = "NICHT_GEPRUEFT_KEIN_ADAPTER"
DEFAULT_PEER_ID = "v91-hard-off-runner"

AKTION_ZU_VERTRAG: Dict[str, str] = {
    AKTION_SCHALT_AUS: "ABSCHALTEN",
    AKTION_SCHALT_AN: "NEUSTARTEN",
}
ROLLBACK_TEXTE: Dict[str, str] = {
    AKTION_SCHALT_AUS: "Weckpfad vor Ort (RTC/Zaehlerimpuls) -> ON",
    AKTION_SCHALT_AN: "Regelwerk -> erneutes HARD_OFF (Min-ON/Netto-Pruefung)",
}

PFLCHT_FELDER: Tuple[Tuple[str, type], ...] = (
    ("minute", int),
    ("surplus_w", (int, float)),
    ("meter_verified", bool),
    ("wake_path_verified", bool),
    ("is_core_load", bool),
    ("timestamp", str),
)


class SeriesFehler(ValueError):
    """Fail-closed bei ungueltigem Messpunkt (KEIN Ueberspringen)."""


def parse_series_zeile(obj: Any, nr: int) -> Dict[str, Any]:
    """Einen Messpunkt validieren. Unbekannte/fehlerhafte Felder = Fehler."""
    if not isinstance(obj, Mapping):
        raise SeriesFehler(f"Zeile {nr}: kein JSON-Objekt")
    if obj.get("schema") != SERIES_SCHEMA:
        raise SeriesFehler(f"Zeile {nr}: schema != {SERIES_SCHEMA}")
    erlaubt = {"schema"} | {name for name, _ in PFLCHT_FELDER}
    unbekannt = sorted(set(obj) - erlaubt)
    if unbekannt:
        raise SeriesFehler(f"Zeile {nr}: unbekannte Felder {unbekannt}")
    punkt: Dict[str, Any] = {"schema": SERIES_SCHEMA}
    for name, typ in PFLCHT_FELDER:
        if name not in obj:
            raise SeriesFehler(f"Zeile {nr}: Feld {name} fehlt")
        wert = obj[name]
        if typ is int:
            if isinstance(wert, bool) or not isinstance(wert, int):
                raise SeriesFehler(f"Zeile {nr}: {name} muss int sein")
        elif typ is bool:
            if not isinstance(wert, bool):
                raise SeriesFehler(f"Zeile {nr}: {name} muss bool sein")
        elif not isinstance(wert, typ) or isinstance(wert, bool):
            raise SeriesFehler(f"Zeile {nr}: {name} hat falschen Typ")
        punkt[name] = wert
    return punkt


def default_autorisierer(
    registry: Optional[Mapping[str, Any]], peer_id: str, jetzt: float,
    policy_version: Optional[str] = None,
) -> Callable[[str, str], Dict[str, Any]]:
    """Autorisierungs-Funktion ueber den Verbund-Vertrag (REUSE).

    policy_version ist die ERWARTETE Version des Laufs. None = vom
    Registry-Eintrag uebernehmen (selbst-konsistent); ein echter
    Versionskonflikt wird nur mit expliziter Erwartung sichtbar
    (KATALOG != SELBSTVERGLEICH)."""

    if policy_version is None:
        policy_version = ""
        if isinstance(registry, Mapping):
            pv = registry.get("policy_version")
            if isinstance(pv, str):
                policy_version = pv

    def autorisiere(aktion_vertrag: str, ausloeser: str) -> Dict[str, Any]:
        return pruefe_steueraktion(
            registry if isinstance(registry, Mapping) else None,
            peer_id=peer_id,
            aktion=aktion_vertrag,
            policy_version=policy_version,
            ausloeser=ausloeser,
            wirkungsradius="lokal-eine-last",
            rollback=ROLLBACK_TEXTE.get(
                next((k for k, v in AKTION_ZU_VERTRAG.items()
                      if v == aktion_vertrag), ""), "Regelwerk"),
            jetzt=jetzt,
        )

    return autorisiere


def laufe_reihe(
    punkte: Sequence[Mapping[str, Any]],
    ledger: HashChainLedger,
    config: Optional[SystemConfig] = None,
    autorisierer: Optional[Callable[[str, str], Dict[str, Any]]] = None,
    peer_id: str = DEFAULT_PEER_ID,
    jetzt: float = 0.0,
) -> Dict[str, Any]:
    """Messreihe durch den Regelkreis, je Punkt EIN Ledger-Record.

    punkte: bereits geparste Messpunkte ODER Eintraege der Form
    {"fehler": "Zeile n: ..."} fuer unlesbare Zeilen (werden als
    GESPERRT-Record verbucht, nie uebersprungen).
    """
    if autorisierer is None:
        autorisierer = default_autorisierer(None, peer_id, jetzt)
    kreis = Regelkreis(config=config or SystemConfig())
    summary = {
        "punkte": 0,
        "schalt_entscheidungen": 0,
        "befehle_verbucht": 0,
        "befehle_gesperrt": 0,
        "messpunkte_unlesbar": 0,
    }
    for eintrag in punkte:
        summary["punkte"] += 1
        if "fehler" in eintrag:
            summary["messpunkte_unlesbar"] += 1
            res = {"minute": -1, "zustand": kreis.zustand, "aktion": AKTION_GESPERRT,
                   "grund": f"Messpunkt unlesbar: {eintrag['fehler']} (UNKNOWN = Stopp)",
                   "surplus_w": None, "vergangen_min": None}
            stamp = "UNKNOWN"
        else:
            stamp = eintrag["timestamp"]
            res = kreis.bewerte(
                eintrag["minute"], eintrag["surplus_w"],
                eintrag["meter_verified"], eintrag["wake_path_verified"],
                eintrag["is_core_load"],
            )
        autorisierung: Optional[Dict[str, Any]] = None
        befehl = "KEINE"
        if res["aktion"] in (AKTION_SCHALT_AUS, AKTION_SCHALT_AN):
            summary["schalt_entscheidungen"] += 1
            aktion_vertrag = AKTION_ZU_VERTRAG[res["aktion"]]
            ausloeser = (f"surplus_w={res['surplus_w']!r};minute={res['minute']};"
                         f"grund={res['grund']}")
            ent = autorisierer(aktion_vertrag, ausloeser)
            autorisierung = {
                "aktion_vertrag": aktion_vertrag,
                "erlaubt": bool(ent.get("erlaubt")),
                "grund": str(ent.get("grund", "")),
                "audit": str(ent.get("audit", "")),
            }
            if autorisierung["erlaubt"]:
                befehl = "VERBUCHT"
                summary["befehle_verbucht"] += 1
            else:
                befehl = "GESPERRT"
                summary["befehle_gesperrt"] += 1
        elif res["aktion"] == AKTION_GESPERRT:
            befehl = "GESPERRT"
        payload = {
            "schema": ENTSCHEIDUNG_SCHEMA,
            "minute": res["minute"],
            "timestamp": stamp,
            "zustand": res["zustand"],
            "aktion": res["aktion"],
            "grund": res["grund"],
            "surplus_w": res["surplus_w"],
            "vergangen_min": res["vergangen_min"],
            "autorisierung": autorisierung,
            "befehl": befehl,
            "ausfuehrung": AUSFUEHRUNG_STATUS,
        }
        ledger.append(payload, timestamp=stamp)
    return summary


def lade_punkte(series_path: Path) -> List[Dict[str, Any]]:
    punkte: List[Dict[str, Any]] = []
    with open(series_path, encoding="utf-8") as fh:
        for nr, zeile in enumerate(fh, start=1):
            if not zeile.strip():
                continue
            try:
                obj = json.loads(zeile)
                punkte.append(parse_series_zeile(obj, nr))
            except (SeriesFehler, json.JSONDecodeError) as exc:
                punkte.append({"fehler": str(exc)})
    return punkte


def lade_registry(pfad: Optional[Path]) -> Optional[Mapping[str, Any]]:
    if pfad is None:
        return None
    with open(pfad, encoding="utf-8") as fh:
        return json.load(fh)


def lade_config(pfad: Optional[Path]) -> SystemConfig:
    if pfad is None:
        return SystemConfig()
    with open(pfad, encoding="utf-8") as fh:
        raw = json.load(fh)
    return SystemConfig(**raw)


_FIXTURE_SERIES = [
    {"schema": SERIES_SCHEMA, "timestamp": "2026-11-29T12:00:00+00:00",
     "minute": 0, "surplus_w": 650.0, "meter_verified": True,
     "wake_path_verified": True, "is_core_load": False},
    {"schema": SERIES_SCHEMA, "timestamp": "2026-11-29T12:10:00+00:00",
     "minute": 10, "surplus_w": 450.0, "meter_verified": True,
     "wake_path_verified": True, "is_core_load": False},
    {"schema": SERIES_SCHEMA, "timestamp": "2026-11-29T12:20:00+00:00",
     "minute": 20, "surplus_w": 180.0, "meter_verified": True,
     "wake_path_verified": True, "is_core_load": False},
    {"schema": SERIES_SCHEMA, "timestamp": "2026-11-29T12:45:00+00:00",
     "minute": 45, "surplus_w": 620.0, "meter_verified": True,
     "wake_path_verified": True, "is_core_load": False},
    {"schema": SERIES_SCHEMA, "timestamp": "2026-11-29T13:00:00+00:00",
     "minute": 60, "surplus_w": 620.0, "meter_verified": True,
     "wake_path_verified": True, "is_core_load": False},
]
_FIXTURE_REGISTRY = {
    "policy_version": "hard-off-runner-fixture-1",
    "peers": {
        DEFAULT_PEER_ID: {
            "capabilities": ["ABSCHALTEN", "NEUSTARTEN"],
            "freigabe_betreiber": True,
            "gueltig_bis": 9999999999.0,
            "widerrufen": False,
        }
    },
}


def _selbstpruefung() -> int:
    import tempfile

    with tempfile.TemporaryDirectory() as tmp:
        ledger_pfad = Path(tmp) / "entscheidungen.jsonl"
        ledger = HashChainLedger(str(ledger_pfad))
        summary = laufe_reihe(
            _FIXTURE_SERIES, ledger,
            autorisierer=default_autorisierer(
                _FIXTURE_REGISTRY, DEFAULT_PEER_ID, jetzt=0.0),
        )
        report = verify_chain(str(ledger_pfad))
        for rec_line in ledger_pfad.read_text(encoding="utf-8").splitlines():
            rec = json.loads(rec_line)
            print(f"Min {rec['payload']['minute']:>3} | "
                  f"{rec['payload']['zustand']:8s} | "
                  f"{rec['payload']['befehl']:8s} | "
                  f"{rec['payload']['grund']}")
        ok = (summary["punkte"] == 5 and summary["schalt_entscheidungen"] == 2
              and summary["befehle_verbucht"] == 2
              and report["chain_valid"] is True
              and report["records_checked"] == 5)
        print(f"SELBSTPRUEFUNG: punkte={summary['punkte']} "
              f"schalt_entscheidungen={summary['schalt_entscheidungen']} "
              f"befehle_verbucht={summary['befehle_verbucht']} "
              f"chain_valid={report['chain_valid']}")
        print("ENTSCHEIDUNG != VOLLZUG: Befehle sind verbuchte Records, "
              "AUSFUEHRUNG bleibt NUR_BETREIBER-Adapter (NICHT_GEPRUEFT).")
        return 0 if ok else 1


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(
        description="HARD_OFF-Entscheidungslauf (Messreihe -> Regelkreis -> "
                    "Autorisierung -> Befehl-Ledger; ENTSCHEIDUNG != VOLLZUG)")
    parser.add_argument("--self-check", action="store_true")
    parser.add_argument("--series", type=Path)
    parser.add_argument("--ledger", type=Path)
    parser.add_argument("--registry", type=Path)
    parser.add_argument("--config", type=Path)
    parser.add_argument("--peer-id", default=DEFAULT_PEER_ID)
    parser.add_argument("--jetzt", type=float, default=0.0,
                        help="Autorisierungszeit (Epoch); Default 0.0 "
                             "nur fuer deterministische Reproduktionen")
    args = parser.parse_args(argv)
    if args.self_check:
        return _selbstpruefung()
    if not (args.series and args.ledger):
        parser.print_usage()
        return 2
    try:
        punkte = lade_punkte(args.series)
        registry = lade_registry(args.registry)
        config = lade_config(args.config)
    except (OSError, json.JSONDecodeError, SeriesFehler,
            HardOffConfigError, TypeError) as exc:
        print(f"INPUT_ERROR: {exc}", file=sys.stderr)
        return 3
    import time
    jetzt = args.jetzt if args.jetzt > 0.0 else time.time()
    ledger = HashChainLedger(str(args.ledger))
    summary = laufe_reihe(
        punkte, ledger, config=config,
        autorisierer=default_autorisierer(registry, args.peer_id, jetzt),
        peer_id=args.peer_id, jetzt=jetzt,
    )
    print(json.dumps(summary, sort_keys=True))
    return 0


if __name__ == "__main__":
    sys.exit(main())
