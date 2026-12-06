from __future__ import annotations
import math
import pytest
from controller.metrics import MetricsFeed

def test_empty_metrics_are_unknown():
    feed = MetricsFeed()
    assert feed.get_error_rate() is None
    assert feed.get_recent_average_latency() is None
    snapshot = feed.snapshot()
    assert snapshot["error_rate"] is None
    assert snapshot["error_rate_status"] == "UNKNOWN"
    assert snapshot["latency"] is None
    assert snapshot["latency_status"] == "UNKNOWN"

def test_invalid_latency_is_rejected():
    feed = MetricsFeed()
    for value in (
        -1,
        float("nan"),
        float("inf"),
        True
    ):
        with pytest.raises(ValueError):
            feed.record_event(
                latency=value
            )

def test_error_rate_calculation():
    feed = MetricsFeed()
    feed.record_event(latency=10.0, error=False)
    feed.record_event(latency=20.0, error=True)
    assert feed.get_error_rate() == 0.5
    snap = feed.snapshot()
    assert snap["error_rate"] == 0.5
    assert snap["error_rate_status"] == "DATA_AVAILABLE"

def test_latency_tracking():
    feed = MetricsFeed()
    feed.record_event(latency=15.0)
    feed.record_event(latency=25.0)
    assert feed.get_recent_average_latency(window=2) == 20.0

def test_snapshot():
    feed = MetricsFeed()
    feed.record_event(latency=5.5)
    snap = feed.snapshot()
    assert snap["events"] == 1
    assert snap["latency"] == 5.5
    assert snap["latency_status"] == "DATA_AVAILABLE"

if __name__ == "__main__":
    test_empty_metrics_are_unknown()
    test_invalid_latency_is_rejected()
    test_error_rate_calculation()
    test_latency_tracking()
    test_snapshot()
    print("\nAll rule tests passed")
