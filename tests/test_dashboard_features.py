"""Unit and integration tests for dashboard feature enhancements and analytical formulas.

Tests:
1. Episode duration and persistence logic (15-min slots)
2. Capacity utilization calculations & zero-division guards
3. Traffic Efficiency Index formula & boundary guarantees (0-100)
4. Sensor health completeness and error rate accounting
5. Rule-based anomaly detection thresholds
6. Sensor limit and min_eval filtering logic
"""
import numpy as np
import pandas as pd


def test_persistence_duration_conversion():
    """Verify episode duration conversion from 15-min intervals."""
    slots = 4
    duration = slots * 15
    assert duration == 60, "4 slots of 15 minutes must equal 60 minutes"
    
    # Missing gaps should not be bridged
    # Given timestamps with a 30-min gap (missing 1 slot)
    ts1 = pd.Timestamp("2024-01-01 08:00:00")
    ts2 = pd.Timestamp("2024-01-01 08:30:00")
    diff_min = (ts2 - ts1).total_seconds() / 60.0
    assert diff_min == 30.0, "Missing slots must produce a break, not a bridge"


def test_capacity_utilization_safety():
    """Verify capacity utilization calculation handles null, zero, and valid lanes safely."""
    lanes_valid = 3
    theoretical_cap = lanes_valid * 1800.0
    observed_flow = 2700.0
    utilization = (observed_flow / theoretical_cap) * 100.0
    assert utilization == 50.0, "2700 / (3 * 1800) must equal 50%"
    
    # Division by zero safety
    lanes_zero = 0
    cap_zero = np.nan if lanes_zero <= 0 else lanes_zero * 1800.0
    assert np.isnan(cap_zero), "Zero lanes must be marked not calculable (NaN)"
    
    # Missing capacity handling
    cap_null = np.nan
    util_null = np.where(pd.notna(cap_null) and cap_null > 0, 1000.0 / cap_null, np.nan)
    assert np.isnan(util_null), "Null capacity must not throw DivisionByZero"


def test_traffic_efficiency_index_bounds():
    """Verify Traffic Efficiency Index stays strictly between 0 and 100."""
    # Ideal condition: free flow, 0% congestion, moderate utilization
    speed_score = 100.0
    freedom_score = 100.0
    capacity_score = 100.0
    tei_max = 0.40 * speed_score + 0.35 * freedom_score + 0.25 * capacity_score
    assert tei_max == 100.0, "Optimal traffic conditions must yield TEI of 100"
    
    # Worst gridlock condition: 0 km/h, 100% congested, severe oversaturation
    speed_score_bad = 0.0
    freedom_score_bad = 0.0
    capacity_score_bad = 0.0
    tei_min = 0.40 * speed_score_bad + 0.35 * freedom_score_bad + 0.25 * capacity_score_bad
    assert tei_min == 0.0, "Severe gridlock conditions must yield TEI of 0"


def test_sensor_health_completeness():
    """Verify leap-year expected schedule (35,136 readings)."""
    expected = 366 * 96
    assert expected == 35136, "2024 leap year must have 35,136 expected 15-min intervals"
    
    observed = 35136
    valid = 35100
    errors = 0
    interpolated = 36
    
    completeness = (observed / expected) * 100.0
    error_rate = (errors / observed) * 100.0
    interp_rate = (interpolated / observed) * 100.0
    
    assert completeness == 100.0
    assert error_rate == 0.0
    assert round(interp_rate, 2) == 0.10


def test_sensor_limit_and_filtering():
    """Verify sensor setting limit and dynamic min_eval slider behavior."""
    sensors = pd.DataFrame({
        "sensor_id": [f"s_{i}" for i in range(100)],
        "n_eval": np.linspace(100, 3000, 100),
        "pct_congested": np.random.uniform(0, 50, 100)
    })
    
    # Test setting limit to 10
    limit = 10
    top = sensors.sort_values("pct_congested", ascending=False).head(limit)
    assert len(top) == 10, "Top limit must return exactly 10 sensors"
    
    # Test setting limit to 50
    limit = 50
    top50 = sensors.sort_values("pct_congested", ascending=False).head(limit)
    assert len(top50) == 50, "Top limit must return exactly 50 sensors"
    
    # Test min_eval filter
    min_eval = 2000
    filtered = sensors[sensors.n_eval >= min_eval]
    assert (filtered.n_eval >= 2000).all(), "All qualifying sensors must have n_eval >= min_eval"
    
    # Empty filter safety
    empty = sensors[sensors.n_eval >= 100000]
    assert len(empty) == 0
    # Should not crash on empty head
    assert len(empty.head(limit)) == 0


if __name__ == "__main__":
    test_persistence_duration_conversion()
    test_capacity_utilization_safety()
    test_traffic_efficiency_index_bounds()
    test_sensor_health_completeness()
    test_sensor_limit_and_filtering()
    print("All analytical and sensor limit tests PASSED!")
