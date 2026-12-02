"""Evidence-first storage assessment for V91.

stdlib-only. No external data is inferred: every cost, lifetime, energy and
recycling figure is an input and keeps its own evidence status.
"""
from __future__ import annotations

import argparse
import csv
from dataclasses import asdict, dataclass, field
import datetime as dt
import io
import json
import math
from pathlib import Path
from typing import Literal

SCHEMA_VERSION = "v91-storage-assessment-1.5"
MAX_LIFETIME_YEARS = 200.0
MAX_NUMBER = 1e15

EvidenceStatus = Literal["BELEGT", "ANNAHME", "NICHT_GEPRUEFT"]
EcoStatus = Literal["ZULAESSIG", "EINGESCHRAENKT", "NICHT_GEPRUEFT"]
Group = Literal["NACHGEWIESEN", "VORLAEUFIG", "NICHT_BEWERTBAR"]


class ValidationError(ValueError):
    """Invalid or insufficient input; evaluation fails closed."""


def finite_number(value: object, name: str, *, minimum: float = 0.0) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValidationError(f"{name}: endliche Zahl erwartet")
    number = float(value)
    if not math.isfinite(number) or abs(number) > MAX_NUMBER or number < minimum:
        raise ValidationError(f"{name}: Wert ausserhalb des zulaessigen Bereichs")
    return number


def iso_date(value: str) -> str:
    try:
        parsed = dt.date.fromisoformat(value)
    except (TypeError, ValueError) as exc:
        raise ValidationError(f"Ungueltiges ISO-Datum: {value!r}") from exc
    if parsed.isoformat() != value:
        raise ValidationError(f"ISO-Datum muss JJJJ-MM-TT sein: {value!r}")
    return value


@dataclass(frozen=True)
class Evidence:
    evidence_id: str
    source: str
    date: str

    def __post_init__(self) -> None:
        if not self.evidence_id.strip() or not self.source.strip():
            raise ValidationError("Nachweis-ID und Quelle duerfen nicht leer sein")
        iso_date(self.date)


@dataclass(frozen=True)
class CostProfile:
    """Lebenszykluskosten in EUR; jede Position wird genau einmal erfasst."""
    investment_eur: float | None = None
    replacement_eur: float | None = None
    maintenance_eur: float | None = None
    end_of_life_eur: float | None = None
    verified_recycling_credit_eur: float | None = None
    status: EvidenceStatus = "NICHT_GEPRUEFT"
    evidence: Evidence | None = None

    def __post_init__(self) -> None:
        for name in ("investment_eur", "replacement_eur", "maintenance_eur",
                     "end_of_life_eur", "verified_recycling_credit_eur"):
            value = getattr(self, name)
            if value is not None:
                finite_number(value, name)
        if self.status not in ("BELEGT", "ANNAHME", "NICHT_GEPRUEFT"):
            raise ValidationError("Ungueltiger Kosten-Evidenzstatus")
        if self.status == "BELEGT":
            required = (self.investment_eur, self.replacement_eur,
                        self.maintenance_eur, self.end_of_life_eur)
            if any(v is None for v in required) or self.evidence is None:
                raise ValidationError("Belegte Kosten benoetigen alle Kostenpositionen und einen Nachweis")
            if self.verified_recycling_credit_eur is not None and self.evidence is None:
                raise ValidationError("Recyclinggutschrift benoetigt einen Nachweis")

    def gross_total_eur(self) -> float | None:
        values = (self.investment_eur, self.replacement_eur,
                  self.maintenance_eur, self.end_of_life_eur)
        if any(v is None for v in values):
            return None
        return sum(float(v) for v in values)

    def net_total_eur(self) -> float | None:
        gross = self.gross_total_eur()
        if gross is None:
            return None
        # Credits are deducted only when separately evidenced.
        credit = self.verified_recycling_credit_eur or 0.0
        return max(0.0, gross - credit)


@dataclass(frozen=True)
class RecyclingProfile:
    recoverable_mass_fraction: float | None = None
    status: EvidenceStatus = "NICHT_GEPRUEFT"
    material_scope: str = ""
    process: str = ""
    evidence: Evidence | None = None

    def __post_init__(self) -> None:
        if self.recoverable_mass_fraction is not None:
            fraction = finite_number(self.recoverable_mass_fraction, "recoverable_mass_fraction")
            if fraction > 1.0:
                raise ValidationError("Wiedergewinnungsquote muss zwischen 0 und 1 liegen")
        if self.status not in ("BELEGT", "ANNAHME", "NICHT_GEPRUEFT"):
            raise ValidationError("Ungueltiger Recyclingstatus")
        if self.status == "BELEGT":
            if (self.recoverable_mass_fraction is None or self.evidence is None
                    or not self.material_scope.strip() or not self.process.strip()):
                raise ValidationError(
                    "Belegte Wiedergewinnung benoetigt Quote, Materialumfang, Verfahren und Nachweis"
                )


@dataclass(frozen=True)
class StorageCandidate:
    candidate_id: str
    storage_type: str
    existing_or_previously_disturbed_site: bool
    lifetime_years: float
    annual_delivered_kwh: float
    degradation_per_year: float
    technical_status: EvidenceStatus
    technical_evidence: Evidence | None
    eco_status: EcoStatus
    eco_review_reference: str = ""
    eco_habitats_checked: bool = False
    eco_species_water_checked: bool = False
    eco_soil_groundwater_checked: bool = False
    eco_decommissioning_checked: bool = False
    round_trip_efficiency: float | None = None
    material_kg: float | None = None
    lifecycle_emissions_kg_co2e: float | None = None
    water_initial_m3: float | None = None
    water_annual_m3: float | None = None
    costs: CostProfile = field(default_factory=CostProfile)
    recycling: RecyclingProfile = field(default_factory=RecyclingProfile)

    def __post_init__(self) -> None:
        if not self.candidate_id.strip() or not self.storage_type.strip():
            raise ValidationError("Kandidaten-ID und Speichertyp sind Pflicht")
        if type(self.existing_or_previously_disturbed_site) is not bool:
            raise ValidationError("Standortmerkmal muss boolesch sein")
        if self.technical_status not in ("BELEGT", "ANNAHME", "NICHT_GEPRUEFT"):
            raise ValidationError("Ungueltiger technischer Status")
        if self.eco_status not in ("ZULAESSIG", "EINGESCHRAENKT", "NICHT_GEPRUEFT"):
            raise ValidationError("Ungueltiger Oekostatus")
        lifetime = finite_number(self.lifetime_years, "lifetime_years", minimum=0.000001)
        if lifetime > MAX_LIFETIME_YEARS:
            raise ValidationError("Lebensdauer oberhalb der Modellgrenze")
        finite_number(self.annual_delivered_kwh, "annual_delivered_kwh")
        degradation = finite_number(self.degradation_per_year, "degradation_per_year")
        if degradation >= 1.0:
            raise ValidationError("Alterung muss kleiner als 1 sein")
        for name in ("round_trip_efficiency", "material_kg",
                     "lifecycle_emissions_kg_co2e", "water_initial_m3", "water_annual_m3"):
            value = getattr(self, name)
            if value is not None:
                checked = finite_number(value, name)
                if name == "round_trip_efficiency" and not (0.0 < checked <= 1.0):
                    raise ValidationError("Wirkungsgrad muss groesser 0 und maximal 1 sein")
        eco_flags = (self.eco_habitats_checked, self.eco_species_water_checked,
                     self.eco_soil_groundwater_checked, self.eco_decommissioning_checked)
        if any(type(flag) is not bool for flag in eco_flags):
            raise ValidationError("Oekologische Pruefmerkmale muessen echte boolesche Werte sein")
        if self.eco_status in ("ZULAESSIG", "EINGESCHRAENKT"):
            if not all(eco_flags) or not self.eco_review_reference.strip():
                raise ValidationError("Oekologische Einstufung benoetigt vier Pruefungen und Dokumentreferenz")
        if self.technical_status == "BELEGT" and self.technical_evidence is None:
            raise ValidationError("Technisch belegter Kandidat benoetigt einen Nachweis")
        if self.costs.verified_recycling_credit_eur is not None and self.recycling.status != "BELEGT":
            raise ValidationError("Recyclinggutschrift nur mit separat belegter Wiedergewinnung zulaessig")

    def lifetime_delivered_energy_kwh(self) -> float:
        """Geometrische Reihe; annual_delivered_kwh ist bereits Netto-Abgabe."""
        full_years = int(math.floor(self.lifetime_years))
        fraction = self.lifetime_years - full_years
        q = 1.0 - self.degradation_per_year
        if self.degradation_per_year == 0.0:
            total = self.annual_delivered_kwh * self.lifetime_years
        else:
            full = self.annual_delivered_kwh * (1.0 - q ** full_years) / (1.0 - q)
            tail = self.annual_delivered_kwh * q ** full_years * fraction
            total = full + tail
        return finite_number(total, "lifetime_delivered_energy_kwh")

    def cost_per_delivered_kwh(self) -> float | None:
        total = self.costs.net_total_eur()
        energy = self.lifetime_delivered_energy_kwh()
        if total is None or energy <= 0.0:
            return None
        return total / energy

    def evaluation_group(self) -> Group:
        if self.technical_status == "NICHT_GEPRUEFT" or self.eco_status == "NICHT_GEPRUEFT":
            return "NICHT_BEWERTBAR"
        if self.eco_status == "EINGESCHRAENKT":
            return "VORLAEUFIG"
        if self.technical_status != "BELEGT":
            return "VORLAEUFIG"
        if self.costs.status != "BELEGT" or self.recycling.status != "BELEGT":
            return "VORLAEUFIG"
        return "NACHGEWIESEN"


def rank_candidates(candidates: list[StorageCandidate]) -> dict[str, object]:
    ids = [c.candidate_id for c in candidates]
    if len(ids) != len(set(ids)):
        raise ValidationError("Kandidaten-IDs muessen eindeutig sein")

    group_rank = {"NACHGEWIESEN": 0, "VORLAEUFIG": 1, "NICHT_BEWERTBAR": 2}
    eco_rank = {"ZULAESSIG": 0, "EINGESCHRAENKT": 1, "NICHT_GEPRUEFT": 2}
    tech_rank = {"BELEGT": 0, "ANNAHME": 1, "NICHT_GEPRUEFT": 2}

    def key(c: StorageCandidate) -> tuple[object, ...]:
        energy = c.lifetime_delivered_energy_kwh()
        cost = c.cost_per_delivered_kwh()
        return (group_rank[c.evaluation_group()],
                0 if c.existing_or_previously_disturbed_site else 1,
                eco_rank[c.eco_status], tech_rank[c.technical_status],
                -energy, cost if cost is not None else math.inf, c.candidate_id)

    ordered = sorted(candidates, key=key)
    groups: dict[str, list[dict[str, object]]] = {
        "NACHGEWIESEN": [], "VORLAEUFIG": [], "NICHT_BEWERTBAR": []
    }
    for c in ordered:
        group = c.evaluation_group()
        groups[group].append({
            "candidate_id": c.candidate_id,
            "storage_type": c.storage_type,
            "group": group,
            "technical_status": c.technical_status,
            "eco_status": c.eco_status,
            "lifetime_delivered_kwh": c.lifetime_delivered_energy_kwh(),
            "gross_lifecycle_cost_eur": c.costs.gross_total_eur(),
            "net_lifecycle_cost_eur": c.costs.net_total_eur(),
            "eur_per_delivered_kwh": c.cost_per_delivered_kwh(),
            "recycling_status": c.recycling.status,
            "recoverable_mass_fraction": c.recycling.recoverable_mass_fraction,
            "water_initial_m3": c.water_initial_m3,
            "water_annual_m3": c.water_annual_m3,
            "material_kg": c.material_kg,
        })

    totals: dict[str, object] = {}
    for group in ("NACHGEWIESEN", "VORLAEUFIG"):
        rows = groups[group]
        def complete_sum(field_name: str) -> dict[str, object]:
            vals = [row[field_name] for row in rows]
            missing = sum(v is None for v in vals)
            return {"value": None if missing else round(sum(vals), 4),
                    "status": "NICHT_VOLLSTAENDIG" if missing else "VOLLSTAENDIG",
                    "missing_count": missing, "candidate_count": len(vals)}
        totals[group] = {
            "count": len(rows),
            "lifetime_delivered_kwh": complete_sum("lifetime_delivered_kwh"),
            "gross_lifecycle_cost_eur": complete_sum("gross_lifecycle_cost_eur"),
            "net_lifecycle_cost_eur": complete_sum("net_lifecycle_cost_eur"),
            "material_kg": complete_sum("material_kg"),
        }
    return {"schema_version": SCHEMA_VERSION, "groups": groups, "totals": totals}


def export_csv(candidates: list[StorageCandidate]) -> str:
    """JSON payload per row keeps nested evidence and missing values lossless."""
    output = io.StringIO()
    writer = csv.DictWriter(output, fieldnames=("schema_version", "candidate_json"),
                            lineterminator="\n")
    writer.writeheader()
    for candidate in sorted(candidates, key=lambda item: item.candidate_id):
        payload = asdict(candidate)
        writer.writerow({"schema_version": SCHEMA_VERSION,
                         "candidate_json": json.dumps(payload, ensure_ascii=False,
                                                      separators=(",", ":"), sort_keys=True)})
    return output.getvalue()


def _evidence_from_payload(value: dict[str, object] | None) -> Evidence | None:
    if value is None:
        return None
    return Evidence(**value)


def _candidate_from_payload(payload: dict[str, object]) -> StorageCandidate:
    try:
        costs_raw = payload.pop("costs")
        recycling_raw = payload.pop("recycling")
        if not isinstance(costs_raw, dict) or not isinstance(recycling_raw, dict):
            raise TypeError("nested profiles must be objects")
        costs_raw["evidence"] = _evidence_from_payload(costs_raw.get("evidence"))
        recycling_raw["evidence"] = _evidence_from_payload(recycling_raw.get("evidence"))
        payload["technical_evidence"] = _evidence_from_payload(payload.get("technical_evidence"))
        payload["costs"] = CostProfile(**costs_raw)
        payload["recycling"] = RecyclingProfile(**recycling_raw)
        return StorageCandidate(**payload)
    except (KeyError, TypeError, ValueError) as exc:
        raise ValidationError(f"Ungueltiger Kandidaten-Datensatz: {exc}") from exc


def import_csv(source: str) -> list[StorageCandidate]:
    """Strict CSV round-trip into validated domain objects; no silent coercion."""
    reader = csv.DictReader(io.StringIO(source))
    if reader.fieldnames != ["schema_version", "candidate_json"]:
        raise ValidationError("CSV-Header entspricht nicht dem exakten V1.5-Schema")
    result: list[StorageCandidate] = []
    for line, row in enumerate(reader, 2):
        if None in row or row.get("schema_version") != SCHEMA_VERSION:
            raise ValidationError(f"Zeile {line}: ungueltige Spalten oder Schema-Version")
        try:
            payload = json.loads(row["candidate_json"])
        except (TypeError, json.JSONDecodeError) as exc:
            raise ValidationError(f"Zeile {line}: ungueltiges JSON") from exc
        if not isinstance(payload, dict) or not isinstance(payload.get("candidate_id"), str):
            raise ValidationError(f"Zeile {line}: ungueltiger Kandidaten-Datensatz")
        result.append(_candidate_from_payload(payload))
    return result


def cli(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="V91 Speicherbewertung V1.5")
    parser.add_argument("--csv", required=True, help="Eingabe-CSV")
    parser.add_argument("--format", choices=("json",), default="json")
    args = parser.parse_args(argv)
    records = import_csv(Path(args.csv).read_text(encoding="utf-8"))
    print(json.dumps({"schema_version": SCHEMA_VERSION, "records": records},
                     ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(cli())
