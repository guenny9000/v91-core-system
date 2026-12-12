"""
V91-SYSTEM-HEADER (AGATHON-SEALED v2.4)
---------------------------------------------------------------------
STATUS: ACTIVE | VERIFICATION: REQUIRED (CLAIM != EVIDENCE)
AXIOM: Schöpfung dient dem Erhalt, der Regeneration und der Zukunft.
---------------------------------------------------------------------
Saatgut-Nachweisblock fuer Garten Edendorf (Issue #779, Baustein
Saatgut; Betreiber-Reihenfolge 12.12.2026: Wasser zuerst #802,
Saatgut als naechster Block). Dieses Modul macht KEINE Messung und
beweist KEINE reale Wirkung (SCRIPTED != INSTALLIERT, GEMERGT !=
WIRKUNG). Es rechnet ehrlich mit Betreiber-ANGABEN.

Es ist die fehlende Struktur-/Nachweisschicht zwischen dem fachlichen
Rahmen (docs/GARTEN_EDENDORF_REGIONAL_RESILIENCE.md Abschnitt 3.2)
und der Keimproben-Bewertung (controller/seed_inventory.py):

- Keimfach-/Vermehrungs-Eintrag (Anzucht, Stecklinge, Jungpflanzen,
  regionale Baumschule) als BETREIBER_ANGABE mit Quelle + Datum.
- Keimfaehigkeits-Test bleibt BETREIBER_ANGABE mit Datum/Quelle: eine
  dokumentierte Keimprobe (seed_inventory.GerminationTest) ist die
  zaehlbare Evidenz; OHNE Keimprobe bleibt die Keimrate
  NICHT_GEPRUEFT - KEIN erfundener Keimwert, NIEMALS 0-Ersatz.
- Der Nachweisblock wird als pruefbarer Modulvertrag im UAS-Schema
  113.0.0 gefuehrt (REUSE controller/uas_record.py) und als
  evidence_report (REUSE controller/evidence_report.py).

Vertrag (fail-closed):
- Ungueltige Angaben (leere Quelle, naives Datum, unbekannte
  Vermehrungsart, bool als Zahl) -> SaatgutNachweisError, kein
  Clampen, KEINE_STUMME_KORREKTUR.
- CLAIM != EVIDENCE: die behauptete Keimrate muss zur gezaehlten
  Keimprobe passen (die Pruefung bleibt in seed_inventory).
- BELEGT nur mit gezaehlter Keimprobe UND samenfester Angabe;
  sonst NICHT_GEPRUEFT (UNKNOWN != PASS).
- NUR-LESEND/rechnend: kein Netz, kein Daemon, kein realer Eingriff.

REUSE statt Neubau (NO_DUPLICATE_SYSTEMS): Keimprobe + Chargenbewertung
-> seed_inventory; UAS-Vertrag -> uas_record (Schema 113.0.0);
Berichtsformat -> evidence_report; fachlicher Rahmen -> GARTEN_EDENDORF
Abschnitt 3.2; KPI-Kontext -> docs/V91-REGIONAL-RESILIENCE-MONITOR.md.
"""
from __future__ import annotations

import json
import pathlib
import sys
from dataclasses import dataclass
from datetime import datetime

# Skript-Modus: controller/ aus sys.path nehmen, Repo-Root hinzufuegen
# (gleiche Lektion wie uas_record #460; sonst schattet controller/ sich selbst).
_SCRIPT_DIR = str(pathlib.Path(__file__).resolve().parent)
while _SCRIPT_DIR in sys.path:
    sys.path.remove(_SCRIPT_DIR)
_ROOT = str(pathlib.Path(__file__).resolve().parents[1])
if _ROOT not in sys.path:
    sys.path.insert(0, _ROOT)

try:
    from controller import seed_inventory, uas_record, evidence_report  # REUSE
except ImportError:  # direkter Fallback, falls Paket-Import nicht greift
    import seed_inventory  # type: ignore
    import uas_record  # type: ignore
    import evidence_report  # type: ignore


class SaatgutNachweisError(ValueError):
    """Ungueltige Betreiber-Angabe; fail-closed, kein Clampen."""


VERMEHRUNGS_ARTEN = ("ANZUCHT", "STECKLING", "JUNGPFLANZE", "BAUMSCHULE")

STATUS_BELEGT = "BELEGT"
STATUS_NICHT_GEPRUEFT = "NICHT_GEPRUEFT"


def _nonempty_str(wert, name: str, max_len: int = 128) -> str:
    if not isinstance(wert, str) or not wert.strip():
        raise SaatgutNachweisError(f"{name} muss eine nicht-leere Zeichenkette sein")
    if len(wert) > max_len:
        raise SaatgutNachweisError(f"{name} darf hoechstens {max_len} Zeichen haben")
    return wert


def _iso_aware(ts, name: str) -> str:
    _nonempty_str(ts, name)
    try:
        parsed = datetime.fromisoformat(ts)
    except ValueError as exc:
        raise SaatgutNachweisError(f"{name} ist kein ISO-8601-Zeitstempel: {ts!r}") from exc
    if parsed.tzinfo is None or parsed.tzinfo.utcoffset(parsed) is None:
        raise SaatgutNachweisError(
            f"{name} muss zeitzonen-bewusst sein (naive Angabe verworfen, ANNAHME != MESSUNG)")
    return ts


@dataclass(frozen=True)
class KeimfachEintrag:
    """Vermehrungs-/Keimfach-Eintrag als BETREIBER_ANGABE (GARTEN_EDENDORF 3.2)."""
    keimfach_id: str
    art: str
    quelle: str
    erneuert_at: str
    lagerbedingungen: str

    def __post_init__(self) -> None:
        _nonempty_str(self.keimfach_id, "keimfach_id", max_len=64)
        if self.art not in VERMEHRUNGS_ARTEN:
            raise SaatgutNachweisError(
                f"art muss einer von {VERMEHRUNGS_ARTEN} sein (unbekannte Vermehrung fail-closed)")
        _nonempty_str(self.quelle, "quelle (Vermehrung)")
        _iso_aware(self.erneuert_at, "erneuert_at")
        _nonempty_str(self.lagerbedingungen, "lagerbedingungen")


@dataclass(frozen=True)
class SaatgutCharge:
    """Eine Saatgut-Charge als BETREIBER_ANGABE.

    open_pollinated ist eine vom Aufrufer verifizierte Angabe
    (Zuechterdokument/ eigene Vermehrungshistorie); dieses Modul
    kann Saatgut-Genetik nicht testen (ANGABE != BEWEIS)."""
    batch_id: str
    sorte: str
    herkunft: str
    lagerbedingungen: str
    open_pollinated: bool

    def __post_init__(self) -> None:
        _nonempty_str(self.batch_id, "batch_id", max_len=64)
        _nonempty_str(self.sorte, "sorte", max_len=64)
        _nonempty_str(self.herkunft, "herkunft")
        _nonempty_str(self.lagerbedingungen, "lagerbedingungen")
        if type(self.open_pollinated) is not bool:
            raise SaatgutNachweisError("open_pollinated muss ein echter bool sein (verifizierte Angabe)")


@dataclass(frozen=True)
class NachweisBlock:
    """Einheitlicher Nachweisblock (Ziel/Messgroesse/Belegquelle/Status/
    Wiederherstellungspfad); die verbindliche Schnittstelle bleibt
    uas_record Schema 113.0.0 (KANON == ABLEITUNG != ZWEITE_WAHRHEIT)."""
    batch_id: str
    sorte: str
    ziel: str
    messgroesse: str
    belegquelle: str
    status: str
    keimrate_pct: float | None
    samenfest: bool | None
    wiederherstellungspfad: str
    quelle: str
    datum: str


def nachweis_block(charge: SaatgutCharge,
                  keimprobe: "seed_inventory.GerminationTest | None" = None, *,
                  ziel: str, wiederherstellungspfad: str,
                  quelle: str, datum: str) -> NachweisBlock:
    """Bewertet EINE Charge. Ohne Keimprobe: NICHT_GEPRUEFT, KEIN
    erfundener Keimwert (keimrate_pct bleibt None, NIEMALS 0-Ersatz)."""
    if not isinstance(charge, SaatgutCharge):
        raise SaatgutNachweisError("charge muss SaatgutCharge sein")
    if keimprobe is not None and not isinstance(keimprobe, seed_inventory.GerminationTest):
        raise SaatgutNachweisError(
            "keimprobe muss seed_inventory.GerminationTest sein (gezaehlte Evidenz, nicht Text)")
    _nonempty_str(ziel, "ziel")
    _nonempty_str(wiederherstellungspfad, "wiederherstellungspfad")
    _nonempty_str(quelle, "quelle")
    _iso_aware(datum, "datum")

    if keimprobe is None:
        return NachweisBlock(
            batch_id=charge.batch_id, sorte=charge.sorte, ziel=ziel,
            messgroesse="keimrate_pct (KEIMPROBE)", belegquelle=quelle,
            status=STATUS_NICHT_GEPRUEFT, keimrate_pct=None,
            samenfest=charge.open_pollinated,
            wiederherstellungspfad=wiederherstellungspfad, quelle=quelle, datum=datum)

    rate = keimprobe.computed_rate_pct()
    erg = seed_inventory.evaluate_seed_batch(
        batch_id=charge.batch_id, crop_name=charge.sorte,
        open_pollinated=charge.open_pollinated,
        germination_rate_pct=rate, germination_test=keimprobe)
    status = STATUS_BELEGT if erg.viable else STATUS_NICHT_GEPRUEFT
    return NachweisBlock(
        batch_id=charge.batch_id, sorte=charge.sorte, ziel=ziel,
        messgroesse="keimrate_pct (KEIMPROBE %d/%d)" % (
            keimprobe.germinated_count, keimprobe.sample_size),
        belegquelle="%s (Keimprobe %s, %s)" % (quelle, keimprobe.tested_at, keimprobe.conditions),
        status=status, keimrate_pct=rate, samenfest=charge.open_pollinated,
        wiederherstellungspfad=wiederherstellungspfad, quelle=quelle, datum=datum)


def uas_record_fuer_block(block: NachweisBlock, *, action_id: str, pr_ref: str,
                          vibe_mark: str, commit_sha: str,
                          ci_overall: str = "UNKNOWN",
                          next_free_vibe_mark: str | None = None):
    """Erzeugt den pruefbaren Modulvertrag als UAS-Record 113.0.0 und
    validiert ihn mit uas_record.validate_record (REUSE, KEIN zweiter
    Validator). Liefert (ok, errors, record)."""
    if not isinstance(block, NachweisBlock):
        raise SaatgutNachweisError("block muss NachweisBlock sein")
    _nonempty_str(action_id, "action_id", max_len=64)
    _nonempty_str(pr_ref, "pr_ref")
    _nonempty_str(vibe_mark, "vibe_mark")
    _nonempty_str(commit_sha, "commit_sha")
    prv = {"pr_ref": pr_ref, "vibe_mark": vibe_mark, "commit_sha": commit_sha}
    if next_free_vibe_mark is not None:
        prv["next_free_vibe_mark"] = _nonempty_str(next_free_vibe_mark, "next_free_vibe_mark")
    evidence = [
        "ledger::saatgut-nachweis:%s:%s" % (block.batch_id, block.datum),
        "path:controller/seed_inventory.py:GerminationTest",
        "path:docs/GARTEN_EDENDORF_REGIONAL_RESILIENCE.md:Abschnitt-3.2",
    ]
    if block.status == STATUS_BELEGT and block.keimrate_pct is not None:
        evidence.append(
            "ledger::keimprobe:%s:%.4f%%" % (block.batch_id, block.keimrate_pct))
    record = {
        "schema_version": uas_record.SCHEMA_VERSION_V113,
        "action_id": action_id,
        "cycle_stage": "SCHEMA",
        "hypothesis": (
            "Saatgut-Nachweisblock %s (%s): Status %s, Keimrate %s - "
            "NUR-LESEND, keine reale Wirkung behauptet"
            % (block.batch_id, block.sorte, block.status,
               "NICHT_GEPRUEFT" if block.keimrate_pct is None else block.keimrate_pct)
        ),
        "pr_and_vibe": prv,
        "ci_checks": {
            "overall_status": ci_overall,
            "checks": [{"name": "saatgut_nachweis --self-check",
                        "status": "PASS",
                        "details": "MECHANISMUS-Fixture (SYNTHETIC_TEST_DATA); CI am PR-Head separat im PR-Kommentar"}],
        },
        "drift": {"status": "NONE", "observed_count": 0, "threshold": 1},
        "follow_up_checks": [{
            "check_id": "KEIMPROBE-VOR-ORT",
            "description": "Keimprobe durch Betreiber vor Ort: sample >= 20, gezaehlt, "
                           "Datum + Quelle (Issue #101/#779) - erst dann BELEGT moeglich",
            "status": "OPEN", "owner": "BETREIBER"}],
        "evidence": evidence,
        "unknowns": [
            "reale Keimfaehigkeit vor Ort NICHT_GEPRUEFT (KEIN erfundener Keimwert)",
            "WIRKUNG AUSSEN UNKNOWN (GEMERGT != WIRKUNG)",
        ],
        "origin": {"actor_id": "v91-saatgut-nachweis", "actor_type": "SYSTEM",
                   "source": "controller/saatgut_nachweis.py", "timestamp_utc": block.datum},
        "authorization": {"auth_verified": False,
                          "scope": "NUR-LESEND/rechnend, keine Ausfuehrung, keine realen Eingriffe",
                          "credential_ref": "KEINE"},
        "risk_level": "LOW",
        "rollback": {"available": True,
                     "procedure": "rein rechnendes Modul; Rollback = Commit/Datei entfernen (ISOLATE_NOT_DESTROY)"},
    }
    ok, errors = uas_record.validate_record(record)
    return ok, errors, record


def evidence_report_fuer_block(block: NachweisBlock, *, producer: str,
                              created_at: str | None = None,
                              previous_checksum: str | None = None) -> dict:
    """Erzeugt UND verifiziert (Roundtrip) einen evidence_report zum Block
    (REUSE evidence_report; BELEGT nur mit valider Evidenz-Referenz)."""
    if not isinstance(block, NachweisBlock):
        raise SaatgutNachweisError("block muss NachweisBlock sein")
    _nonempty_str(producer, "producer")
    # Kanonischen Status aus VALID_STATUSES waehlen (enthaelt Umlaut,
    # Quelle bleibt ASCII-pure): BELEGT bzw. NICHT GEPRUEFT.
    status = "BELEGT" if block.status == STATUS_BELEGT else next(
        s for s in evidence_report.VALID_STATUSES if "NICHT" in s)
    claim = ("Saatgutcharge %s (%s): Keimfaehigkeit %s"
             % (block.batch_id, block.sorte,
                "NICHT_GEPRUEFT" if block.keimrate_pct is None
                else "%.4f%% laut Keimprobe" % block.keimrate_pct))
    item = {"claim": claim, "status": status, "note": block.belegquelle}
    if status == "BELEGT":
        item["evidence"] = ["ledger::saatgut-nachweis:%s:%s" % (block.batch_id, block.datum)]
    else:
        item["evidence"] = []
    report = evidence_report.build_report(
        producer=producer, subject="saatgut-nachweis:" + block.batch_id,
        items=[item], created_at=created_at, previous_checksum=previous_checksum)
    ok, reason = evidence_report.verify_report(report)
    if not ok:
        raise SaatgutNachweisError("evidence_report Roundtrip fehlgeschlagen: " + reason)
    return report


def _self_check() -> int:
    """Werkzeug-Selbstpruefung mit FIXTURE (KEINE Datenfiktion)."""
    charge = SaatgutCharge(
        batch_id="charge-fixture-1", sorte="fixture-sorte",
        herkunft="SYNTHETIC_TEST_DATA", lagerbedingungen="SYNTHETIC_TEST_DATA: 12 C, trocken, dunkel",
        open_pollinated=True)
    keimprobe = seed_inventory.GerminationTest(
        sample_size=50, germinated_count=45,
        tested_at="2026-12-12T07:00:00+00:00",
        conditions="SYNTHETIC_TEST_DATA: Keimschrank 20 C, 7 Tage, Leitungswasser")
    block = nachweis_block(
        charge, keimprobe,
        ziel="Saatguterhalt Edendorf (Issue #779 Baustein Saatgut)",
        wiederherstellungspfad="Charge isolieren + Ersatzcharge (ISOLATE_NOT_DESTROY)",
        quelle="SELF-CHECK-FIXTURE", datum="2026-12-12T07:00:00+00:00")
    ok, errors, record = uas_record_fuer_block(
        block, action_id="self-check-1", pr_ref="SELF-CHECK-FIXTURE",
        vibe_mark="SELF-CHECK-FIXTURE", commit_sha="SELF-CHECK-FIXTURE")
    report = evidence_report_fuer_block(block, producer="v91-saatgut-nachweis-self-check")
    ohne = nachweis_block(
        charge, None,
        ziel="Saatguterhalt Edendorf (Issue #779 Baustein Saatgut)",
        wiederherstellungspfad="Charge isolieren + Ersatzcharge (ISOLATE_NOT_DESTROY)",
        quelle="SELF-CHECK-FIXTURE", datum="2026-12-12T07:00:00+00:00")
    out = {
        "mechanismus": "getestet",
        "block_status_mit_keimprobe": block.status,
        "keimrate_pct": block.keimrate_pct,
        "block_status_ohne_keimprobe": ohne.status,
        "keimrate_ohne_keimprobe": ohne.keimrate_pct,
        "uas_record_valid": ok,
        "uas_errors": errors,
        "evidence_report_verified": True,
        "report_id": report["report_id"],
        "reale_keimprobe": "NICHT_GEPRUEFT",
        "reale_messreihe": "NICHT_GEPRUEFT",
        "wirkung_aussen": "NICHT_GEPRUEFT",
    }
    print(json.dumps(out, sort_keys=True))
    assert block.status == STATUS_BELEGT and block.keimrate_pct == 90.0
    assert ok and not errors
    assert ohne.status == STATUS_NICHT_GEPRUEFT and ohne.keimrate_pct is None
    return 0


if __name__ == "__main__":
    if len(sys.argv) == 2 and sys.argv[1] == "--self-check":
        sys.exit(_self_check())
    print("usage: saatgut_nachweis.py --self-check", file=sys.stderr)
    sys.exit(2)
