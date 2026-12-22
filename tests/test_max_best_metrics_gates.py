"""Regression tests for MAX-BEST numerical evidence boundaries.

These tests use synthetic inputs. They do not establish real-world impact,
authorization, deployment readiness, or agent autonomy.
"""
import math
import pytest

from controller import max_best_rechner as metrics


@pytest.mark.parametrize("unknown", [None, "UNKNOWN", float("nan")])
def test_unknown_never_becomes_measured_success(unknown):
    result = metrics.effizienz(10, unknown)
    assert result == {"wert": None, "status": "NICHT_GEPRUEFT"}


def test_zero_baseline_does_not_create_infinite_improvement():
    result = metrics.nutzen_pro_aufwand(10, 0)
    assert result["status"] == "NICHT_GEPRUEFT"
    assert result["wert"] is None


@pytest.mark.parametrize("bad", [-0.01, 1.01, True, float("inf")])
def test_probability_domain_fails_closed(bad):
    with pytest.raises(metrics.MaxBestInputError):
        metrics.risiko(bad, 100)


def test_restrisiko_is_not_automatically_zero():
    assert metrics.restrisiko(100, 0.25)["wert"] == pytest.approx(75)
    assert metrics.restrisiko(100, None)["status"] == "NICHT_GEPRUEFT"


def test_missing_evidence_blocks_trust_score():
    result = metrics.vertrauen(None, 1, 1)
    assert result == {"wert": None, "status": "NICHT_GEPRUEFT"}


def test_calculated_score_is_not_a_verification_status():
    result = metrics.vertrauen(1, 1, 1)
    assert result["status"] == "BERECHNET"
    assert result["status"] != "BELEGT"
    assert result["status"] != "WIRKUNG_BESTAETIGT"


def test_mixed_report_preserves_unknown_count():
    report = metrics.berechne({
        "effizienz": {"nutzenleistung": 100, "aufwand": 20},
        "risiko": {"wahrscheinlichkeit": None, "schadenshoehe": 10},
    })
    assert report["effizienz"]["wert"] == pytest.approx(5)
    assert report["risiko"]["status"] == "NICHT_GEPRUEFT"
    assert report["bilanz"] == {"formeln": 2, "nicht_geprueft": 1}


def test_invalid_metric_never_silently_clamped():
    with pytest.raises(metrics.MaxBestInputError):
        metrics.vertrauen(1.2, 1, 1)
