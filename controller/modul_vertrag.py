"""
V91-SYSTEM-HEADER (AGATHON-SEALED v2.4)
---------------------------------------------------------------------
STATUS: ACTIVE | VERIFICATION: REQUIRED (CLAIM != EVIDENCE)
AXIOM: Schöpfung dient dem Erhalt, der Regeneration und der Zukunft.
---------------------------------------------------------------------
Modulvertraege Energie / Digitale Operationen / Kreislaufressourcen
(Issue #526): pruefbare Modulvertraege als maschinenpruefbare Pakete.

REUSE-Abgrenzung (NO_DUPLICATE_SYSTEMS):
- controller/uas_record.py bleibt ALLEINVERBINDLICH fuer den
  Aktions-/Uebergabevertrag (V91CycleActionSchema 113.0.0); dieses
  Modul ruft NUR validate_record auf, keine zweite Prueflogik.
- controller/evidence_report.py bleibt ALLEINVERBINDLICH fuer den
  versionierten Evidenzbericht mit Pruefsumme; dieses Modul ruft
  NUR build_report/verify_report auf.
- controller/measurement_ingest.py bleibt der Pfad fuer reale
  Messwerte; dieses Modul erwartet AUFRUFER_ANGABEN, es misst
  nichts und legt keine zweite Status-Schnittstelle an.

Verbindliche Regeln:
- CLAIM != EVIDENCE: Messgroessen-Angaben sind AUFRUFER_ANGABEN;
  ohne belegte Evidenz bleibt der Berichts-Status NICHT GEPRÜFT.
- UNKNOWN != PASS: fehlende Werte bleiben "UNKNOWN", niemals 0 oder
  Synthetik (KEINE_IMPUTATION).
- VERTRAG_GUELTIG_FORMAL != GEPRUEFT: Formgueltigkeit des Pakets
  sagt nichts ueber reale Sensorik, Kalibrierung oder Wirkung
  (WIRKUNG AUSSEN != REGISTRIEREN INNEN).
- Ehrliche Grenzen: keine Netz-Runtime, kein Daemon; Aktionen
  bleiben Betreiber-autorisiert und getrennt vom Vertrag.
"""
from __future__ import annotations

import argparse
import json
import pathlib
import sys
from typing import Any

_SCRIPT_DIR = pathlib.Path(__file__).resolve().parent
_ROOT = _SCRIPT_DIR.parent
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

from controller.evidence_report import (  # noqa: E402
    EvidenceReportError,
    build_report,
    verify_report,
)
from controller.uas_record import (  # noqa: E402
    SCHEMA_VERSION_V113,
    validate_record,
)

DOMAINS = ("ENERGIE", "DIGITAL", "KREISLAUF")

DOMAIN_ZIELE = {
    "ENERGIE": "Versorgungssicherheit und Wirkungsgrad",
    "DIGITAL": "Verfuegbarkeit, Integritaet und Wiederherstellbarkeit",
    "KREISLAUF": "Ressourcenschonung und Kreislaufueckfuehrung",
}

# Metrik-Feldnamen nach Issue #526 (Messgrenzen bleiben beim Aufrufer).
MESSWERT_KEYS = frozenset(
    {"messgroesse", "wert", "einheit", "quelle", "kalibrierstatus", "unsicherheit", "evidenz"}
)
PFLWERT_KEYS = frozenset(
    {"messgroesse", "wert", "einheit", "quelle", "kalibrierstatus", "unsicherheit"}
)

_ETA_MESSGROSSEN = ("e_nutz_kwh", "e_gesamt_kwh")

_HONESTY_UNKNOWN = (
    "Vertragswerte sind AUFRUFER_ANGABEN; reale Sensordaten, "
    "Kalibrierung und Betreiber-Messpfade sind nicht angebunden (#101/#103)."
)


class ModulVertragError(ValueError):
    """Fail-closed Signal fuer ungueltige Modulvertraege."""


def _is_zahl(value: Any) -> bool:
    return (
        isinstance(value, (int, float))
        and not isinstance(value, bool)
        and value == value  # NaN verweigern
        and value not in (float("inf"), float("-inf"))
    )


def _check_messwert(messwert: Any) -> None:
    if not isinstance(messwert, dict):
        raise ModulVertragError("Messwert muss ein Objekt sein.")
    unbekannt = set(messwert) - MESSWERT_KEYS
    if unbekannt:
        raise ModulVertragError(
            "Unbekannte Messwert-Felder (fail-closed): " + ", ".join(sorted(unbekannt))
        )
    fehlend = PFLWERT_KEYS - set(messwert)
    if fehlend:
        raise ModulVertragError(
            "Pflichtfelder fehlen (keine stillen Auslassungen): "
            + ", ".join(sorted(fehlend))
        )
    for feld in PFLWERT_KEYS - {"wert"}:
        wert = messwert[feld]
        if not isinstance(wert, str) or not wert.strip():
            raise ModulVertragError("Messwert." + feld + " muss nicht-leerer Text sein.")
    wert = messwert["wert"]
    if wert == "UNKNOWN":
        return
    if not _is_zahl(wert) or wert < 0:
        raise ModulVertragError(
            "Messwert.wert muss Zahl >= 0 oder 'UNKNOWN' sein, niemals negativ"
            " oder synthetisch (KEINE_IMPUTATION): " + repr(wert)
        )
    evidenz = messwert.get("evidenz")
    if evidenz is not None:
        if not isinstance(evidenz, (list, tuple)) or not evidenz:
            raise ModulVertragError(
                "evidenz muss nicht-leere Liste von Referenzen sein"
                " (BEWEIS_OHNE_INHALT == KEIN BEWEIS)."
            )


def berechne_eta(e_nutz: Any, e_gesamt: Any) -> Any:
    """eta = E_nutz / E_gesamt; UNKNOWN bleibt UNKNOWN, 0-Nenner fail-closed."""
    if e_nutz == "UNKNOWN" or e_gesamt == "UNKNOWN":
        return "UNKNOWN"
    if not _is_zahl(e_nutz) or not _is_zahl(e_gesamt):
        raise ModulVertragError("eta-Eingaben muessen Zahlen oder 'UNKNOWN' sein.")
    if e_gesamt <= 0:
        raise ModulVertragError(
            "ETA_NENNER_NULL: e_gesamt <= 0 verweigert, kein 0-Ersatz"
            " (fail-closed)."
        )
    eta = e_nutz / e_gesamt
    if eta > 1.0:
        raise ModulVertragError(
            "ETA_OUT_OF_RANGE: e_nutz > e_gesamt ist keine gueltige"
            " Systemgrenzen-Angabe (eta > 1)."
        )
    return eta


def _berichts_items(domain: str, messwerte: list) -> list:
    items: list[dict] = []
    werte = {m["messgroesse"]: m["wert"] for m in messwerte}
    for messwert in messwerte:
        item: dict[str, Any] = {
            "claim": (
                domain + ": " + messwert["messgroesse"] + " = " + repr(messwert["wert"])
                + " " + messwert["einheit"] + " (Quelle: " + messwert["quelle"]
                + "; Kalibrierung: " + messwert["kalibrierstatus"]
                + "; Unsicherheit: " + messwert["unsicherheit"] + ")"
            ),
            "status": "NICHT GEPRÜFT",
            "note": "AUFRUFER_ANGABE, keine eigene Messung (CLAIM != EVIDENCE).",
        }
        if messwert.get("evidenz"):
            item["evidence"] = list(messwert["evidenz"])
            item["status"] = "BELEGT"
        items.append(item)
    if domain == "ENERGIE" and all(name in werte for name in _ETA_MESSGROSSEN):
        eta = berechne_eta(werte[_ETA_MESSGROSSEN[0]], werte[_ETA_MESSGROSSEN[1]])
        items.append(
            {
                "claim": "ENERGIE: eta = " + repr(eta),
                "status": "NICHT GEPRÜFT",
                "note": (
                    "Abgeleitet aus AUFRUFER_ANGABEN (E_nutz/E_gesamt),"
                    " keine Messung; Vergleich nur bei gleicher Systemgrenze"
                    " (Issue #526)."
                ),
            }
        )
    return items


def build_modul_vertrag(
    domain: str,
    action_id: str,
    hypothesis: str,
    pr_ref: str,
    vibe_mark: str,
    commit_sha: str,
    messwerte: list,
    evidence: list | None = None,
    unknowns: list | None = None,
    created_at: str | None = None,
    risk_level: str = "LOW",
    rollback: dict | None = None,
    clp: dict | None = None,
    follow_up_checks: list | None = None,
) -> dict:
    """Erzeugt einen formal pruefbaren Modulvertrag (UAS 113 + Evidenzbericht).

    Fail-closed: ungueltige Eingaben werden verweigert, nie korrigiert.
    Der Rueckgabewert enthaelt KEINE Ausfuehrungsrechte (FREIGABE !=
    BERECHTIGUNG); cycle_stage bleibt INPUT vor jeder Autorisierung.
    """
    if domain not in DOMAINS:
        raise ModulVertragError(
            "domain ungueltig (nur " + "/".join(DOMAINS) + "): " + repr(domain)
        )
    for feld, wert in (
        ("action_id", action_id),
        ("hypothesis", hypothesis),
        ("pr_ref", pr_ref),
        ("vibe_mark", vibe_mark),
        ("commit_sha", commit_sha),
    ):
        if not isinstance(wert, str) or not wert.strip():
            raise ModulVertragError(feld + " muss nicht-leerer Text sein.")
    if not isinstance(messwerte, list) or not messwerte:
        raise ModulVertragError("messwerte muss eine nicht-leere Liste sein.")
    for messwert in messwerte:
        _check_messwert(messwert)
    if risk_level in ("HIGH", "CRITICAL"):
        if not (
            isinstance(rollback, dict)
            and rollback.get("available") is True
            and isinstance(rollback.get("procedure"), str)
            and rollback["procedure"].strip()
        ):
            raise ModulVertragError(
                "RECOVERY_FIRST: risk_level " + repr(risk_level)
                + " verlangt rollback.available == true mit procedure."
            )

    unbekannt = list(unknowns or [])
    unbekannt.append(_HONESTY_UNKNOWN)

    uas: dict[str, Any] = {
        "schema_version": SCHEMA_VERSION_V113,
        "action_id": action_id,
        "cycle_stage": "INPUT",
        "hypothesis": hypothesis,
        "pr_and_vibe": {
            "pr_ref": pr_ref,
            "vibe_mark": vibe_mark,
            "commit_sha": commit_sha,
        },
        "ci_checks": {"overall_status": "UNKNOWN", "checks": []},
        "drift": {"status": "NONE", "observed_count": 0, "threshold": 1},
        "follow_up_checks": follow_up_checks
        or [
            {
                "check_id": "BETREIBER_MESSDATEN",
                "description": (
                    "Reale Messwerte, Kalibrierung und Betreiber-Messpfad"
                    " anbinden (#101/#103); bis dahin gilt der Vertrag nur"
                    " formal."
                ),
                "status": "OPEN",
            }
        ],
        "evidence": [str(e) for e in (evidence or [])],
        "unknowns": unbekannt,
        "origin": {
            "actor_id": "vibe-steward",
            "actor_type": "AGENT",
            "source": "controller/modul_vertrag.py",
        },
        "risk_level": risk_level,
    }
    if created_at:
        uas["origin"]["timestamp_utc"] = created_at
    uas["creation_and_life_protection"] = clp or {
        "energy_kwh": "UNKNOWN",
        "co2_kg": "UNKNOWN",
        "water_l": "UNKNOWN",
        "material_kg": "UNKNOWN",
        "e_waste_kg": "UNKNOWN",
        "habitats": ["NICHT_ERHOBEN"],
        "long_term_restoration": (
            "NICHT_ERHOBEN - Betreiber-Angabe erforderlich"
            " (WERT == ANGABE != BEWEIS)."
        ),
    }
    if rollback is not None:
        uas["rollback"] = dict(rollback)

    ok, fehler = validate_record(uas)
    if not ok:
        raise ModulVertragError(
            "UAS-Vertrag ungueltig (fail-closed): " + "; ".join(fehler)
        )

    try:
        bericht = build_report(
            producer="controller/modul_vertrag.py",
            subject="Modulvertrag " + domain + " " + action_id,
            items=_berichts_items(domain, messwerte),
            created_at=created_at,
        )
        bericht_ok, bericht_fehler = verify_report(bericht)
    except EvidenceReportError as exc:
        raise ModulVertragError("Evidenzbericht ungueltig: " + str(exc)) from exc
    if not bericht_ok:
        raise ModulVertragError(
            "Evidenzbericht ungueltig (fail-closed): " + str(bericht_fehler)
        )

    return {
        "schema": "v91.modul_vertrag.v1",
        "domain": domain,
        "ziel": DOMAIN_ZIELE[domain],
        "uas_record": uas,
        "evidence_report": bericht,
        "pruefstatus": "VERTRAG_GUELTIG_FORMAL",
    }


def pruefe_vertrag(payload: Any) -> tuple[str, list[str]]:
    """Prueft ein fertiges Vertragspaket; UNKNOWN != PASS."""
    fehler: list[str] = []
    if not isinstance(payload, dict):
        return "UNGUELTIG", ["Vertrag muss ein Objekt sein."]
    if payload.get("schema") != "v91.modul_vertrag.v1":
        fehler.append("schema ungueltig: " + repr(payload.get("schema")))
    uas = payload.get("uas_record")
    bericht = payload.get("evidence_report")
    if not isinstance(uas, dict):
        fehler.append("uas_record fehlt")
    else:
        ok, errs = validate_record(uas)
        if not ok:
            fehler.extend(errs)
    if not isinstance(bericht, dict):
        fehler.append("evidence_report fehlt")
    else:
        ok, errs = verify_report(bericht)
        if not ok:
            fehler.append("evidence_report: " + str(errs))
    if fehler:
        return "UNGUELTIG", fehler
    return "VERTRAG_GUELTIG_FORMAL", []


def _self_check() -> int:
    vertrag = build_modul_vertrag(
        domain="DIGITAL",
        action_id="selfcheck-modul-vertrag",
        hypothesis="Selbstpruefung: formal gueltiger Modulvertrag ohne reale Daten.",
        pr_ref="none",
        vibe_mark="none",
        commit_sha="none",
        messwerte=[
            {
                "messgroesse": "verfuegbarkeit_anteil",
                "wert": "UNKNOWN",
                "einheit": "anteil [0,1]",
                "quelle": "NICHT VERFUEGBAR",
                "kalibrierstatus": "NICHT GEPRUEFT",
                "unsicherheit": "UNKNOWN",
            }
        ],
    )
    status, fehler = pruefe_vertrag(vertrag)
    ausgabe = {
        "mechanismus": "getestet",
        "pruefstatus": status,
        "reale_messreihe": "NICHT_GEPRUEFT",
        "fehler": fehler,
    }
    print(json.dumps(ausgabe, sort_keys=True, ensure_ascii=True))
    return 0 if status == "VERTRAG_GUELTIG_FORMAL" else 2


def _cli(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="V91 Modulvertraege (Issue #526)")
    parser.add_argument("--self-check", action="store_true")
    parser.add_argument("--validate", metavar="PFAD")
    args = parser.parse_args(argv)
    if args.self_check:
        return _self_check()
    if args.validate:
        p = pathlib.Path(args.validate)
        try:
            payload = json.loads(p.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            print("LESEFEHLER: " + str(exc))
            return 1
        status, fehler = pruefe_vertrag(payload)
        print(json.dumps({"pruefstatus": status, "fehler": fehler}, ensure_ascii=True))
        return 0 if status == "VERTRAG_GUELTIG_FORMAL" else 2
    parser.print_help()
    return 1


if __name__ == "__main__":
    raise SystemExit(_cli())
