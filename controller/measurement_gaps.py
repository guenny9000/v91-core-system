"""
V91-SYSTEM-HEADER (AGATHON-SEALED v2.4)
---------------------------------------------------------------------
STATUS: ACTIVE | VERIFICATION: REQUIRED (CLAIM != EVIDENCE)
AXIOM: Schöpfung dient dem Erhalt, der Regeneration und der Zukunft.
---------------------------------------------------------------------
Deterministic, read-only measurement-gap assessment.

This module assesses whether declared metric requirements have current,
usable evidence. It does not collect data, infer values, create permissions,
or activate adapters. Missing or unusable evidence remains explicitly open.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from enum import Enum
import math
from typing import Iterable


ALLOWED_SOURCE_TYPES = frozenset(
    {
        "DIRECT_SENSOR",
        "DIRECT_SYSTEM_API",
        "EXTERNAL_DATA",
        "CALCULATED",
        "ESTIMATED",
        "MANUAL_ENTRY",
        "SYNTHETIC",
    }
)


class GapStatus(str, Enum):
    COVERED = "COVERED"
    MISSING = "MISSING"
    STALE = "STALE"
    CONFLICT = "CONFLICT"
    QUARANTINE = "QUARANTINE"
    UNIT_MISMATCH = "UNIT_MISMATCH"
    UNVERIFIABLE = "UNVERIFIABLE"


@dataclass(frozen=True)
class MetricRequirement:
    metric_id: str
    unit: str
    max_age_seconds: float

    def __post_init__(self) -> None:
        if not isinstance(self.metric_id, str) or not self.metric_id.strip():
            raise ValueError("metric_id must be a non-empty string")
        if not isinstance(self.unit, str) or not self.unit.strip():
            raise ValueError("unit must be a non-empty string")
        if isinstance(self.max_age_seconds, bool) or not isinstance(
            self.max_age_seconds, (int, float)
        ):
            raise ValueError("max_age_seconds must be finite and positive")
        try:
            age_limit = float(self.max_age_seconds)
        except (OverflowError, TypeError, ValueError) as exc:
            raise ValueError("max_age_seconds must be finite and positive") from exc
        if not math.isfinite(age_limit) or age_limit <= 0:
            raise ValueError("max_age_seconds must be finite and positive")


@dataclass(frozen=True)
class MeasurementEvidence:
    metric_id: str
    unit: str
    observed_at: str
    quality_state: str
    source_type: str
    source_id: str

    def __post_init__(self) -> None:
        for name in (
            "metric_id",
            "unit",
            "observed_at",
            "quality_state",
            "source_type",
            "source_id",
        ):
            value = getattr(self, name)
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"{name} must be a non-empty string")
        if self.source_type not in ALLOWED_SOURCE_TYPES:
            raise ValueError("source_type is not in the V91 provenance vocabulary")


@dataclass(frozen=True)
class GapAssessment:
    metric_id: str
    required_unit: str
    status: GapStatus
    reason: str


def _parse_aware_timestamp(value: str) -> datetime | None:
    try:
        parsed = datetime.fromisoformat(
            value[:-1] + "+00:00" if value.endswith("Z") else value
        )
    except ValueError:
        return None
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        return None
    return parsed.astimezone(timezone.utc)


def assess_measurement_gaps(
    requirements: Iterable[MetricRequirement],
    evidence: Iterable[MeasurementEvidence],
    *,
    now: datetime,
) -> list[GapAssessment]:
    """Return one deterministic status per requirement; never fill a gap."""
    if not isinstance(now, datetime) or now.tzinfo is None or now.utcoffset() is None:
        raise ValueError("now must be a timezone-aware datetime")
    current = now.astimezone(timezone.utc)

    requirement_list = list(requirements)
    evidence_list = list(evidence)
    if any(not isinstance(item, MetricRequirement) for item in requirement_list):
        raise TypeError("requirements must contain MetricRequirement values")
    if any(not isinstance(item, MeasurementEvidence) for item in evidence_list):
        raise TypeError("evidence must contain MeasurementEvidence values")

    metric_ids = [item.metric_id for item in requirement_list]
    if len(metric_ids) != len(set(metric_ids)):
        raise ValueError("requirements must not contain duplicate metric_id values")

    by_metric: dict[str, list[MeasurementEvidence]] = {}
    for item in evidence_list:
        by_metric.setdefault(item.metric_id, []).append(item)

    assessments: list[GapAssessment] = []
    for requirement in requirement_list:
        matches = by_metric.get(requirement.metric_id, [])
        if not matches:
            status, reason = GapStatus.MISSING, "no evidence supplied"
        elif len(matches) != 1:
            status, reason = (
                GapStatus.CONFLICT,
                "multiple evidence records require reconciliation",
            )
        else:
            item = matches[0]
            timestamp = _parse_aware_timestamp(item.observed_at)
            if timestamp is None:
                status, reason = (
                    GapStatus.UNVERIFIABLE,
                    "observation timestamp is invalid or timezone-naive",
                )
            elif timestamp > current:
                status, reason = (
                    GapStatus.UNVERIFIABLE,
                    "observation timestamp is in the future",
                )
            elif item.unit != requirement.unit:
                status, reason = (
                    GapStatus.UNIT_MISMATCH,
                    "evidence unit does not match required unit",
                )
            elif item.quality_state != "VALID" or item.source_type == "SYNTHETIC":
                status, reason = (
                    GapStatus.QUARANTINE,
                    "evidence is not accepted as a valid live measurement",
                )
            elif (current - timestamp).total_seconds() > requirement.max_age_seconds:
                status, reason = (
                    GapStatus.STALE,
                    "evidence exceeds the permitted age",
                )
            else:
                status, reason = (
                    GapStatus.COVERED,
                    "one current, unit-matched VALID evidence record",
                )
        assessments.append(
            GapAssessment(
                metric_id=requirement.metric_id,
                required_unit=requirement.unit,
                status=status,
                reason=reason,
            )
        )
    return assessments
