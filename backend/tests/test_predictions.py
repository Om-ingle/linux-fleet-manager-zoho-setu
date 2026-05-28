"""Unit tests for prediction functions."""
import pytest
from app.services.predictions import (
    calculate_confidence,
    calculate_eta,
    detect_cpu_spike,
    detect_memory_leak,
    detect_anomalies,
    calculate_trend,
)


class TestDetectAnomalies:
    """Test EWMA anomaly detection."""
    
    def test_stable_values_low_anomaly(self):
        """Stable values should have low anomaly score."""
        values = [50.0] * 10
        score = detect_anomalies(values)
        assert 0 <= score <= 0.2
    
    def test_spike_high_anomaly(self):
        """Sudden spike should have high anomaly score."""
        # Create a clear spike: stable at 50, then jump to 90, then back to 50
        values = [50.0] * 5 + [90.0] + [50.0] * 4
        score = detect_anomalies(values)
        # The spike should create a measurable anomaly score
        assert score > 0.1, f"Expected anomaly score > 0.1 but got {score}"
    
    def test_empty_list(self):
        """Empty list should return 0."""
        assert detect_anomalies([]) == 0.0
    
    def test_single_value(self):
        """Single value should return 0."""
        assert detect_anomalies([50.0]) == 0.0


class TestCalculateTrend:
    """Test trend calculation."""
    
    def test_rising_trend(self):
        """Rising values should detect rising trend."""
        values = [10.0, 20.0, 30.0, 40.0, 50.0]
        slope, direction = calculate_trend(values)
        assert direction == "rising"
        assert slope > 0
    
    def test_falling_trend(self):
        """Falling values should detect falling trend."""
        values = [50.0, 40.0, 30.0, 20.0, 10.0]
        slope, direction = calculate_trend(values)
        assert direction == "falling"
        assert slope < 0
    
    def test_stable_trend(self):
        """Stable values should detect stable trend."""
        values = [50.0] * 5
        slope, direction = calculate_trend(values)
        assert direction == "stable"
        assert slope == 0.0
    
    def test_empty_list(self):
        """Empty list should return stable."""
        slope, direction = calculate_trend([])
        assert direction == "stable"
        assert slope == 0.0


class TestCalculateConfidence:
    """Test confidence scoring."""
    
    def test_high_value_rising_high_confidence(self):
        """High value + rising trend should have high confidence."""
        confidence = calculate_confidence(
            value=90.0,
            threshold=75.0,
            trend="rising",
            anomaly_score=0.8,
            history_consistency=0.8,
        )
        assert confidence > 0.6
    
    def test_low_value_stable_low_confidence(self):
        """Low value + stable trend should have low confidence."""
        confidence = calculate_confidence(
            value=30.0,
            threshold=75.0,
            trend="stable",
            anomaly_score=0.1,
            history_consistency=0.2,
        )
        assert confidence < 0.4
    
    def test_confidence_range(self):
        """Confidence should always be 0-1."""
        for value in [0, 50, 100]:
            for trend in ["rising", "falling", "stable"]:
                for anomaly in [0, 0.5, 1.0]:
                    for history in [0, 0.5, 1.0]:
                        confidence = calculate_confidence(
                            value=value,
                            threshold=75.0,
                            trend=trend,
                            anomaly_score=anomaly,
                            history_consistency=history,
                        )
                        assert 0 <= confidence <= 1


class TestDetectMemoryLeak:
    """Test memory leak detection."""
    
    def test_rising_memory_detects_leak(self):
        """Rising memory should detect leak."""
        # Create 24 data points (2 hours at 5-min intervals) with rising trend
        # Slope needs to be > 0.5 per hour
        # Create a steep rise: 50 -> 62.5 over 24 points = slope of ~0.52
        mem_series = [50.0 + (i * 12.5 / 24) for i in range(24)]
        is_leak, slope, eta = detect_memory_leak(mem_series)
        assert is_leak is True, f"Expected leak detection but got slope={slope}"
        assert slope > 0
        assert eta > 0
    
    def test_stable_memory_no_leak(self):
        """Stable memory should not detect leak."""
        mem_series = [50.0] * 24
        is_leak, slope, eta = detect_memory_leak(mem_series)
        assert is_leak is False
    
    def test_falling_memory_no_leak(self):
        """Falling memory should not detect leak."""
        mem_series = [50.0 - i * 0.3 for i in range(24)]
        is_leak, slope, eta = detect_memory_leak(mem_series)
        assert is_leak is False
    
    def test_insufficient_data(self):
        """Less than 12 data points should return False."""
        mem_series = [50.0] * 5
        is_leak, slope, eta = detect_memory_leak(mem_series)
        assert is_leak is False


class TestDetectCpuSpike:
    """Test CPU spike detection."""
    
    def test_sudden_jump_detects_spike(self):
        """Sudden >20% jump should detect spike."""
        cpu_series = [50.0] * 5 + [75.0]  # 25% jump
        is_spike, magnitude, eta = detect_cpu_spike(cpu_series)
        assert is_spike is True
        assert magnitude > 20
        assert eta == 6
    
    def test_gradual_rise_no_spike(self):
        """Gradual rise should not detect spike."""
        cpu_series = [50.0 + i * 2 for i in range(10)]  # Gradual rise
        is_spike, magnitude, eta = detect_cpu_spike(cpu_series)
        assert is_spike is False
    
    def test_small_jump_no_spike(self):
        """Small jump should not detect spike."""
        cpu_series = [50.0, 55.0]  # 5% jump
        is_spike, magnitude, eta = detect_cpu_spike(cpu_series)
        assert is_spike is False
    
    def test_empty_list(self):
        """Empty list should return False."""
        is_spike, magnitude, eta = detect_cpu_spike([])
        assert is_spike is False


class TestCalculateEta:
    """Test ETA calculation."""
    
    def test_rising_trend_calculates_eta(self):
        """Rising trend should calculate ETA."""
        eta = calculate_eta(current=80.0, threshold=90.0, slope=1.0)
        assert 6 <= eta <= 720
        assert eta == 10  # (90 - 80) / 1.0 = 10 hours
    
    def test_stable_trend_default_eta(self):
        """Stable trend should return 48 hours."""
        eta = calculate_eta(current=80.0, threshold=90.0, slope=0.0)
        assert eta == 48
    
    def test_falling_trend_long_eta(self):
        """Falling trend should return 168 hours."""
        eta = calculate_eta(current=80.0, threshold=90.0, slope=-1.0)
        assert eta == 168
    
    def test_eta_bounds(self):
        """ETA should be between 6 and 720."""
        # Very fast rise
        eta = calculate_eta(current=99.0, threshold=100.0, slope=10.0)
        assert eta >= 6
        
        # Very slow rise
        eta = calculate_eta(current=10.0, threshold=100.0, slope=0.01)
        assert eta <= 720


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
