"""Data drift detection algorithms."""
import numpy as np
from typing import Optional
from dataclasses import dataclass
from scipy import stats


@dataclass
class DriftResult:
    """Drift detection result."""
    feature_name: str
    drift_score: float
    drift_type: str
    is_drifted: bool
    threshold: float
    reference_stats: dict
    current_stats: dict


class DriftDetector:
    """
    Data drift detection using various statistical methods.
    """
    
    def __init__(self, threshold: float = 0.1):
        self.threshold = threshold
    
    def detect_psi(
        self,
        reference: np.ndarray,
        current: np.ndarray,
        feature_name: str,
        bins: int = 10
    ) -> DriftResult:
        """
        Population Stability Index (PSI) for drift detection.
        
        PSI < 0.1: No significant drift
        PSI 0.1-0.25: Moderate drift
        PSI > 0.25: Significant drift
        """
        # Create bins from reference distribution
        _, bin_edges = np.histogram(reference, bins=bins)
        
        # Get proportions for each bin
        ref_counts, _ = np.histogram(reference, bins=bin_edges)
        cur_counts, _ = np.histogram(current, bins=bin_edges)
        
        # Avoid division by zero
        ref_pct = np.clip(ref_counts / len(reference), 0.0001, 1)
        cur_pct = np.clip(cur_counts / len(current), 0.0001, 1)
        
        # Calculate PSI
        psi = np.sum((cur_pct - ref_pct) * np.log(cur_pct / ref_pct))
        
        return DriftResult(
            feature_name=feature_name,
            drift_score=float(psi),
            drift_type="psi",
            is_drifted=psi > self.threshold,
            threshold=self.threshold,
            reference_stats=self._compute_stats(reference),
            current_stats=self._compute_stats(current)
        )
    
    def detect_ks(
        self,
        reference: np.ndarray,
        current: np.ndarray,
        feature_name: str
    ) -> DriftResult:
        """
        Kolmogorov-Smirnov test for drift detection.
        """
        statistic, p_value = stats.ks_2samp(reference, current)
        
        # Consider drifted if p-value is very low (statistically significant difference)
        is_drifted = p_value < 0.05 and statistic > self.threshold
        
        return DriftResult(
            feature_name=feature_name,
            drift_score=float(statistic),
            drift_type="ks_statistic",
            is_drifted=is_drifted,
            threshold=self.threshold,
            reference_stats=self._compute_stats(reference),
            current_stats=self._compute_stats(current)
        )
    
    def detect_js_divergence(
        self,
        reference: np.ndarray,
        current: np.ndarray,
        feature_name: str,
        bins: int = 10
    ) -> DriftResult:
        """
        Jensen-Shannon Divergence for drift detection.
        
        JS Divergence ranges from 0 to 1 (for log base 2).
        """
        # Create bins from combined data
        all_data = np.concatenate([reference, current])
        _, bin_edges = np.histogram(all_data, bins=bins)
        
        # Get probability distributions
        ref_hist, _ = np.histogram(reference, bins=bin_edges, density=True)
        cur_hist, _ = np.histogram(current, bins=bin_edges, density=True)
        
        # Normalize to get probabilities
        ref_prob = ref_hist / ref_hist.sum() if ref_hist.sum() > 0 else ref_hist
        cur_prob = cur_hist / cur_hist.sum() if cur_hist.sum() > 0 else cur_hist
        
        # Avoid log(0)
        ref_prob = np.clip(ref_prob, 1e-10, 1)
        cur_prob = np.clip(cur_prob, 1e-10, 1)
        
        # Calculate JS divergence
        m = 0.5 * (ref_prob + cur_prob)
        js = 0.5 * (
            np.sum(ref_prob * np.log2(ref_prob / m)) +
            np.sum(cur_prob * np.log2(cur_prob / m))
        )
        
        return DriftResult(
            feature_name=feature_name,
            drift_score=float(js),
            drift_type="js_divergence",
            is_drifted=js > self.threshold,
            threshold=self.threshold,
            reference_stats=self._compute_stats(reference),
            current_stats=self._compute_stats(current)
        )
    
    def detect_mean_std_drift(
        self,
        reference: np.ndarray,
        current: np.ndarray,
        feature_name: str,
        std_threshold: float = 2.0
    ) -> DriftResult:
        """
        Simple mean/std drift detection.
        
        Detects if current mean is more than std_threshold standard deviations
        away from reference mean.
        """
        ref_mean = np.mean(reference)
        ref_std = np.std(reference)
        cur_mean = np.mean(current)
        
        # Calculate z-score of current mean
        z_score = abs(cur_mean - ref_mean) / (ref_std + 1e-10)
        
        return DriftResult(
            feature_name=feature_name,
            drift_score=float(z_score),
            drift_type="mean_std",
            is_drifted=z_score > std_threshold,
            threshold=std_threshold,
            reference_stats=self._compute_stats(reference),
            current_stats=self._compute_stats(current)
        )
    
    def _compute_stats(self, data: np.ndarray) -> dict:
        """Compute basic statistics."""
        return {
            "mean": float(np.mean(data)),
            "std": float(np.std(data)),
            "min": float(np.min(data)),
            "max": float(np.max(data)),
            "median": float(np.median(data)),
            "q25": float(np.percentile(data, 25)),
            "q75": float(np.percentile(data, 75)),
        }
