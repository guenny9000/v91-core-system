#!/usr/bin/env python3
"""
V91-SYSTEM-HEADER (AGATHON-SEALED v2.4)
---------------------------------------------------------------------
STATUS: ACTIVE | VERIFICATION: REQUIRED (CLAIM != EVIDENCE)
AXIOM: Schöpfung dient dem Erhalt, der Regeneration und der Zukunft.
---------------------------------------------------------------------

Autarkie-Kennzahlen-Register (AUTARKY-KPI V1.0, Betreiber-Definition
20.12.2026). Dieses Modul DEFINIERT 14 Kennzahlen fuer echte
Unabhaengigkeit, Versorgungssicherheit und Ressourcenschonung und
prueft Messantraege dagegen; es erfindet KEINE Messwerte und berechnet
KEINE Quoten aus Rohdaten. Leitsatz des Betreibers: "So autark wie
sinnvoll, so vernetzt wie noetig, so nachhaltig wie moeglich."

REUSE-Abgrenzung (NO_DUPLICATE_SYSTEMS):
- controller/impact_area_registry.py bleibt ALLEINVERBINDLICH fuer das
  Statusmodell (BELEGT / NICHT_GEPRUEFT / NICHT_VERFUEGBAR),
  IndicatorDefinition, MeasurementClaim, EvidenceBundle und
  assess_indicator. Dieses Modul ruf NUR auf und ordnet ein.
- controller/autarky_metrics.py bleibt ALLEINVERBINDLICH fuer die
  BERECHNUNG elektrischer Autarkie aus echten Messreihen
  (EnergyAutarky, RegionalLoopIndicator, Issue #83). Dieses Modul
  definiert Kennzahlen, es rechnet keine Quoten.
- controller/digital_autarky_assessment.py bleibt ALLEINVERBINDLICH
  fuer digitale/kryptografische Autarkie-Dry-Runs (Cloud-Ausfall,
  Schluesselverlust, Netzisolation).
- controller/modul_vertrag.py bleibt ALLEINVERBINDLICH fuer
  Modulvertraege (ENERGIE/DIGITAL/KREISLAUF) und deren Evidenzberichte.
- controller/baseline_register.py bleibt ALLEINVERBINDLICH fuer
  Vorher-/Nachher-Baselines echter Messreihen (impact.py-Gates).

Regeln (fail-closed):
- Jede Messung braucht den VOLLSTAENDIGEN Messvertrag: metric_id, unit,
  systemgrenze, period_start, period_end, quelle, messwert,
  messunsicherheit, kalibrierungs_status, evidenz_hash.
- Fehlende Daten = NICHT_GEPRUEFT (UNKNOWN), NIEMALS 0 und NIEMALS
  geschaetzt (UNKNOWN != PASS, KEINE_IMPUTATION).
- Eine Verbesserung ist nur VERIFIZIERT, wenn alle sechs Betreiber-
  Toren erfuellt sind (gemessen, vergleichbar, kritische Versorgung
  erhalten, groesser als Messunsicherheit, Ressourcen bedacht,
  dokumentiert); sonst NICHT_VERIFIZIERT mit Begruendung.
- Pilotziele sind PLANZIELE, keine Istwerte und keine gesetzlichen
  Mindeststandards (ZIEL != IST, PLAN != NACHWEIS).
- Kennzahlbewertung ohne vollstaendige Systemgrenze und
  Messzeitraum wird verweigert (GRENZE_PFLICHT, ZEITRAUM_PFLICHT).

Ehrliche Grenzen:
- DEFINIERT != GEMESSEN: Alle 14 Kennzahlen sind ohne reale Messungen
  UNKNOWN; die Spezifikation behauptet keinerlei Istwerte.
- Eine Quote ist nur mit eindeutiger Systemgrenze und gemeinsamem
  Messzeitraum vergleichbar (GRENZE != WELT, ZEITRAUM != EWIGKEIT).
- WIRKUNG AUSSEN: UNKNOWN. Dieses Modul misst, speichert oder
  schaltet nichts (KEIN Eingriff, KEIN Daemon, KEIN Netz).
- AUTARKIE_FIRST heisst NICHT "alles selbst produzieren": Entschieden
  ist Zuverlaessigkeit bei Ausfaellen, nicht Maximalproduktion.
"""

from __future__ import annotations

import argparse
import json
import math
import sys
from dataclasses import dataclass
from datetime import datetime
from typing import Any, Mapping, Optional

try:
    from controller.impact_area_registry import (
        Area,
        EvidenceBundle,
        IndicatorDefinition,
        IndicatorStatus,
        MeasurementClaim,
        MeasurementScope,
        UnavailableClaim,
        assess_indicator,
    )
except ImportError:  # direkter Start aus controller/ (flat-Pfad)
    from impact_area_registry import (  # type: ignore
        Area,
        EvidenceBundle,
        IndicatorDefinition,
        IndicatorStatus,
        MeasurementClaim,
        MeasurementScope,
        UnavailableClaim,
        assess_indicator,
    )

MODUL = "AUTARKY-KPI"
VERSION = "1.0"
GRUNDSAETZE = (
    "LIFE_FIRST",
    "AUTARKY_FIRST",
    "OFFLINE_FIRST",
    "RESOURCE_MINIMUM",
    "REALITY_FIRST",
)
RICHTUNG_HOECHER = "HOEHER_BESSER"
RICHTUNG_NIEDRIGER = "NIEDRIGER_BESSER"
KALIBRIERUNGS_STATUSSE = ("KALIBRIERT", "UNKALIBRIERT", "NICHT_GEPRUEFT")
MESSFELDER = (
    "metric_id",
    "unit",
    "systemgrenze",
    "period_start",
    "period_end",
    "quelle",
    "messwert",
    "messunsicherheit",
    "kalibrierungs_status",
    "evidenz_hash",
)


class AutarkyKennzahlError(ValueError):
    """Ungueltige Kennzahl-Nutzung; Pruefung verweigert (fail-closed)."""


@dataclass(frozen=True)
class KennzahlDefinition:
    """Definition EINER Kennzahl: Formel in Worten, Einheit, Richtung, Ziel."""

    metric_id: str
    bereich: str
    name: str
    formel: str
    einheit: str
    richtung: str = RICHTUNG_HOECHER
    prioritaet: Optional[int] = None
    pilotziel: Optional[str] = None


#: Die 14 Kennzahlen AUTARKY-KPI V1.0 (Betreiber-Definition 20.12.2026).
#: Pilotziele sind PLANZIELE (nur fuer Alsfeld-Pilot angedacht), keine
#: Istwerte, keine gesetzlichen Mindeststandards.
KENNZAHL_REGISTRY: dict[str, KennzahlDefinition] = {
    d.metric_id: d
    for d in (
        KennzahlDefinition(
            "elektrischer_autarkiegrad", "Strom", "Elektrischer Autarkiegrad",
            "1 - Netzbezug / Gesamtstromverbrauch", "%",
            prioritaet=5,
            pilotziel="Steigern OHNE Verschlechterung der Versorgungssicherheit (PLANZIEL)",
        ),
        KennzahlDefinition(
            "eigenverbrauchsquote", "Strom", "Eigenverbrauchsquote",
            "lokal genutzter Solarstrom / lokal erzeugter Solarstrom", "%",
        ),
        KennzahlDefinition(
            "notstromautonomie", "Strom", "Notstromautonomie",
            "nutzbare gespeicherte Energie / kritischer Leistungsbedarf", "h",
            prioritaet=2, pilotziel="mindestens 24 Stunden (VORLAEUFIGES PLANZIEL)",
        ),
        KennzahlDefinition(
            "waermeautarkie", "Waerme", "Waermeautarkie",
            "lokal gedeckter Waermebedarf / gesamter Waermebedarf", "%",
        ),
        KennzahlDefinition(
            "wasserautarkie", "Wasser", "Wasserautarkie",
            "sicher lokal bereitgestelltes Wasser / Gesamtwasserbedarf", "%",
        ),
        KennzahlDefinition(
            "trinkwasserreserve", "Wasser", "Trinkwasserreserve",
            "nutzbares Trinkwasser / taeglicher Mindestbedarf", "d",
            prioritaet=3, pilotziel="mindestens 3 Tage (VORLAEUFIGES PLANZIEL)",
        ),
        KennzahlDefinition(
            "ernaehrungsautarkie", "Nahrung", "Ernaehrungsautarkie",
            "lokal gedeckter Nahrungsbedarf / Gesamtbedarf", "%",
        ),
        KennzahlDefinition(
            "lebensmittelreserve", "Nahrung", "Lebensmittelreserve",
            "verfuegbare Lebensmittel / taeglicher Mindestbedarf", "d",
        ),
        KennzahlDefinition(
            "offlinefaehigkeit", "IT", "Offlinefaehigkeit",
            "offline nutzbare kritische Funktionen / alle kritischen Funktionen", "%",
            prioritaet=4,
            pilotziel="100 % der als unverzichtbar definierten Funktionen (PLANZIEL)",
        ),
        KennzahlDefinition(
            "wiederherstellungszeit", "IT", "Wiederherstellungszeit",
            "Zeit bis zur Wiederherstellung kritischer Funktionen", "min",
            richtung=RICHTUNG_NIEDRIGER,
        ),
        KennzahlDefinition(
            "lokale_reparaturfaehigkeit", "Reparatur", "Lokale Reparaturfaehigkeit",
            "lokal reparierbare Defekte / untersuchte Defekte", "%",
        ),
        KennzahlDefinition(
            "materialunabhaengigkeit", "Ressourcen", "Materialunabhaengigkeit",
            "lokal wiederverwendete oder gewonnene Materialien / Materialbedarf", "%",
        ),
        KennzahlDefinition(
            "kritische_versorgungssicherheit", "Versorgung",
            "Kritische Versorgungssicherheit",
            "tatsaechlich gedeckte kritische Bedarfsmenge / erforderliche Bedarfsmenge",
            "%", prioritaet=1, pilotziel="100 % (PLANZIEL)",
        ),
        KennzahlDefinition(
            "lieferantenabhaengigkeit", "Kooperation", "Lieferantenabhaengigkeit",
            "Anteil des groessten externen Lieferanten am Gesamtbezug", "%",
            richtung=RICHTUNG_NIEDRIGER,
        ),
    )
}

#: Die 5 priorisierten Startkennzahlen (Alsfeld-Pilot, PLANZIELE).
PILOT_PRIORITAETEN: dict[int, str] = {
    d.prioritaet: d.metric_id
    for d in KENNZAHL_REGISTRY.values()
    if d.prioritaet is not None
}


def kenne(metric_id: str) -> KennzahlDefinition:
    """Registry-Zugang mit fail-closed Pruefung der metric_id."""
    if not isinstance(metric_id, str) or not metric_id:
        raise AutarkyKennzahlError("metric_id muss ein nicht-leerer String sein")
    definition = KENNZAHL_REGISTRY.get(metric_id)
    if definition is None:
        raise AutarkyKennzahlError(f"unbekannte metric_id: {metric_id!r}")
    return definition


def _parse_utc(value: object) -> Optional[datetime]:
    if not isinstance(value, str) or not value:
        return None
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        return None
    return parsed


def _dauer_sekunden(period_start: object, period_end: object) -> Optional[float]:
    start = _parse_utc(period_start)
    end = _parse_utc(period_end)
    if start is None or end is None or end < start:
        return None
    return (end - start).total_seconds()


def validiere_messung(messung: object) -> list[str]:
    """Pruefe EINEN Messantrag gegen den VOLLSTAENDIGEN Messvertrag.

    Fail-closed: Rueckgabe ist die Problemliste; eine leere Liste
    bedeutet gueltig. Fehlende Daten sind Probleme, NIEMALS 0-Werte.
    """
    if not isinstance(messung, Mapping):
        return ["messung muss ein Mapping (dict) sein"]
    probleme: list[str] = []
    for feld in MESSFELDER:
        if feld not in messung:
            probleme.append(f"PFLICHTFELD_FEHLT: {feld}")
    if probleme:
        return probleme  # fehlende Felder zuerst, keine Teilpruefung

    metric_id = messung["metric_id"]
    if not isinstance(metric_id, str) or metric_id not in KENNZAHL_REGISTRY:
        probleme.append(f"METRIC_UNBEKANNT: {metric_id!r}")
    else:
        definition = KENNZAHL_REGISTRY[metric_id]
        if messung["unit"] != definition.einheit:
            probleme.append(
                f"EINHEIT_FALSCH: {messung['unit']!r} != {definition.einheit!r}"
            )

    grenze = messung["systemgrenze"]
    if not isinstance(grenze, str) or not grenze.strip():
        probleme.append("SYSTEMGRENZE_FEHLT (GRENZE_PFLICHT)")

    dauer = _dauer_sekunden(messung["period_start"], messung["period_end"])
    if dauer is None:
        probleme.append("ZEITRAUM_UNGUELTIG (ISO-8601, start <= end, mit Zeitzone)")
    elif dauer <= 0:
        probleme.append("ZEITRAUM_LEER (Dauer muss positiv sein)")

    quelle = messung["quelle"]
    if not isinstance(quelle, str) or not quelle.strip():
        probleme.append("QUELLE_FEHLT (Wert ohne Quelle = NICHT_GEPRUEFT)")

    wert = messung["messwert"]
    if isinstance(wert, bool) or not isinstance(wert, (int, float)):
        probleme.append("MESSWERT_NICHT_NUMERISCH")
    elif not math.isfinite(float(wert)) or float(wert) < 0:
        probleme.append("MESSWERT_UNGUELTIG (endlich und nicht-negativ)")

    unsicherheit = messung["messunsicherheit"]
    if isinstance(unsicherheit, bool) or not isinstance(unsicherheit, (int, float)):
        probleme.append("MESSUNSICHERHEIT_NICHT_NUMERISCH")
    elif not math.isfinite(float(unsicherheit)) or float(unsicherheit) < 0:
        probleme.append("MESSUNSICHERHEIT_UNGUELTIG (endlich und nicht-negativ)")

    kalibrierung = messung["kalibrierungs_status"]
    if kalibrierung not in KALIBRIERUNGS_STATUSSE:
        probleme.append(
            f"KALIBRIERUNGS_STATUS_UNGUELTIG: {kalibrierung!r} "
            f"(erlaubt: {', '.join(KALIBRIERUNGS_STATUSSE)})"
        )

    evidenz = messung["evidenz_hash"]
    if not isinstance(evidenz, str) or len(evidenz) != 64:
        probleme.append("EVIDENZ_HASH_UNGUELTIG (64 Hex-Zeichen, SHA-256)")
    else:
        try:
            bytes.fromhex(evidenz)
        except ValueError:
            probleme.append("EVIDENZ_HASH_KEIN_HEX")

    return probleme


def bewerte_kennzahl(metric_id: str,
                     messung: Optional[Mapping[str, Any]] = None,
                     fehlend: Optional[str] = None) -> dict[str, Any]:
    """Bewerte EINE Kennzahl: REUSE assess_indicator, erweitert um den
    AUTARKY-KPI-Messvertrag (systemgrenze, unsicherheit, kalibrierung,
    evidenz_hash). Ohne Antrag: NICHT_GEPRUEFT, NIEMALS 0."""
    definition = kenne(metric_id)
    basis = {
        "metric_id": definition.metric_id,
        "bereich": definition.bereich,
        "name": definition.name,
        "formel": definition.formel,
        "einheit": definition.einheit,
        "richtung": definition.richtung,
    }
    indicator = IndicatorDefinition(
        key=definition.metric_id,
        area=Area.AUTARKIE,
        question=definition.name,
        unit=definition.einheit,
        scope=MeasurementScope.LOCAL_ENVIRONMENT,
    )
    if messung is not None:
        probleme = validiere_messung(dict(messung))
        if messung.get("metric_id") != definition.metric_id:
            probleme.append(f"METRIC_ID_ABWEICHEND: erwartet {definition.metric_id!r}")
        if probleme:
            return {**basis, "status": IndicatorStatus.NICHT_GEPRUEFT.value,
                    "probleme": probleme, "messwert": None}
        claim = MeasurementClaim(
            value=float(messung["messwert"]),
            unit=definition.einheit,
            evidence=EvidenceBundle(
                source=str(messung["quelle"]),
                method=str(messung["kalibrierungs_status"]),
                period_start=str(messung["period_start"]),
                period_end=str(messung["period_end"]),
                reference=str(messung["evidenz_hash"]),
            ),
        )
        ergebnis = assess_indicator(indicator, claim)
        ergebnis["metric_id"] = ergebnis.pop("key")
        ergebnis["systemgrenze"] = str(messung["systemgrenze"])
        ergebnis["messunsicherheit"] = float(messung["messunsicherheit"])
        ergebnis["kalibrierungs_status"] = str(messung["kalibrierungs_status"])
        ergebnis["evidenz_hash"] = str(messung["evidenz_hash"])
        ergebnis["bewertung"] = "GEMESSEN_LAUT_VERTRAG"
        ergebnis["grenzen"] = (
            "BELEGT ist Beleg-Nachweis, kein Wahrheitsbeweis; "
            "GEMESSEN != GEPRUEFT_AM_SYSTEM, EVIDENZ != WAHRHEIT"
        )
        return ergebnis
    if fehlend is not None:
        ergebnis = assess_indicator(indicator, UnavailableClaim(reason=fehlend))
        ergebnis["metric_id"] = ergebnis.pop("key")
        return ergebnis
    ergebnis = assess_indicator(indicator, None)
    ergebnis["metric_id"] = ergebnis.pop("key")
    return ergebnis


def verbesserung_verifizieren(vorher: Mapping[str, Any],
                              nachher: Mapping[str, Any],
                              kritische_versorgung_erhalten: bool,
                              ressourcen_bedacht: bool = True,
                              abhaengigkeit_nicht_nur_verlagert: bool = False) -> dict[str, Any]:
    """Sechs Betreiber-Tore fuer VERIFIZIERT (alle muessen bestehen).

    1. Ausgangs- und Endwert tatsaechlich gemessen (beide Vertrags-gueltig).
    2. Messzeitraum (Dauer) und Systemgrenzen vergleichbar.
    3. Kritische Versorgung erhalten bleibt.
    4. Verbesserung groesser als die relevante Messunsicherheit.
    5. Umwelt-/Ressourcenfolgen bedacht und dokumentiert.
    6. Abhaengigkeit nicht nur verlagert (Begruendung verlangt).
    Ein nicht erfuelltes Tor -> NICHT_VERIFIZIERT mit Begruendung.
    """
    probleme: list[str] = []
    p_vorher = validiere_messung(dict(vorher))
    p_nachher = validiere_messung(dict(nachher))
    if p_vorher:
        probleme.append("VORHER_NICHT_VERTRAGSKONFORM: " + "; ".join(p_vorher))
    if p_nachher:
        probleme.append("NACHHER_NICHT_VERTRAGSKONFORM: " + "; ".join(p_nachher))
    if p_vorher or p_nachher:
        return {"status": "NICHT_VERIFIZIERT", "tore": probleme,
                "delta": None, "richtung": None}

    if vorher["metric_id"] != nachher["metric_id"]:
        probleme.append("METRIC_ID_VERSCHIEDEN (nicht vergleichbar)")
    if str(vorher["systemgrenze"]) != str(nachher["systemgrenze"]):
        probleme.append("SYSTEMGRENZE_VERSCHIEDEN (GRENZE_GLEICH-Pflicht)")
    dauer_vorher = _dauer_sekunden(vorher["period_start"], vorher["period_end"])
    dauer_nachher = _dauer_sekunden(nachher["period_start"], nachher["period_end"])
    if dauer_vorher is None or dauer_nachher is None or dauer_vorher != dauer_nachher:
        probleme.append("MESSZEITRAUM_NICHT_VERGLEICHBAR (gleiche Dauer noetig)")
    if not kritische_versorgung_erhalten:
        probleme.append("KRITISCHE_VERSORGUNG_NICHT_ERHALTEN (LIFE_FIRST)")
    if not ressourcen_bedacht:
        probleme.append("RESSOURCENFOLGEN_NICHT_DOKUMENTIERT (RESOURCE_MINIMUM)")
    if not abhaengigkeit_nicht_nur_verlagert:
        probleme.append(
            "ABHAENGIGKEIT_MOEGLICHERWEIS_NUR_VERLAGERT "
            "(Attestierung fehlt; fail-closed)"
        )
    if probleme:
        return {"status": "NICHT_VERIFIZIERT", "tore": probleme,
                "delta": None, "richtung": None}

    definition = kenne(str(nachher["metric_id"]))
    wert_vorher = float(vorher["messwert"])
    wert_nachher = float(nachher["messwert"])
    relevante_unsicherheit = max(
        float(vorher["messunsicherheit"]), float(nachher["messunsicherheit"])
    )
    if definition.richtung == RICHTUNG_HOECHER:
        delta = wert_nachher - wert_vorher
    else:
        delta = wert_vorher - wert_nachher
    if delta <= 0:
        probleme.append("KEINE_VERBESSERUNG (Delta <= 0)")
    elif delta <= relevante_unsicherheit:
        probleme.append(
            f"VERBESSERUNG_IN_MESSUNSICHERHEIT (Delta {delta} <= Unsicherheit "
            f"{relevante_unsicherheit})"
        )
    if probleme:
        return {"status": "NICHT_VERIFIZIERT", "tore": probleme,
                "delta": round(delta, 6), "richtung": definition.richtung}
    return {
        "status": "VERIFIZIERT",
        "tore": [],
        "delta": round(delta, 6),
        "richtung": definition.richtung,
        "einheit": definition.einheit,
        "relevant_messunsicherheit": relevante_unsicherheit,
        "grenzen": (
            "VERIFIZIERT gilt NUR fuer diese Systemgrenze und diesen "
            "Messzeitraum; VERIFIZIERT != ALLGEMEINGUELTIG, "
            "GEMESSEN != VORHERSAGE"
        ),
    }


def spezifikation(messungen: Optional[Mapping[str, Any]] = None) -> dict[str, Any]:
    """Maschinenlesbare AUTARKY-KPI-Spezifikation (V1.0).

    Ohne Messungen: alle Kennzahlen null, measurement_status UNKNOWN,
    verified_real_world_improvement False (Nichts behaupten). Mit
    Messungen: nur vertragsgueltige Werte werden ausgegeben, alles
    andere bleibt null und wird gezaehlt.
    """
    metrics: dict[str, Any] = {mid: None for mid in KENNZAHL_REGISTRY}
    probleme_zaehler = 0
    if messungen is not None:
        if not isinstance(messungen, Mapping):
            raise AutarkyKennzahlError("messungen muss ein Mapping sein")
        for metric_id in messungen:
            kenne(metric_id)  # fail-closed gegen unbekannte ids
        for metric_id, eintrag in messungen.items():
            ergebnis = bewerte_kennzahl(metric_id, messung=eintrag)
            if ergebnis["status"] == IndicatorStatus.BELEGT.value:
                metrics[metric_id] = ergebnis["value"]
            else:
                probleme_zaehler += 1
    if all(wert is not None for wert in metrics.values()):
        mess_status = "GEMESSEN"
    elif any(wert is not None for wert in metrics.values()):
        mess_status = "TEILWEISE_GEMESSEN"
    else:
        mess_status = "UNKNOWN"
    return {
        "system": "V91-MAX-BEST",
        "module": MODUL,
        "version": VERSION,
        "status": "SPECIFIED",
        "principles": list(GRUNDSAETZE),
        "metrics": metrics,
        "n_kennzahlen_definiert": len(KENNZAHL_REGISTRY),
        "n_pilotprioritaeten": len(PILOT_PRIORITAETEN),
        "messprobleme_gezaehlt": probleme_zaehler,
        "measurement_status": mess_status,
        "verified_real_world_improvement": False,
        "grenzen": (
            "SPECIFIED != INSTALLED != RUNNING; ZIELE_SIND_PLANZIELE != IST; "
            "UNKNOWN wird NIE automatisch null; WIRKUNG AUSSEN UNKNOWN"
        ),
    }


def _fixture_selbstpruefung() -> None:
    """Self-Check mit reinen Fixture-Werten (KEINE System-Messwerte)."""
    if len(KENNZAHL_REGISTRY) != 14:
        raise AutarkyKennzahlError("SELF_CHECK_FEHLER: erwartet 14 Kennzahlen")
    if sorted(PILOT_PRIORITAETEN) != [1, 2, 3, 4, 5]:
        raise AutarkyKennzahlError("SELF_CHECK_FEHLER: Pilotprioritaeten 1..5")
    for metric_id, definition in KENNZAHL_REGISTRY.items():
        if not definition.formel or not definition.einheit:
            raise AutarkyKennzahlError(f"SELF_CHECK_FEHLER: {metric_id} unvollstaendig")
        if definition.prioritaet is not None and not definition.pilotziel:
            raise AutarkyKennzahlError(
                f"SELF_CHECK_FEHLER: {metric_id} Prioritaet ohne PLANZIEL"
            )
    beispielmessung = {
        "metric_id": "kritische_versorgungssicherheit",
        "unit": "%",
        "systemgrenze": "fixture: beispiel-grenze",
        "period_start": "2026-12-01T00:00:00+00:00",
        "period_end": "2026-12-31T00:00:00+00:00",
        "quelle": "fixture quelle",
        "messwert": 99.5,
        "messunsicherheit": 0.5,
        "kalibrierungs_status": "KALIBRIERT",
        "evidenz_hash": "ab" * 32,
    }
    probleme = validiere_messung(beispielmessung)
    if probleme:
        raise AutarkyKennzahlError("SELF_CHECK_FEHLER: " + "; ".join(probleme))
    ergebnis = bewerte_kennzahl("kritische_versorgungssicherheit",
                                messung=beispielmessung)
    if ergebnis["status"] != "BELEGT" or ergebnis["value"] != 99.5:
        raise AutarkyKennzahlError("SELF_CHECK_FEHLER: bewerte_kennzahl")
    ohne_daten = bewerte_kennzahl("trinkwasserreserve")
    if ohne_daten["status"] != "NICHT_GEPRUEFT":
        raise AutarkyKennzahlError("SELF_CHECK_FEHLER: UNKNOWN != PASS verletzt")
    spec = spezifikation()
    if spec["measurement_status"] != "UNKNOWN" or \
            any(wert is not None for wert in spec["metrics"].values()):
        raise AutarkyKennzahlError("SELF_CHECK_FEHLER: leere Spezifikation")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Autarkie-Kennzahlen-Register AUTARKY-KPI V1.0 (nur definierend/pruefend)"
    )
    parser.add_argument("--spezifikation", action="store_true",
                        help="maschinenlesbare Spezifikation ausgeben (alle Werte nur mit Messungen)")
    parser.add_argument("--messung-datei",
                        help="JSON-Datei mit Messungen {metric_id: messung}")
    parser.add_argument("--self-check", action="store_true",
                        help="Fixture-Selbstpruefung ohne Systemdaten")
    args = parser.parse_args(argv)

    if args.self_check:
        try:
            _fixture_selbstpruefung()
        except AutarkyKennzahlError as exc:
            print(f"SELF_CHECK_FEHLER: {exc}", file=sys.stderr)
            return 1
        print(json.dumps({"self_check": "PASS", "echter_bestand": "NICHT_GEPRUEFT"},
                         sort_keys=True))
        return 0

    messungen: Optional[dict[str, Any]] = None
    if args.messung_datei:
        try:
            with open(args.messung_datei, encoding="utf-8") as handle:
                messungen = json.load(handle)
        except (OSError, ValueError) as exc:
            print(f"MESSDATEI_UNGUELTIG: {exc}", file=sys.stderr)
            return 2
    if args.spezifikation or messungen is None:
        print(json.dumps(spezifikation(messungen), sort_keys=True, ensure_ascii=False))
        return 0
    berichte = {}
    for metric_id, messung in (messungen or {}).items():
        berichte[metric_id] = bewerte_kennzahl(metric_id, messung=messung)
    print(json.dumps(berichte, sort_keys=True, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
