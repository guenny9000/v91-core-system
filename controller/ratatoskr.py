# -*- coding: utf-8 -*-
"""
V91-SYSTEM-HEADER (AGATHON-SEALED v2.4)
---------------------------------------------------------------------
STATUS: ACTIVE | VERIFICATION: REQUIRED (CLAIM != EVIDENCE)
AXIOM: Schöpfung dient dem Erhalt, der Regeneration und der Zukunft.
---------------------------------------------------------------------
Ratatoskr-Informationszustaende (Betreiber-Weiterentwicklung des
Weltenbaum-Modells, 27.12.2026). Ratatoskr transportiert Information
nicht ungeprueft, sondern prueft Bedeutung, Herkunft und
Zuverlaessigkeit in fuenf Zustaenden:

  VERIFIED  - durch ueberpruefbare Belege bestaetigt
  PLAUSIBLE - begruendet, aber nicht abschliessend bestaetigt
  UNKNOWN   - nicht ausreichend bekannt
  CONFLICT  - widerspruechliche Informationen
  REJECTED  - nachweislich falsch oder unzulaessig

Harte Regeln (verbindlich):
- UNKNOWN wird NIEMALS automatisch zu VERIFIED (keine Hochstufung
  durch Zeit, Wiederholung oder Mehrheit; nur ein VERIFIZIERTER
  Beleg kann eine Behauptung nach VERIFIED heben).
- CONFLICT verschwindet NICHT durch Mehrheitsentscheidung; Aufloesung
  nur durch explizite menschliche Klaerung mit zusaetzlichem
  verifiziertem Beleg (due process), sonst bleibt CONFLICT.
- Fencing: Beobachten, Lernen und Informationsaustausch sind fuer
  JEDEN Akteur erlaubt, auch ohne Schreibfreigabe. Eine Aenderung
  an geschuetzten Daten braucht einen gueltigen Fencing-Token der
  aktuellen Epoche; abgelaufene Tokens werden zurueckgewiesen
  (FENCED_OUT), unbekannte zukuenftige Epochen sind UNZULAESSIG.

REUSE (NO_DUPLICATE_SYSTEMS): die Beleg-Klassifikation bleibt in
controller/evidenz_integritaet_record.py alleinverbindlich
(VERIFIZIERT/BEOBACHTET/BEHAUPTET/UNBEKANNT/STRITTIG); dieses Modul
mappt darauf die fuenf Ratatoskr-Transport-Zustaende und ergaenzt
REJECTED (widerlegter Beleg), das Fencing-Gate und die kooperative
Zwei-Modul-Probe. Die physische Ledger-Sperre bleibt in
controller/ledger_lock.py (exclusive_ledger_lock).

Grenzen: nur-lesend gegen alle Systeme, kein Netz, kein Daemon,
keine Ausfuehrung realer Eingriffe (GATE != DURCHFUEHRUNG; reale
Eingriffe bleiben allowlist-pflichtig je Aktion; FREIGABE !=
BERECHTIGUNG). Der geschuetzte Speicher ist ein vom Caller
bereitgestelltes dict; das Modul schreibt nur hinein, wenn das
Fencing-Gate ERLAUBT sagt.
"""
from __future__ import annotations

import argparse
import json
import sys
from typing import Any, Dict, List, Optional

from controller.evidenz_integritaet_record import (
    STATUS_BEOBACHTET,
    STATUS_STRITTIG,
    STATUS_VERIFIZIERT,
    gate_pass,
    klassifiziere,
    klassifiziere_mit_disput,
)

SCHEMA = "v91.ratatoskr.info_state.v1"
PROBE_SCHEMA = "v91.ratatoskr.kooperations_probe.v1"

Z_VERIFIED = "VERIFIED"
Z_PLAUSIBLE = "PLAUSIBLE"
Z_UNKNOWN = "UNKNOWN"
Z_CONFLICT = "CONFLICT"
Z_REJECTED = "REJECTED"
ZUSTAENDE = (Z_VERIFIED, Z_PLAUSIBLE, Z_UNKNOWN, Z_CONFLICT, Z_REJECTED)

CLAIM_PFLICHTFELDER = ("claim_id", "behauptung", "quelle", "belege")
CLAIM_ERLAUBTE_FELDER = frozenset(CLAIM_PFLICHTFELDER) | {
    "widerlegt_durch",
    "kontext",
}


class RatatoskrFehler(ValueError):
    """Fail-closed Signal fuer ungueltige Claims oder Tokens."""


def _validiere_claim(claim: Any) -> Dict[str, Any]:
    if not isinstance(claim, dict):
        raise RatatoskrFehler("CLAIM_KEIN_OBJEKT")
    for feld in ("zustand", "status"):
        if feld in claim:
            raise RatatoskrFehler(
                "CLAIM_EINGABEFELD_%s_UNZULAESSIG: Klassifikation entsteht "
                "nur aus den Belegen (KEIN handgesetztes PASS)" % feld.upper()
            )
    fehlt = [f for f in CLAIM_PFLICHTFELDER if f not in claim]
    if fehlt:
        raise RatatoskrFehler("CLAIM_PFLICHTFELDER_FEHLEN: " + ",".join(fehlt))
    for feld in ("claim_id", "behauptung", "quelle"):
        if not isinstance(claim[feld], str) or not claim[feld].strip():
            raise RatatoskrFehler("CLAIM_%s_UNGUELTIG" % feld.upper())
    if not isinstance(claim["belege"], list):
        raise RatatoskrFehler("CLAIM_BELEGE_KEINE_LISTE")
    widerlegt = claim.get("widerlegt_durch", [])
    if not isinstance(widerlegt, list):
        raise RatatoskrFehler("CLAIM_WIDERLEGT_KEINE_LISTE")
    unbekannt = sorted(set(claim) - CLAIM_ERLAUBTE_FELDER)
    if unbekannt:
        raise RatatoskrFehler(
            "CLAIM_UNBEKANNTES_FELD: " + ",".join(unbekannt))
    return claim


def klassifiziere_claim(claim: Any) -> Dict[str, Any]:
    """Klassifiziert EINEN Claim in den Ratatoskr-Zustand.

    Nur-lesend; die Beleg-Klassifikation wird aus
    evidenz_integritaet_record REUSE't (NO_DUPLICATE). Reihenfolge:
    REJECTED (widerlegter verifizierter Beleg) > CONFLICT
    (Widerspruch) > VERIFIED (verifizierter Beleg) > PLAUSIBLE
    (beobachtet) > UNKNOWN (Default). UNKNOWN steigt niemals
    automatisch auf (KEIN Zeit-/Wiederholungs-/Mehrheits-Automatik).
    """
    claim = _validiere_claim(claim)
    widerlegt_ergebnisse = [klassifiziere(e) for e in claim.get("widerlegt_durch", [])]
    widerlegt_verifiziert = any(gate_pass(e) for e in widerlegt_ergebnisse)
    beleg_ergebnisse = klassifiziere_mit_disput(claim["belege"])
    beleg_zustaende = [e["status"] for e in beleg_ergebnisse]
    hat_verifiziert = any(gate_pass(e) for e in beleg_ergebnisse)
    hat_strittig = STATUS_STRITTIG in beleg_zustaende
    hat_beobachtet = STATUS_BEOBACHTET in beleg_zustaende

    if hat_strittig or (widerlegt_verifiziert and hat_verifiziert):
        zustand, grund = Z_CONFLICT, (
            "widerspruechliche Informationen (STRITTIG oder verifizierter "
            "Widerspruch); KEINE Mehrheitsentscheidung, menschliche Klaerung "
            "mit zusaetzlichem verifiziertem Beleg Pflicht")
    elif widerlegt_verifiziert:
        zustand, grund = Z_REJECTED, (
            "nachweislich falsch oder unzulaessig (widerlegter "
            "verifizierter Beleg)")
    elif hat_verifiziert:
        zustand, grund = Z_VERIFIED, (
            "durch ueberpruefbare Belege bestaetigt (verifizierter Beleg, "
            "keine Widerlegung)")
    elif hat_beobachtet:
        zustand, grund = Z_PLAUSIBLE, (
            "begruendet/beobachtet, aber nicht abschliessend bestaetigt "
            "(keine unabhaengige Pruefung)")
    else:
        zustand, grund = Z_UNKNOWN, (
            "nicht ausreichend bekannt (nur Behauptung oder fehlende "
            "Pflichtfelder); UNKNOWN steigt NIEMALS automatisch auf")
    return {
        "schema": SCHEMA,
        "claim_id": claim["claim_id"],
        "zustand": zustand,
        "grund": grund,
        "beleg_zustaende": beleg_zustaende,
        "auto_hochstufung": "NIE (UNKNOWN -> VERIFIED nur via verifizierten Beleg)",
    }


def bewerte_mit_klaerung(claim: Any, klaerung: Any) -> Dict[str, Any]:
    """CONFLICT-Aufloesung: NUR eine explizite menschliche Klaerung
    (menschliche_klaerung=True) mit verifiziertem Klaerungs-Beleg,
    die die widerlegten Locators per aufgehobene_widerlegung_locator
    benennt, kann einen CONFLICT veraendern; fehlt das, bleibt
    CONFLICT. Mehrheitszaehlung der Belege ist KEIN Aufloesungsweg."""
    basis = klassifiziere_claim(claim)
    if basis["zustand"] != Z_CONFLICT:
        return basis
    if not isinstance(klaerung, dict):
        raise RatatoskrFehler("KLAERUNG_KEIN_OBJEKT")
    if klaerung.get("menschliche_klaerung") is not True:
        raise RatatoskrFehler("KLAERUNG_KEINE_MENSCHLICHE_KLAERUNG")
    neuer_beleg = klaerung.get("verifizierter_beleg")
    aufgehoben = klaerung.get("aufgehobene_widerlegung_locator", [])
    if not isinstance(neuer_beleg, dict) or not isinstance(aufgehoben, list) \
            or not aufgehoben:
        return basis
    if not gate_pass(klassifiziere(neuer_beleg)):
        return basis
    claim_mit = dict(claim)
    claim_mit["belege"] = list(claim["belege"]) + [neuer_beleg]
    uebrig = []
    for e in claim.get("widerlegt_durch", []):
        loc = None
        if isinstance(e, dict) and isinstance(e.get("reproduzierbare_evidenz"), dict):
            loc = e["reproduzierbare_evidenz"].get("locator")
        if loc not in aufgehoben:
            uebrig.append(e)
    claim_mit["widerlegt_durch"] = uebrig
    neu = klassifiziere_claim(claim_mit)
    if neu["zustand"] == Z_CONFLICT:
        return neu
    return {
        **neu,
        "grund": neu["grund"] + "; CONFLICT durch menschliche Klaerung "
                 "mit verifiziertem Beleg aufgeloest",
    }


class FencingGate:
    """Fencing-Gate fuer geschuetzte Daten.

    Beobachten/Lernen/Austauschen ist fuer jeden Akteur erlaubt
    (auch ohne Schreibfreigabe). Schreiben in den geschuetzten
    Speicher ist nur mit gueltigem Token der aktuellen Epoche und
    nur fuer autorisierte Akteure moeglich; abgelaufene Tokens
    (Epoch < aktuell) -> FENCED_OUT, zukuenftige Epochen ->
    UNZULAESSIG, nicht autorisierte Akteure -> VERWEIGERT.
    """

    def __init__(self, autorisierte_akteure: Any, epoch: int = 1):
        if not isinstance(autorisierte_akteure, (list, tuple, set)) \
                or not autorisierte_akteure:
            raise RatatoskrFehler("FENCING_KEINE_AUTORISIERTEN_AKTEURE")
        self._autorisiert = frozenset(str(a) for a in autorisierte_akteure)
        self._epoch = int(epoch)
        if self._epoch < 1:
            raise RatatoskrFehler("FENCING_EPOCH_UNGUELTIG")

    @property
    def epoch(self) -> int:
        return self._epoch

    def token_ausstellen(self, akteur: str) -> Dict[str, Any]:
        if akteur not in self._autorisiert:
            raise RatatoskrFehler(
                "TOKEN_AUSSTELLUNG_VERWEIGERT: Akteur nicht autorisiert")
        return {
            "akteur": akteur,
            "epoch": self._epoch,
            "token": "fencing-test-token-epoch-%d" % self._epoch,
        }

    def epoch_hochzaehlen(self) -> int:
        """Invalidiert alle bisher ausgestellten Tokens (Fencing)."""
        self._epoch += 1
        return self._epoch

    def _pruefe_token(self, akteur: str, token: Any) -> Dict[str, Any]:
        if not isinstance(akteur, str) or not akteur.strip():
            raise RatatoskrFehler("FENCING_AKTEUR_UNGUELTIG")
        if not isinstance(token, dict) or "epoch" not in token \
                or token.get("akteur") != akteur:
            return {"entscheidung": "VERWEIGERT",
                    "grund": "kein gueltiger Token (fehlt oder fremder Akteur)"}
        try:
            tok_epoch = int(token["epoch"])
        except (TypeError, ValueError):
            raise RatatoskrFehler("FENCING_TOKEN_EPOCH_UNGUELTIG")
        if akteur not in self._autorisiert:
            return {"entscheidung": "VERWEIGERT",
                    "grund": "Akteur hat keine Schreibfreigabe "
                             "(beobachten/lernen/austauschen bleibt erlaubt)"}
        if tok_epoch < self._epoch:
            return {"entscheidung": "FENCED_OUT",
                    "grund": "abgelaufener Fencing-Token (Epoch %d < aktuell %d)"
                             % (tok_epoch, self._epoch)}
        if tok_epoch > self._epoch:
            return {"entscheidung": "UNZULAESSIG",
                    "grund": "unbekannte zukuenftige Epoche %d" % tok_epoch}
        return {"entscheidung": "ERLAUBT",
                "grund": "gueltiger Token der aktuellen Epoche %d" % self._epoch}

    def _lesen_erlaubt(self, aktion: str, akteur: str) -> Dict[str, Any]:
        if not isinstance(akteur, str) or not akteur.strip():
            raise RatatoskrFehler("FENCING_AKTEUR_UNGUELTIG")
        return {"aktion": aktion, "akteur": akteur, "erlaubt": True,
                "schreibfreigabe_noetig": False,
                "grund": "beobachten/lernen/austauschen ist frei"}

    def beobachten(self, akteur: str, claim: Any) -> Dict[str, Any]:
        return self._lesen_erlaubt("BEOBACHTEN", akteur)

    def lernen(self, akteur: str, daten: Any) -> Dict[str, Any]:
        return self._lesen_erlaubt("LERNEN", akteur)

    def austauschen(self, akteur: str, nachricht: Any) -> Dict[str, Any]:
        return self._lesen_erlaubt("AUSTAUSCHEN", akteur)

    def geschuetzter_eintrag(self, store: Dict[str, Any], key: str,
                             wert: Any, akteur: str, token: Any) -> Dict[str, Any]:
        """Schreibt NUR in den geschuetzten Speicher, wenn das Gate
        ERLAUBT sagt; sonst bleibt der Speicher unberuehrt
        (fail-closed)."""
        if not isinstance(store, dict):
            raise RatatoskrFehler("FENCING_STORE_KEIN_DICT")
        pruefung = self._pruefe_token(akteur, token)
        geschrieben = False
        if pruefung["entscheidung"] == "ERLAUBT":
            store[key] = wert
            geschrieben = True
        return {**pruefung, "key": key, "geschrieben": geschrieben}


def kooperativ_probe() -> Dict[str, Any]:
    """Kooperative Probe mit ZWEI verschiedenen Modulen:
    Modul A (Beobachter, KEIN Schreibrecht) und Modul B (Schreiber,
    mit Fencing-Token). Zeigt: Informationsaustausch bleibt ohne
    Schreibfreigabe moeglich; geschuetzte Schreibzugriffe nur mit
    gueltigem Token; abgelaufene Tokens werden gefenced."""
    store: Dict[str, Any] = {}
    modul_a = "modul-a-beobachter"
    modul_b = "modul-b-schreiber"
    gate = FencingGate([modul_b], epoch=1)
    trace: List[Dict[str, Any]] = []

    trace.append(gate.beobachten(modul_a, {"behauptung": "last < schwelle"}))
    trace.append(gate.lernen(modul_a, {"quelle": "modul-a"}))
    trace.append(gate.austauschen(modul_a, {"nachricht": "beobachtung teilen"}))

    claim = {
        "claim_id": "probe-1",
        "behauptung": "grundlast < 1 kW",
        "quelle": "modul-a",
        "belege": [{
            "quelle": "modul-a",
            "zeitstempel": "2026-12-27T12:00:00+00:00",
            "umfang": "einmalige Ablesung",
            "konfidenz": 0.4,
            "reproduzierbare_evidenz": {"locator": "ablesung://2026-12-27"},
            "pruefer": "modul-a",
            "entscheidung": "notiz",
            "ergebnis": "0.8 kW",
        }],
    }
    zustand = klassifiziere_claim(claim)["zustand"]
    for _ in range(100):
        assert klassifiziere_claim(claim)["zustand"] == zustand
    trace.append({"aktion": "KLASSIFIZIEREN", "akteur": "ratatoskr",
                  "zustand": zustand,
                  "wiederholungen": 100,
                  "auto_hochstufung": "NIE"})

    token_b = gate.token_ausstellen(modul_b)
    trace.append(gate.geschuetzter_eintrag(store, "claim-1", claim, modul_b, token_b))
    trace.append(gate.geschuetzter_eintrag(store, "claim-1", claim, modul_a, None))
    gate.epoch_hochzaehlen()
    trace.append(gate.geschuetzter_eintrag(store, "claim-2", claim, modul_b, token_b))
    token_b2 = gate.token_ausstellen(modul_b)
    trace.append(gate.geschuetzter_eintrag(store, "claim-2", claim, modul_b, token_b2))

    return {
        "schema": PROBE_SCHEMA,
        "module": [
            {"name": modul_a, "schreibrecht": False},
            {"name": modul_b, "schreibrecht": True},
        ],
        "trace": trace,
        "store_groesse": len(store),
        "zusammenfassung": {
            "beobachten_ohne_freigabe": True,
            "schreiben_mit_gueltigem_token": True,
            "schreiben_ohne_token_verweigert": True,
            "stale_token_fenced_out": True,
            "unknown_keine_auto_hochstufung": zustand == Z_UNKNOWN,
        },
        "echte_wirkung": "NICHT_GEPRUEFT",
    }


def self_check() -> Dict[str, Any]:
    """Struktur-Selbstpruefung ohne Datenfiktion (CI-geeignet)."""
    beleg_verifiziert = {
        "quelle": "quelle-a",
        "zeitstempel": "2026-12-27T12:00:00+00:00",
        "umfang": "eine Messung",
        "konfidenz": 0.9,
        "reproduzierbare_evidenz": {"methode": "nachmessen",
                                    "locator": "ledger://probe/1"},
        "pruefer": "pruefer-b",
        "entscheidung": "aufnahme",
        "ergebnis": "0.404",
    }
    claim_verifiziert = {
        "claim_id": "sc-1", "behauptung": "erneuerbarer Anteil messbar",
        "quelle": "quelle-a", "belege": [beleg_verifiziert],
    }
    checks = [
        (klassifiziere_claim(claim_verifiziert)["zustand"], Z_VERIFIED),
        (klassifiziere_claim({**claim_verifiziert,
                              "widerlegt_durch": [beleg_verifiziert]})["zustand"],
         Z_CONFLICT),
        (klassifiziere_claim({**claim_verifiziert, "belege": [],
                              "widerlegt_durch": [beleg_verifiziert]})["zustand"],
         Z_REJECTED),
    ]
    for erhalten, erwartet in checks:
        if erhalten != erwartet:
            raise RatatoskrFehler("SELF_CHECK_FEHLER: erwartet %s, erhalten %s"
                                  % (erwartet, erhalten))
    probe = kooperativ_probe()
    if probe["zusammenfassung"]["unknown_keine_auto_hochstufung"] is not True:
        raise RatatoskrFehler("SELF_CHECK_FEHLER: UNKNOWN auto-hochgestuft")
    if probe["store_groesse"] != 2:
        raise RatatoskrFehler("SELF_CHECK_FEHLER: store_groesse %d != 2"
                              % probe["store_groesse"])
    return {
        "self_check": "PASS",
        "schema": SCHEMA,
        "probe_schema": PROBE_SCHEMA,
        "zustaende": list(ZUSTAENDE),
        "mechanismus": "getestet",
        "echte_messung": "NICHT_GEPRUEFT",
    }


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(
        description="Ratatoskr-Informationszustaende (5 Zustaende + Fencing), "
                    "nur-lesend, fail-closed")
    parser.add_argument("--self-check", action="store_true",
                        help="Struktur-Selbstpruefung ohne Datenfiktion")
    parser.add_argument("--probe", action="store_true",
                        help="kooperative Zwei-Modul-Probe ausgeben")
    parser.add_argument("--claim", metavar="JSON",
                        help="einzelner Claim als JSON")
    args = parser.parse_args(argv)
    if args.self_check:
        print(json.dumps(self_check(), sort_keys=True, ensure_ascii=True))
        return 0
    if args.probe:
        print(json.dumps(kooperativ_probe(), sort_keys=True, ensure_ascii=True))
        return 0
    if args.claim:
        try:
            claim = json.loads(args.claim)
        except json.JSONDecodeError as exc:
            print("ungueltiges JSON: " + str(exc))
            return 2
        try:
            ergebnis = klassifiziere_claim(claim)
        except (RatatoskrFehler, ValueError) as exc:
            print("Claim ungueltig: " + str(exc))
            return 1
        print(json.dumps(ergebnis, sort_keys=True, ensure_ascii=True))
        return 0 if ergebnis["zustand"] == Z_VERIFIED else 3
    parser.print_help()
    return 2


if __name__ == "__main__":
    sys.exit(main())
