#!/usr/bin/env python3
"""
DRIFT SENTINEL - SGM+GA Methodology for Data Drift Detection & Correction
==========================================================================

Combines:
- GA Position Learning: Track feature importance adaptively
- SGM Coalition Locking: Lock stable feature relationships, detect group drifts
- Binary Locking Primitive: Geometric guarantees on "known good" patterns

Purpose: Detect and correct data drift in ML pipelines before model degradation

Author: Andrew Dorman (Hollow Point Labs)
License: MIT
"""

import numpy as np
import json
import time
import hashlib
from pathlib import Path
from dataclasses import dataclass, field
from typing import List, Dict, Tuple, Optional, Set, Any
from collections import deque
import warnings
warnings.filterwarnings('ignore')

# =============================================================================
# CONFIGURATION
# =============================================================================

@dataclass
class SentinelConfig:
    """Configuration combining GA + SGM principles"""
    
    # Feature tracking (from GA position learning)
    n_features: int = 100
    position_learning_rate: float = 0.08
    position_decay: float = 0.98
    min_importance: float = 0.05
    max_importance: float = 0.95
    
    # Coalition detection (from SGM)
    coalition_min_size: int = 2
    coalition_max_size: int = 10
    coalition_correlation_threshold: float = 0.7
    ablation_samples: int = 50
    
    # Locking thresholds
    lock_confidence_threshold: float = 0.95
    lock_stability_rounds: int = 5
    
    # Drift detection
    drift_sensitivity: float = 2.0  # Standard deviations
    drift_window_size: int = 100
    alert_threshold: float = 0.1  # 10% of features drifting = alert
    
    # Memory
    max_history_batches: int = 1000
    baseline_batches: int = 10

# =============================================================================
# CORE: FEATURE STATISTICS WITH LOCKING
# =============================================================================

class LockedFeatureStats:
    """
    Feature statistics with SGM-style binary locking.
    Once locked, baseline stats become immutable reference points.
    """
    
    def __init__(self, n_features: int, config: SentinelConfig):
        self.n_features = n_features
        self.config = config
        
        # Running statistics
        self.mean = np.zeros(n_features, dtype=np.float64)
        self.variance = np.ones(n_features, dtype=np.float64)
        self.min_val = np.full(n_features, np.inf, dtype=np.float64)
        self.max_val = np.full(n_features, -np.inf, dtype=np.float64)
        self.count = np.zeros(n_features, dtype=np.int64)
        
        # BINARY LOCK - the SGM primitive
        self.locked = np.zeros(n_features, dtype=bool)
        self.locked_mean = np.zeros(n_features, dtype=np.float64)
        self.locked_std = np.ones(n_features, dtype=np.float64)
        self.locked_min = np.zeros(n_features, dtype=np.float64)
        self.locked_max = np.zeros(n_features, dtype=np.float64)
        self.lock_timestamp = np.zeros(n_features, dtype=np.float64)
        
        # Stability tracking for lock decision
        self.stability_history = [deque(maxlen=config.lock_stability_rounds) 
                                  for _ in range(n_features)]
        
    def update_unlocked(self, data: np.ndarray):
        """Update statistics for UNLOCKED features only (SGM principle)"""
        if data.ndim == 1:
            data = data.reshape(1, -1)
        
        batch_size = data.shape[0]
        
        for i in range(self.n_features):
            if self.locked[i]:
                continue  # LOCKED = NO UPDATE (binary guarantee)
            
            feature_data = data[:, i]
            valid_mask = ~np.isnan(feature_data)
            valid_data = feature_data[valid_mask]
            
            if len(valid_data) == 0:
                continue
            
            # Welford's online algorithm for mean/variance
            for val in valid_data:
                self.count[i] += 1
                delta = val - self.mean[i]
                self.mean[i] += delta / self.count[i]
                delta2 = val - self.mean[i]
                self.variance[i] += delta * delta2
            
            self.min_val[i] = min(self.min_val[i], np.min(valid_data))
            self.max_val[i] = max(self.max_val[i], np.max(valid_data))
            
            # Track stability for lock decision
            batch_mean = np.mean(valid_data)
            self.stability_history[i].append(batch_mean)
    
    def check_and_lock(self) -> List[int]:
        """Check which features should be locked based on stability"""
        newly_locked = []
        
        for i in range(self.n_features):
            if self.locked[i]:
                continue
            
            if len(self.stability_history[i]) < self.config.lock_stability_rounds:
                continue
            
            # Check if feature is stable enough to lock
            history = np.array(self.stability_history[i])
            cv = np.std(history) / (np.abs(np.mean(history)) + 1e-10)
            
            if cv < (1 - self.config.lock_confidence_threshold):
                self._lock_feature(i)
                newly_locked.append(i)
        
        return newly_locked
    
    def _lock_feature(self, idx: int):
        """Lock a feature - makes baseline immutable"""
        self.locked[idx] = True
        self.locked_mean[idx] = self.mean[idx]
        self.locked_std[idx] = np.sqrt(self.variance[idx] / max(1, self.count[idx] - 1))
        self.locked_min[idx] = self.min_val[idx]
        self.locked_max[idx] = self.max_val[idx]
        self.lock_timestamp[idx] = time.time()
    
    def get_lock_summary(self) -> Dict:
        """Get summary of locked features"""
        n_locked = np.sum(self.locked)
        return {
            'n_locked': int(n_locked),
            'n_unlocked': int(self.n_features - n_locked),
            'pct_locked': float(n_locked / self.n_features * 100),
            'locked_indices': np.where(self.locked)[0].tolist()
        }

# =============================================================================
# COALITION DETECTOR (from SGM)
# =============================================================================

class CoalitionDetector:
    """
    Detects coalitions of features that drift together.
    Uses SGM's insight: individual features may seem fine, but groups reveal drift.
    """
    
    def __init__(self, n_features: int, config: SentinelConfig):
        self.n_features = n_features
        self.config = config
        
        # Correlation matrix (baseline)
        self.baseline_correlation = None
        self.correlation_locked = False
        
        # Known coalitions
        self.coalitions: List[Set[int]] = []
        self.coalition_baselines: List[Dict] = []
        
        # Coalition drift tracking
        self.coalition_drift_scores: List[float] = []
        
    def learn_baseline_correlations(self, data: np.ndarray):
        """Learn baseline correlation structure"""
        if data.ndim == 1:
            data = data.reshape(1, -1)
        
        if data.shape[0] < 10:
            return  # Need enough samples
        
        # Compute correlation matrix
        try:
            corr = np.corrcoef(data.T)
            corr = np.nan_to_num(corr, nan=0.0)
            
            if self.baseline_correlation is None:
                self.baseline_correlation = corr
            else:
                # Exponential moving average
                alpha = 0.1
                self.baseline_correlation = alpha * corr + (1 - alpha) * self.baseline_correlation
        except:
            pass
    
    def detect_coalitions(self) -> List[Set[int]]:
        """Detect feature coalitions from correlation structure"""
        if self.baseline_correlation is None:
            return []
        
        coalitions = []
        used_features = set()
        
        # Find highly correlated groups
        for i in range(self.n_features):
            if i in used_features:
                continue
            
            coalition = {i}
            
            for j in range(i + 1, self.n_features):
                if j in used_features:
                    continue
                
                if abs(self.baseline_correlation[i, j]) > self.config.coalition_correlation_threshold:
                    coalition.add(j)
            
            if len(coalition) >= self.config.coalition_min_size:
                coalitions.append(coalition)
                used_features.update(coalition)
        
        self.coalitions = coalitions
        return coalitions
    
    def lock_coalition_baselines(self, data: np.ndarray):
        """Lock coalition statistics as baseline"""
        if not self.coalitions:
            self.detect_coalitions()
        
        self.coalition_baselines = []
        
        for coalition in self.coalitions:
            indices = list(coalition)
            coalition_data = data[:, indices]
            
            baseline = {
                'indices': indices,
                'mean': np.mean(coalition_data, axis=0),
                'std': np.std(coalition_data, axis=0),
                'correlation': np.corrcoef(coalition_data.T) if len(indices) > 1 else np.array([[1.0]]),
                'locked_at': time.time()
            }
            self.coalition_baselines.append(baseline)
        
        self.correlation_locked = True
    
    def check_coalition_drift(self, data: np.ndarray) -> List[Dict]:
        """Check if any coalition has drifted from baseline"""
        if not self.coalition_baselines:
            return []
        
        drift_alerts = []
        
        for i, (coalition, baseline) in enumerate(zip(self.coalitions, self.coalition_baselines)):
            indices = baseline['indices']
            coalition_data = data[:, indices]
            
            # Check mean shift
            current_mean = np.mean(coalition_data, axis=0)
            mean_z_scores = np.abs(current_mean - baseline['mean']) / (baseline['std'] + 1e-10)
            
            # Check correlation structure change
            if len(indices) > 1:
                try:
                    current_corr = np.corrcoef(coalition_data.T)
                    corr_diff = np.abs(current_corr - baseline['correlation'])
                    corr_drift = np.mean(corr_diff)
                except:
                    corr_drift = 0.0
            else:
                corr_drift = 0.0
            
            # Combined drift score
            mean_drift = np.mean(mean_z_scores)
            total_drift = 0.7 * mean_drift + 0.3 * corr_drift * 10
            
            if total_drift > self.config.drift_sensitivity:
                drift_alerts.append({
                    'coalition_id': i,
                    'features': indices,
                    'drift_score': float(total_drift),
                    'mean_z_scores': mean_z_scores.tolist(),
                    'correlation_drift': float(corr_drift),
                    'severity': 'HIGH' if total_drift > 3.0 else 'MEDIUM' if total_drift > 2.0 else 'LOW'
                })
        
        return drift_alerts

# =============================================================================
# POSITION IMPORTANCE TRACKER (from GA)
# =============================================================================

class PositionImportanceTracker:
    """
    Tracks which features are most important/informative.
    Uses GA-style adaptive learning from drift detection feedback.
    """
    
    def __init__(self, n_features: int, config: SentinelConfig):
        self.n_features = n_features
        self.config = config
        
        # Importance weights (GA position weights)
        self.importance = np.ones(n_features, dtype=np.float32) * 0.5
        
        # Learning history
        self.drift_contributions = np.zeros(n_features, dtype=np.float32)
        self.false_alarm_counts = np.zeros(n_features, dtype=np.int32)
        self.true_detection_counts = np.zeros(n_features, dtype=np.int32)
        
    def update_from_drift(self, drifted_features: List[int], was_real_drift: bool):
        """Learn from drift detection outcome (like GA mutation feedback)"""
        for feat_idx in drifted_features:
            if was_real_drift:
                # Feature correctly detected drift - increase importance
                self.true_detection_counts[feat_idx] += 1
                learning = self.config.position_learning_rate
                self.importance[feat_idx] = min(
                    self.config.max_importance,
                    self.importance[feat_idx] + learning
                )
            else:
                # False alarm - decrease importance
                self.false_alarm_counts[feat_idx] += 1
                decay = self.config.position_decay
                self.importance[feat_idx] = max(
                    self.config.min_importance,
                    self.importance[feat_idx] * decay
                )
    
    def get_weighted_drift_score(self, feature_drift_scores: np.ndarray) -> float:
        """Compute importance-weighted drift score"""
        return float(np.sum(feature_drift_scores * self.importance) / np.sum(self.importance))
    
    def get_top_features(self, n: int = 10) -> List[Tuple[int, float]]:
        """Get top N most important features"""
        indices = np.argsort(self.importance)[::-1][:n]
        return [(int(i), float(self.importance[i])) for i in indices]

# =============================================================================
# DRIFT CORRECTOR
# =============================================================================

class DriftCorrector:
    """
    Suggests corrections for drifted data points.
    Maps drifted values back to "locked" baseline distribution.
    """
    
    def __init__(self, locked_stats: LockedFeatureStats):
        self.locked_stats = locked_stats
    
    def correct_point(self, point: np.ndarray, drifted_features: List[int]) -> np.ndarray:
        """Correct a single data point by mapping drifted features to baseline"""
        corrected = point.copy()
        
        for feat_idx in drifted_features:
            if not self.locked_stats.locked[feat_idx]:
                continue
            
            # Get baseline stats
            baseline_mean = self.locked_stats.locked_mean[feat_idx]
            baseline_std = self.locked_stats.locked_std[feat_idx]
            baseline_min = self.locked_stats.locked_min[feat_idx]
            baseline_max = self.locked_stats.locked_max[feat_idx]
            
            # Get current value
            current_val = point[feat_idx]
            
            # Option 1: Clip to baseline range
            clipped = np.clip(current_val, baseline_min, baseline_max)
            
            # Option 2: Z-score normalization to baseline
            current_mean = self.locked_stats.mean[feat_idx]
            current_std = np.sqrt(self.locked_stats.variance[feat_idx] / 
                                  max(1, self.locked_stats.count[feat_idx] - 1))
            
            if current_std > 1e-10:
                z_score = (current_val - current_mean) / current_std
                normalized = baseline_mean + z_score * baseline_std
            else:
                normalized = baseline_mean
            
            # Use the correction that's closer to original
            if abs(clipped - current_val) < abs(normalized - current_val):
                corrected[feat_idx] = clipped
            else:
                corrected[feat_idx] = normalized
        
        return corrected
    
    def correct_batch(self, data: np.ndarray, drifted_features: List[int]) -> np.ndarray:
        """Correct a batch of data"""
        corrected = data.copy()
        
        for i in range(data.shape[0]):
            corrected[i] = self.correct_point(data[i], drifted_features)
        
        return corrected

# =============================================================================
# MAIN: DRIFT SENTINEL
# =============================================================================

class DriftSentinel:
    """
    Main class combining all components.
    
    Workflow:
    1. Baseline Phase: Learn statistics, detect coalitions, lock stable features
    2. Monitor Phase: Check for individual and coalition drift
    3. Alert Phase: Report drift with importance weighting
    4. Correct Phase: Suggest/apply corrections
    """
    
    def __init__(self, n_features: int, config: SentinelConfig = None):
        self.config = config or SentinelConfig(n_features=n_features)
        self.config.n_features = n_features
        self.n_features = n_features
        
        # Components
        self.locked_stats = LockedFeatureStats(n_features, self.config)
        self.coalition_detector = CoalitionDetector(n_features, self.config)
        self.importance_tracker = PositionImportanceTracker(n_features, self.config)
        self.corrector = DriftCorrector(self.locked_stats)
        
        # State
        self.phase = 'baseline'  # 'baseline' or 'monitor'
        self.baseline_batches_seen = 0
        self.total_batches_seen = 0
        self.drift_history = []
        
        # Accumulated baseline data for coalition detection
        self._baseline_data = []
        
    def process_batch(self, data: np.ndarray) -> Dict:
        """Process a batch of data and return status/alerts"""
        if data.ndim == 1:
            data = data.reshape(1, -1)
        
        self.total_batches_seen += 1
        
        if self.phase == 'baseline':
            return self._baseline_phase(data)
        else:
            return self._monitor_phase(data)
    
    def _baseline_phase(self, data: np.ndarray) -> Dict:
        """Learn baseline statistics"""
        self.baseline_batches_seen += 1
        
        # Update statistics for unlocked features
        self.locked_stats.update_unlocked(data)
        
        # Accumulate data for coalition detection
        self._baseline_data.append(data)
        
        # Learn correlation structure
        if len(self._baseline_data) >= 5:
            all_data = np.vstack(self._baseline_data[-100:])  # Last 100 batches
            self.coalition_detector.learn_baseline_correlations(all_data)
        
        # Check if we should lock features
        newly_locked = self.locked_stats.check_and_lock()
        
        # Check if baseline phase is complete
        if self.baseline_batches_seen >= self.config.baseline_batches:
            self._complete_baseline()
        
        lock_summary = self.locked_stats.get_lock_summary()
        
        return {
            'phase': 'baseline',
            'batch_num': self.baseline_batches_seen,
            'newly_locked': newly_locked,
            'total_locked': lock_summary['n_locked'],
            'pct_locked': lock_summary['pct_locked'],
            'ready_for_monitoring': self.phase == 'monitor'
        }
    
    def _complete_baseline(self):
        """Finalize baseline and switch to monitoring"""
        # Lock remaining stable features
        for i in range(self.n_features):
            if not self.locked_stats.locked[i] and self.locked_stats.count[i] > 0:
                # Force lock based on data we have
                self.locked_stats._lock_feature(i)
        
        # Detect and lock coalitions
        all_data = np.vstack(self._baseline_data)
        self.coalition_detector.detect_coalitions()
        self.coalition_detector.lock_coalition_baselines(all_data)
        
        # Clear baseline data to free memory
        self._baseline_data = []
        
        self.phase = 'monitor'
        
        print(f"\n{'='*60}")
        print("BASELINE COMPLETE - SWITCHING TO MONITORING")
        print(f"{'='*60}")
        print(f"Features locked: {self.locked_stats.get_lock_summary()['n_locked']}/{self.n_features}")
        print(f"Coalitions detected: {len(self.coalition_detector.coalitions)}")
        print(f"{'='*60}\n")
    
    def _monitor_phase(self, data: np.ndarray) -> Dict:
        """Monitor for drift"""
        alerts = []
        drifted_features = []
        
        # 1. Check individual feature drift
        for i in range(self.n_features):
            if not self.locked_stats.locked[i]:
                continue
            
            feature_data = data[:, i]
            valid_data = feature_data[~np.isnan(feature_data)]
            
            if len(valid_data) == 0:
                continue
            
            # Z-score against locked baseline
            batch_mean = np.mean(valid_data)
            z_score = abs(batch_mean - self.locked_stats.locked_mean[i]) / (
                self.locked_stats.locked_std[i] + 1e-10)
            
            if z_score > self.config.drift_sensitivity:
                drifted_features.append(i)
                alerts.append({
                    'type': 'feature_drift',
                    'feature': i,
                    'z_score': float(z_score),
                    'baseline_mean': float(self.locked_stats.locked_mean[i]),
                    'current_mean': float(batch_mean),
                    'severity': 'HIGH' if z_score > 3.0 else 'MEDIUM' if z_score > 2.0 else 'LOW'
                })
        
        # 2. Check coalition drift
        coalition_alerts = self.coalition_detector.check_coalition_drift(data)
        for alert in coalition_alerts:
            alerts.append({
                'type': 'coalition_drift',
                **alert
            })
            drifted_features.extend(alert['features'])
        
        # 3. Compute importance-weighted drift score
        feature_drift_scores = np.zeros(self.n_features)
        for alert in alerts:
            if alert['type'] == 'feature_drift':
                feature_drift_scores[alert['feature']] = alert['z_score']
        
        weighted_score = self.importance_tracker.get_weighted_drift_score(feature_drift_scores)
        
        # 4. Determine if system-wide alert is needed
        drift_ratio = len(set(drifted_features)) / self.n_features
        system_alert = drift_ratio > self.config.alert_threshold or weighted_score > 3.0
        
        # Record history
        result = {
            'phase': 'monitor',
            'batch_num': self.total_batches_seen,
            'alerts': alerts,
            'drifted_features': list(set(drifted_features)),
            'drift_ratio': float(drift_ratio),
            'weighted_drift_score': float(weighted_score),
            'system_alert': system_alert,
            'top_important_features': self.importance_tracker.get_top_features(5)
        }
        
        self.drift_history.append({
            'timestamp': time.time(),
            'batch': self.total_batches_seen,
            'n_drifted': len(set(drifted_features)),
            'weighted_score': weighted_score,
            'system_alert': system_alert
        })
        
        return result
    
    def correct_data(self, data: np.ndarray, drifted_features: List[int] = None) -> np.ndarray:
        """Correct drifted data to match baseline distribution"""
        if drifted_features is None:
            # Auto-detect drifted features
            result = self._monitor_phase(data)
            drifted_features = result['drifted_features']
        
        return self.corrector.correct_batch(data, drifted_features)
    
    def provide_feedback(self, was_real_drift: bool, features: List[int] = None):
        """Provide feedback on drift detection (for learning)"""
        if features:
            self.importance_tracker.update_from_drift(features, was_real_drift)
    
    def get_status(self) -> Dict:
        """Get current sentinel status"""
        return {
            'phase': self.phase,
            'total_batches': self.total_batches_seen,
            'baseline_batches': self.baseline_batches_seen,
            'lock_summary': self.locked_stats.get_lock_summary(),
            'n_coalitions': len(self.coalition_detector.coalitions),
            'coalitions': [list(c) for c in self.coalition_detector.coalitions],
            'top_features': self.importance_tracker.get_top_features(10),
            'recent_drift_rate': self._get_recent_drift_rate()
        }
    
    def _get_recent_drift_rate(self, window: int = 10) -> float:
        """Get recent drift rate from history"""
        if len(self.drift_history) == 0:
            return 0.0
        
        recent = self.drift_history[-window:]
        return sum(1 for h in recent if h['system_alert']) / len(recent)
    
    def save(self, path: str):
        """Save sentinel state"""
        state = {
            'config': self.config.__dict__,
            'phase': self.phase,
            'baseline_batches_seen': self.baseline_batches_seen,
            'total_batches_seen': self.total_batches_seen,
            'locked_features': {
                'locked': self.locked_stats.locked.tolist(),
                'locked_mean': self.locked_stats.locked_mean.tolist(),
                'locked_std': self.locked_stats.locked_std.tolist(),
                'locked_min': self.locked_stats.locked_min.tolist(),
                'locked_max': self.locked_stats.locked_max.tolist()
            },
            'importance': self.importance_tracker.importance.tolist(),
            'coalitions': [list(c) for c in self.coalition_detector.coalitions],
            'drift_history': self.drift_history[-100:]  # Last 100
        }
        
        with open(path, 'w') as f:
            json.dump(state, f, indent=2)
    
    @classmethod
    def load(cls, path: str) -> 'DriftSentinel':
        """Load sentinel from saved state"""
        with open(path, 'r') as f:
            state = json.load(f)
        
        config = SentinelConfig(**state['config'])
        sentinel = cls(config.n_features, config)
        
        sentinel.phase = state['phase']
        sentinel.baseline_batches_seen = state['baseline_batches_seen']
        sentinel.total_batches_seen = state['total_batches_seen']
        
        # Restore locked stats
        sentinel.locked_stats.locked = np.array(state['locked_features']['locked'], dtype=bool)
        sentinel.locked_stats.locked_mean = np.array(state['locked_features']['locked_mean'])
        sentinel.locked_stats.locked_std = np.array(state['locked_features']['locked_std'])
        sentinel.locked_stats.locked_min = np.array(state['locked_features']['locked_min'])
        sentinel.locked_stats.locked_max = np.array(state['locked_features']['locked_max'])
        
        # Restore importance
        sentinel.importance_tracker.importance = np.array(state['importance'], dtype=np.float32)
        
        # Restore coalitions
        sentinel.coalition_detector.coalitions = [set(c) for c in state['coalitions']]
        
        sentinel.drift_history = state['drift_history']
        
        return sentinel


# =============================================================================
# DEMONSTRATION / TESTING
# =============================================================================

def generate_synthetic_data(n_samples: int, n_features: int, 
                           drift_type: str = 'none', 
                           drift_features: List[int] = None,
                           drift_magnitude: float = 2.0) -> np.ndarray:
    """Generate synthetic data with optional drift"""
    
    # Base distribution
    data = np.random.randn(n_samples, n_features)
    
    # Add some natural correlations (coalitions)
    # Features 0-4 are correlated
    base_signal = np.random.randn(n_samples, 1)
    data[:, 0:5] = data[:, 0:5] * 0.3 + base_signal * 0.7
    
    # Features 10-14 are also correlated
    base_signal2 = np.random.randn(n_samples, 1)
    data[:, 10:15] = data[:, 10:15] * 0.3 + base_signal2 * 0.7
    
    # Apply drift if requested
    if drift_type != 'none' and drift_features:
        for feat in drift_features:
            if drift_type == 'mean_shift':
                data[:, feat] += drift_magnitude
            elif drift_type == 'variance_change':
                data[:, feat] *= drift_magnitude
            elif drift_type == 'gradual':
                shift = np.linspace(0, drift_magnitude, n_samples)
                data[:, feat] += shift
    
    return data


def run_demo():
    """Demonstrate the Drift Sentinel"""
    print("="*70)
    print("DRIFT SENTINEL DEMONSTRATION")
    print("SGM + GA Methodology for Data Drift Detection & Correction")
    print("="*70)
    
    np.random.seed(42)
    
    # Configuration
    n_features = 50
    batch_size = 100
    
    config = SentinelConfig(
        n_features=n_features,
        baseline_batches=15,
        drift_sensitivity=2.0,
        coalition_correlation_threshold=0.6
    )
    
    sentinel = DriftSentinel(n_features, config)
    
    print("\n📊 PHASE 1: BASELINE LEARNING")
    print("-" * 40)
    
    # Baseline phase - learn normal data patterns
    for i in range(20):
        data = generate_synthetic_data(batch_size, n_features, drift_type='none')
        result = sentinel.process_batch(data)
        
        if i % 5 == 0:
            print(f"Batch {i+1}: {result['total_locked']} features locked ({result['pct_locked']:.1f}%)")
        
        if result.get('ready_for_monitoring'):
            print(f"\n✅ Baseline complete at batch {i+1}")
            break
    
    status = sentinel.get_status()
    print(f"\nCoalitions detected: {status['n_coalitions']}")
    for i, coal in enumerate(status['coalitions'][:3]):
        print(f"  Coalition {i+1}: features {coal}")
    
    print("\n📊 PHASE 2: MONITORING (No Drift)")
    print("-" * 40)
    
    # Monitor normal data - should see no alerts
    for i in range(10):
        data = generate_synthetic_data(batch_size, n_features, drift_type='none')
        result = sentinel.process_batch(data)
        
        if result['system_alert']:
            print(f"⚠️  Batch {i+1}: UNEXPECTED ALERT - {len(result['alerts'])} issues")
        else:
            print(f"✓ Batch {i+1}: OK (drift score: {result['weighted_drift_score']:.2f})")
    
    print("\n📊 PHASE 3: MONITORING (Introducing Drift)")
    print("-" * 40)
    
    # Introduce drift in specific features
    drift_features = [0, 1, 2, 3, 4]  # A whole coalition
    
    for i in range(10):
        # Gradually increase drift
        drift_mag = 0.5 * (i + 1)
        data = generate_synthetic_data(
            batch_size, n_features, 
            drift_type='mean_shift',
            drift_features=drift_features,
            drift_magnitude=drift_mag
        )
        result = sentinel.process_batch(data)
        
        if result['system_alert']:
            print(f"🚨 Batch {i+1}: DRIFT DETECTED (score: {result['weighted_drift_score']:.2f})")
            print(f"   Drifted features: {result['drifted_features'][:10]}...")
            
            # Check for coalition detection
            coalition_alerts = [a for a in result['alerts'] if a['type'] == 'coalition_drift']
            if coalition_alerts:
                print(f"   Coalition drift detected: {len(coalition_alerts)} coalitions affected")
        else:
            print(f"✓ Batch {i+1}: OK (drift score: {result['weighted_drift_score']:.2f})")
    
    print("\n📊 PHASE 4: CORRECTION DEMO")
    print("-" * 40)
    
    # Get drifted data
    drifted_data = generate_synthetic_data(
        batch_size, n_features,
        drift_type='mean_shift',
        drift_features=drift_features,
        drift_magnitude=3.0
    )
    
    # Correct it
    corrected_data = sentinel.correct_data(drifted_data, drift_features)
    
    # Compare
    for feat in drift_features[:3]:
        orig_mean = np.mean(drifted_data[:, feat])
        corr_mean = np.mean(corrected_data[:, feat])
        baseline = sentinel.locked_stats.locked_mean[feat]
        
        print(f"Feature {feat}: Original mean={orig_mean:.2f}, "
              f"Corrected={corr_mean:.2f}, Baseline={baseline:.2f}")
    
    print("\n📊 FINAL STATUS")
    print("-" * 40)
    
    status = sentinel.get_status()
    print(f"Phase: {status['phase']}")
    print(f"Total batches processed: {status['total_batches']}")
    print(f"Features locked: {status['lock_summary']['n_locked']}/{n_features}")
    print(f"Recent drift rate: {status['recent_drift_rate']*100:.1f}%")
    print(f"\nTop important features:")
    for feat, importance in status['top_features'][:5]:
        print(f"  Feature {feat}: importance={importance:.3f}")
    
    # Save sentinel state
    sentinel.save('drift_sentinel_state.json')
    print(f"\n💾 State saved to drift_sentinel_state.json")
    
    print("\n" + "="*70)
    print("DEMONSTRATION COMPLETE")
    print("="*70)
    
    return sentinel


if __name__ == "__main__":
    run_demo()
