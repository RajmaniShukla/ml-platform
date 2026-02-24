"""Tests for drift detection."""
import pytest
import numpy as np
from mlplatform.monitoring.drift import DriftDetector


class TestDriftDetector:
    """Tests for DriftDetector class."""
    
    @pytest.fixture
    def detector(self):
        """Create drift detector."""
        return DriftDetector(threshold=0.1)
    
    def test_psi_no_drift(self, detector):
        """Test PSI with no drift."""
        np.random.seed(42)
        reference = np.random.normal(0, 1, 1000)
        current = np.random.normal(0, 1, 1000)
        
        result = detector.detect_psi(reference, current, "feature1")
        
        assert result.drift_score < 0.1
        assert not result.is_drifted
    
    def test_psi_with_drift(self, detector):
        """Test PSI with significant drift."""
        np.random.seed(42)
        reference = np.random.normal(0, 1, 1000)
        current = np.random.normal(2, 1, 1000)  # Shifted mean
        
        result = detector.detect_psi(reference, current, "feature1")
        
        assert result.drift_score > 0.1
        assert result.is_drifted
    
    def test_ks_no_drift(self, detector):
        """Test KS test with no drift."""
        np.random.seed(42)
        reference = np.random.normal(0, 1, 1000)
        current = np.random.normal(0, 1, 1000)
        
        result = detector.detect_ks(reference, current, "feature1")
        
        assert result.drift_score < 0.1
        assert not result.is_drifted
    
    def test_ks_with_drift(self, detector):
        """Test KS test with significant drift."""
        np.random.seed(42)
        reference = np.random.normal(0, 1, 1000)
        current = np.random.normal(0, 2, 1000)  # Different variance
        
        result = detector.detect_ks(reference, current, "feature1")
        
        assert result.drift_score > 0.1
        assert result.is_drifted
    
    def test_js_divergence_no_drift(self, detector):
        """Test JS divergence with no drift."""
        np.random.seed(42)
        reference = np.random.normal(0, 1, 1000)
        current = np.random.normal(0, 1, 1000)
        
        result = detector.detect_js_divergence(reference, current, "feature1")
        
        assert result.drift_score < 0.1
    
    def test_js_divergence_with_drift(self, detector):
        """Test JS divergence with significant drift."""
        np.random.seed(42)
        reference = np.random.normal(0, 1, 1000)
        current = np.random.normal(3, 1, 1000)
        
        result = detector.detect_js_divergence(reference, current, "feature1")
        
        assert result.drift_score > 0.1
    
    def test_mean_std_drift(self, detector):
        """Test mean/std drift detection."""
        np.random.seed(42)
        reference = np.random.normal(0, 1, 1000)
        current = np.random.normal(5, 1, 1000)  # 5 std deviations away
        
        result = detector.detect_mean_std_drift(reference, current, "feature1")
        
        assert result.drift_score > 2.0  # More than 2 std deviations
        assert result.is_drifted
    
    def test_stats_computation(self, detector):
        """Test statistics computation."""
        data = np.array([1, 2, 3, 4, 5])
        stats = detector._compute_stats(data)
        
        assert stats["mean"] == 3.0
        assert stats["min"] == 1.0
        assert stats["max"] == 5.0
        assert stats["median"] == 3.0
