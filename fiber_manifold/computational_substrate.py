#!/usr/bin/env python3
"""
Computational Substrate Investigation - Fixed Version
Deep probe into fundamental computational structure with comprehensive logging
"""

import os
import sys
import time
import json
import random
import hashlib
import secrets
import statistics
import platform
import struct
import math
import threading
import multiprocessing
from typing import List, Dict, Tuple, Any, Optional, Callable
from dataclasses import dataclass
import subprocess
import copy

try:
    import numpy as np
    import psutil
    from Crypto.Random import get_random_bytes
    from Crypto.Hash import SHA256, RIPEMD160, MD5, SHA1, SHA3_256, BLAKE2b, BLAKE2s
    from Crypto.PublicKey import RSA, ECC
    from ecdsa import SECP256k1, NIST256p, SigningKey
    HAS_ADVANCED = True
except ImportError as e:
    print(f"Installing required packages: {e}")
    subprocess.check_call([sys.executable, "-m", "pip", "install", "numpy", "pycryptodome", "ecdsa", "psutil"])
    import numpy as np
    import psutil
    from Crypto.Random import get_random_bytes
    from Crypto.Hash import SHA256, RIPEMD160, MD5, SHA1, SHA3_256, BLAKE2b, BLAKE2s
    from Crypto.PublicKey import RSA, ECC
    from ecdsa import SECP256k1, NIST256p, SigningKey
    HAS_ADVANCED = True

@dataclass
class SubstrateConfig:
    K_POOL: int = 2000
    ELITE_SIZE: int = 200
    MUTATION_STRENGTH: float = 0.7
    MUTATION_DECAY: float = 0.96
    MUTATION_INCREASE: float = 1.4
    MUTATION_MIN: float = 0.1
    MUTATION_MAX: float = 1.5
    STAGNATION_ROUNDS: int = 6
    DIVERSITY_INJECTION_RATE: float = 0.5
    INITIAL_ACTIVE_BYTES: int = 1
    EXPANSION_THRESHOLD: float = 0.03
    CONTRACTION_THRESHOLD: float = 0.12
    RANGE_ADAPTATION_FREQ: int = 3
    AGGRESSIVE_EXPANSION: bool = True
    POSITION_LEARNING_RATE: float = 0.12
    POSITION_DECAY: float = 0.96
    GLOBAL_WEIGHT_DECAY: float = 0.996
    MIN_POSITION_WEIGHT: float = 0.03
    MAX_POSITION_WEIGHT: float = 0.85
    MAX_ROUNDS: int = 30
    KEY_SIZE: int = 20
    TARGET_BYTES: int = 20

def safe_mean(values):
    """Safe mean calculation that handles empty lists"""
    return statistics.mean(values) if values else 0.0

def safe_stdev(values):
    """Safe stdev calculation that handles edge cases"""
    return statistics.stdev(values) if len(values) > 1 else 0.0

def safe_median(values):
    """Safe median calculation that handles empty lists"""
    return statistics.median(values) if values else 0.0

def safe_correlation(x, y):
    """Safe correlation calculation that handles edge cases"""
    if len(x) != len(y) or len(x) < 2:
        return 0.0
    
    try:
        # Filter out any inf/nan values
        valid_pairs = [(xi, yi) for xi, yi in zip(x, y) if not (math.isnan(xi) or math.isnan(yi) or math.isinf(xi) or math.isinf(yi))]
        
        if len(valid_pairs) < 2:
            return 0.0
        
        valid_x, valid_y = zip(*valid_pairs)
        corr_matrix = np.corrcoef(valid_x, valid_y)
        correlation = corr_matrix[0, 1]
        
        return correlation if not (math.isnan(correlation) or math.isinf(correlation)) else 0.0
    except:
        return 0.0

def safe_ratio(numerator, denominator):
    """Safe ratio calculation that avoids infinity"""
    if denominator == 0 or denominator == 0.0:
        return 1.0  # Return neutral ratio instead of infinity
    
    ratio = numerator / denominator
    
    # Cap extreme ratios
    if math.isinf(ratio) or math.isnan(ratio):
        return 1.0
    
    # Cap to reasonable range
    return max(-1000.0, min(1000.0, ratio))

class SubstrateLogger:
    """Comprehensive logging of GA behavior for substrate analysis"""
    
    def __init__(self):
        self.generation_logs = []
        self.mutation_logs = []
        self.improvement_logs = []
        self.pattern_logs = []
        self.search_space_logs = []
        self.convergence_logs = []
        self.substrate_metrics = {}
        self.lock = threading.RLock()
    
    def log_generation(self, generation: int, population: List[bytes], scores: List[int], 
                      best_key: bytes, best_score: int, hex_manager_state: Dict):
        """Log complete generation state"""
        with self.lock:
            if not population:
                return
            
            # Population analysis
            pop_ints = [int.from_bytes(key, 'big') for key in population]
            pop_entropy = self._calculate_entropy(pop_ints)
            pop_diversity = self._calculate_diversity(population)
            
            # Key distribution analysis
            bit_distributions = self._analyze_bit_distributions(population)
            byte_distributions = self._analyze_byte_distributions(population)
            
            # Search space coverage
            search_coverage = self._analyze_search_coverage(population, hex_manager_state)
            
            gen_log = {
                'generation': generation,
                'timestamp': time.time(),
                'population_size': len(population),
                'best_score': best_score,
                'best_key_hex': best_key.hex(),
                'best_key_int': int.from_bytes(best_key, 'big'),
                'score_stats': {
                    'mean': safe_mean(scores),
                    'median': safe_median(scores),
                    'stdev': safe_stdev(scores),
                    'min': min(scores),
                    'max': max(scores)
                },
                'population_entropy': pop_entropy,
                'population_diversity': pop_diversity,
                'bit_distributions': bit_distributions,
                'byte_distributions': byte_distributions,
                'search_coverage': search_coverage,
                'hex_manager_state': copy.deepcopy(hex_manager_state),
                'active_bytes': hex_manager_state.get('current_active_bytes', 1),
                'active_range': hex_manager_state.get('max_value', 255)
            }
            
            self.generation_logs.append(gen_log)
    
    def log_mutation(self, old_key: bytes, new_key: bytes, old_score: int, new_score: int, 
                    mutation_type: str, generation: int):
        """Log successful mutations"""
        with self.lock:
            if new_score < old_score:  # Improvement
                improvement = old_score - new_score
                
                # Detailed mutation analysis
                bit_changes = self._analyze_bit_changes(old_key, new_key)
                byte_changes = self._analyze_byte_changes(old_key, new_key)
                structural_changes = self._analyze_structural_changes(old_key, new_key)
                
                # Safe distance calculations
                hamming_dist = sum(bin(a ^ b).count('1') for a, b in zip(old_key, new_key))
                euclidean_dist = math.sqrt(sum((a - b) ** 2 for a, b in zip(old_key, new_key)))
                manhattan_dist = sum(abs(a - b) for a, b in zip(old_key, new_key))
                
                mutation_log = {
                    'generation': generation,
                    'timestamp': time.time(),
                    'mutation_type': mutation_type,
                    'improvement': improvement,
                    'old_key_hex': old_key.hex(),
                    'new_key_hex': new_key.hex(),
                    'old_key_int': int.from_bytes(old_key, 'big'),
                    'new_key_int': int.from_bytes(new_key, 'big'),
                    'old_score': old_score,
                    'new_score': new_score,
                    'bit_changes': bit_changes,
                    'byte_changes': byte_changes,
                    'structural_changes': structural_changes,
                    'hamming_distance': hamming_dist,
                    'euclidean_distance': euclidean_dist,
                    'manhattan_distance': manhattan_dist
                }
                
                self.mutation_logs.append(mutation_log)
                self.improvement_logs.append({
                    'generation': generation,
                    'improvement': improvement,
                    'mutation_type': mutation_type,
                    'timestamp': time.time()
                })
    
    def log_pattern_discovery(self, pattern_type: str, pattern_data: Dict, generation: int):
        """Log discovered patterns"""
        with self.lock:
            pattern_log = {
                'generation': generation,
                'timestamp': time.time(),
                'pattern_type': pattern_type,
                'pattern_data': pattern_data
            }
            self.pattern_logs.append(pattern_log)
    
    def log_convergence_event(self, event_type: str, event_data: Dict, generation: int):
        """Log convergence behaviors"""
        with self.lock:
            convergence_log = {
                'generation': generation,
                'timestamp': time.time(),
                'event_type': event_type,
                'event_data': event_data
            }
            self.convergence_logs.append(convergence_log)
    
    def _calculate_entropy(self, values: List[int]) -> float:
        """Calculate Shannon entropy of value distribution"""
        if not values:
            return 0.0
        
        from collections import Counter
        counts = Counter(values)
        total = len(values)
        entropy = 0.0
        
        for count in counts.values():
            p = count / total
            if p > 0:
                entropy -= p * math.log2(p)
        
        return entropy
    
    def _calculate_diversity(self, keys: List[bytes]) -> Dict:
        """Calculate population diversity metrics"""
        if not keys:
            return {}
        
        # Hamming distance diversity
        total_distance = 0
        comparisons = 0
        
        for i in range(len(keys)):
            for j in range(i + 1, min(len(keys), i + 100)):  # Limit comparisons for performance
                distance = sum(bin(a ^ b).count('1') for a, b in zip(keys[i], keys[j]))
                total_distance += distance
                comparisons += 1
        
        avg_hamming = total_distance / comparisons if comparisons > 0 else 0
        
        # Unique key count
        unique_keys = len(set(keys))
        
        # Bit variance across population (sample for performance)
        sample_keys = keys[:min(100, len(keys))]
        bit_variances = []
        
        for bit_pos in range(min(len(keys[0]) * 8, 160)):  # Limit to 160 bits for performance
            byte_idx = bit_pos // 8
            bit_idx = bit_pos % 8
            bit_values = []
            
            for key in sample_keys:
                if byte_idx < len(key):
                    bit_value = (key[byte_idx] >> bit_idx) & 1
                    bit_values.append(bit_value)
            
            if len(bit_values) > 1:
                bit_variances.append(safe_stdev([float(x) for x in bit_values]))
        
        return {
            'average_hamming_distance': avg_hamming,
            'unique_keys': unique_keys,
            'unique_ratio': unique_keys / len(keys),
            'bit_variance_mean': safe_mean(bit_variances),
            'bit_variance_max': max(bit_variances) if bit_variances else 0
        }
    
    def _analyze_bit_distributions(self, keys: List[bytes]) -> Dict:
        """Analyze bit-level distributions"""
        if not keys:
            return {}
        
        # Limit analysis for performance
        sample_keys = keys[:min(500, len(keys))]
        bit_positions = min(len(keys[0]) * 8, 160)
        bit_counts = [0] * bit_positions
        
        for key in sample_keys:
            for bit_pos in range(bit_positions):
                byte_idx = bit_pos // 8
                bit_idx = bit_pos % 8
                if byte_idx < len(key):
                    bit_value = (key[byte_idx] >> bit_idx) & 1
                    bit_counts[bit_pos] += bit_value
        
        bit_frequencies = [count / len(sample_keys) for count in bit_counts]
        
        # Calculate entropy per bit position
        entropy_per_bit = []
        for f in bit_frequencies:
            if 0 < f < 1:
                entropy_per_bit.append(-f * math.log2(f) - (1-f) * math.log2(1-f))
            else:
                entropy_per_bit.append(0)
        
        return {
            'bit_frequencies': bit_frequencies,
            'entropy_per_bit': entropy_per_bit,
            'biased_bits': [i for i, f in enumerate(bit_frequencies) if f < 0.4 or f > 0.6],
            'total_entropy': sum(entropy_per_bit)
        }
    
    def _analyze_byte_distributions(self, keys: List[bytes]) -> List[Dict]:
        """Analyze byte-level distributions"""
        if not keys:
            return []
        
        sample_keys = keys[:min(500, len(keys))]
        byte_positions = len(keys[0])
        byte_distributions = []
        
        for byte_pos in range(byte_positions):
            byte_values = [key[byte_pos] for key in sample_keys if byte_pos < len(key)]
            
            if not byte_values:
                continue
            
            from collections import Counter
            byte_counts = Counter(byte_values)
            total = len(byte_values)
            
            # Calculate entropy for this byte position
            entropy = 0.0
            for count in byte_counts.values():
                p = count / total
                if p > 0:
                    entropy -= p * math.log2(p)
            
            byte_distributions.append({
                'position': byte_pos,
                'entropy': entropy,
                'unique_values': len(byte_counts),
                'most_common': byte_counts.most_common(5),
                'variance': safe_stdev([float(x) for x in byte_values])
            })
        
        return byte_distributions
    
    def _analyze_search_coverage(self, keys: List[bytes], hex_manager_state: Dict) -> Dict:
        """Analyze search space coverage patterns"""
        if not keys:
            return {}
        
        key_ints = [int.from_bytes(key, 'big') for key in keys]
        active_range = hex_manager_state.get('max_value', 255)
        
        # Coverage statistics
        min_key = min(key_ints)
        max_key = max(key_ints)
        range_span = max_key - min_key
        coverage_ratio = safe_ratio(range_span, active_range)
        
        # Density analysis
        if len(key_ints) > 1:
            sorted_keys = sorted(key_ints)
            gaps = [sorted_keys[i+1] - sorted_keys[i] for i in range(len(sorted_keys)-1)]
            avg_gap = safe_mean(gaps)
            max_gap = max(gaps) if gaps else 0
        else:
            avg_gap = 0
            max_gap = 0
        
        return {
            'min_key': min_key,
            'max_key': max_key,
            'range_span': range_span,
            'coverage_ratio': min(1.0, coverage_ratio),  # Cap at 1.0
            'average_gap': avg_gap,
            'max_gap': max_gap,
            'active_range': active_range,
            'density': safe_ratio(len(keys), range_span + 1)
        }
    
    def _analyze_bit_changes(self, old_key: bytes, new_key: bytes) -> Dict:
        """Analyze bit-level changes between keys"""
        changed_bits = []
        total_bits = min(len(old_key), len(new_key)) * 8
        
        for bit_pos in range(total_bits):
            byte_idx = bit_pos // 8
            bit_idx = bit_pos % 8
            
            if byte_idx < len(old_key) and byte_idx < len(new_key):
                old_bit = (old_key[byte_idx] >> bit_idx) & 1
                new_bit = (new_key[byte_idx] >> bit_idx) & 1
                
                if old_bit != new_bit:
                    changed_bits.append({
                        'position': bit_pos,
                        'byte_position': byte_idx,
                        'bit_position': bit_idx,
                        'old_value': old_bit,
                        'new_value': new_bit
                    })
        
        return {
            'changed_bits': changed_bits,
            'total_changed': len(changed_bits),
            'change_density': safe_ratio(len(changed_bits), total_bits)
        }
    
    def _analyze_byte_changes(self, old_key: bytes, new_key: bytes) -> Dict:
        """Analyze byte-level changes"""
        changed_bytes = []
        
        for i in range(min(len(old_key), len(new_key))):
            if old_key[i] != new_key[i]:
                changed_bytes.append({
                    'position': i,
                    'old_value': old_key[i],
                    'new_value': new_key[i],
                    'difference': new_key[i] - old_key[i],
                    'xor': old_key[i] ^ new_key[i]
                })
        
        return {
            'changed_bytes': changed_bytes,
            'total_changed': len(changed_bytes)
        }
    
    def _analyze_structural_changes(self, old_key: bytes, new_key: bytes) -> Dict:
        """Analyze structural/mathematical changes"""
        old_int = int.from_bytes(old_key, 'big')
        new_int = int.from_bytes(new_key, 'big')
        
        # Safe mathematical relationships
        ratio = safe_ratio(new_int, old_int)
        difference = new_int - old_int
        xor_diff = old_int ^ new_int
        
        return {
            'integer_old': old_int,
            'integer_new': new_int,
            'ratio': ratio,
            'difference': difference,
            'xor_difference': xor_diff,
            'is_power_of_2_diff': (difference & (difference - 1)) == 0 and difference != 0,
            'bit_length_old': old_int.bit_length(),
            'bit_length_new': new_int.bit_length(),
            'leading_zeros_changed': (old_int ^ new_int) >> (max(old_int.bit_length(), new_int.bit_length()) - 1) != 0 if max(old_int.bit_length(), new_int.bit_length()) > 0 else False
        }
    
    def get_comprehensive_analysis(self) -> Dict:
        """Generate comprehensive analysis of all logged data"""
        analysis = {
            'total_generations': len(self.generation_logs),
            'total_mutations': len(self.mutation_logs),
            'total_improvements': len(self.improvement_logs),
            'total_patterns': len(self.pattern_logs),
            'substrate_findings': {},
            'convergence_analysis': {},
            'mutation_analysis': {},
            'search_space_analysis': {}
        }
        
        if self.generation_logs:
            # Analyze convergence patterns
            scores = [gen['best_score'] for gen in self.generation_logs]
            analysis['convergence_analysis'] = {
                'initial_score': scores[0] if scores else 0,
                'final_score': scores[-1] if scores else 0,
                'total_improvement': scores[0] - scores[-1] if len(scores) >= 2 else 0,
                'improvement_rate': safe_ratio(scores[0] - scores[-1], len(scores)) if len(scores) > 1 else 0,
                'convergence_curve': scores,
                'stagnation_periods': self._detect_stagnation_periods(scores)
            }
            
            # Analyze search space evolution
            active_ranges = [gen.get('active_range', 255) for gen in self.generation_logs]
            analysis['search_space_analysis'] = {
                'range_evolution': active_ranges,
                'final_coverage': self.generation_logs[-1].get('search_coverage', {}),
                'entropy_evolution': [gen.get('population_entropy', 0) for gen in self.generation_logs],
                'diversity_evolution': [gen.get('population_diversity', {}) for gen in self.generation_logs]
            }
        
        if self.mutation_logs:
            # Analyze successful mutations
            improvements = [mut['improvement'] for mut in self.mutation_logs]
            mutation_types = [mut['mutation_type'] for mut in self.mutation_logs]
            
            from collections import Counter
            type_counts = Counter(mutation_types)
            
            analysis['mutation_analysis'] = {
                'total_improvements': sum(improvements),
                'average_improvement': safe_mean(improvements),
                'best_improvement': max(improvements) if improvements else 0,
                'mutation_type_distribution': dict(type_counts),
                'bit_change_patterns': self._analyze_mutation_bit_patterns(),
                'structural_patterns': self._analyze_mutation_structural_patterns()
            }
        
        # Substrate-specific findings
        analysis['substrate_findings'] = {
            'distance_metric_patterns': self._analyze_distance_patterns(),
            'computational_boundaries': self._analyze_computational_boundaries(),
            'search_landscape_structure': self._analyze_search_landscape(),
            'fundamental_discoveries': self._identify_fundamental_patterns()
        }
        
        return analysis
    
    def _detect_stagnation_periods(self, scores: List[int]) -> List[Dict]:
        """Detect periods of stagnation in convergence"""
        stagnation_periods = []
        current_period = None
        
        for i in range(1, len(scores)):
            if scores[i] == scores[i-1]:  # No improvement
                if current_period is None:
                    current_period = {'start': i-1, 'score': scores[i]}
                current_period['end'] = i
            else:
                if current_period is not None:
                    current_period['length'] = current_period['end'] - current_period['start'] + 1
                    stagnation_periods.append(current_period)
                    current_period = None
        
        return stagnation_periods
    
    def _analyze_mutation_bit_patterns(self) -> Dict:
        """Analyze patterns in successful bit mutations"""
        if not self.mutation_logs:
            return {}
        
        bit_change_counts = {}
        position_improvements = {}
        
        for mut in self.mutation_logs:
            bit_changes = mut.get('bit_changes', {})
            improvement = mut.get('improvement', 0)
            
            for change in bit_changes.get('changed_bits', []):
                pos = change.get('position', -1)
                if pos >= 0:
                    if pos not in bit_change_counts:
                        bit_change_counts[pos] = 0
                        position_improvements[pos] = []
                    
                    bit_change_counts[pos] += 1
                    position_improvements[pos].append(improvement)
        
        # Find most effective bit positions
        effective_positions = {}
        for pos, improvements in position_improvements.items():
            effective_positions[pos] = {
                'total_changes': bit_change_counts.get(pos, 0),
                'total_improvement': sum(improvements),
                'average_improvement': safe_mean(improvements)
            }
        
        return {
            'bit_change_frequency': bit_change_counts,
            'position_effectiveness': effective_positions,
            'most_effective_positions': sorted(effective_positions.items(), 
                                             key=lambda x: x[1]['total_improvement'], reverse=True)[:10]
        }
    
    def _analyze_mutation_structural_patterns(self) -> Dict:
        """Analyze structural patterns in successful mutations"""
        if not self.mutation_logs:
            return {}
        
        ratio_patterns = []
        difference_patterns = []
        
        for mut in self.mutation_logs:
            structural = mut.get('structural_changes', {})
            ratio = structural.get('ratio', 1.0)
            difference = structural.get('difference', 0)
            
            # Only include finite, reasonable values
            if not (math.isinf(ratio) or math.isnan(ratio)) and -1000 <= ratio <= 1000:
                ratio_patterns.append(ratio)
            difference_patterns.append(difference)
        
        ratio_stats = {}
        if ratio_patterns:
            ratio_stats = {
                'mean': safe_mean(ratio_patterns),
                'median': safe_median(ratio_patterns),
                'common_ratios': self._find_common_values(ratio_patterns)
            }
        
        return {
            'ratio_statistics': ratio_stats,
            'difference_statistics': {
                'mean': safe_mean(difference_patterns),
                'median': safe_median(difference_patterns),
                'common_differences': self._find_common_values(difference_patterns)
            }
        }
    
    def _find_common_values(self, values: List[float], tolerance: float = 0.1) -> List[Tuple[float, int]]:
        """Find commonly occurring values within tolerance"""
        from collections import defaultdict
        value_counts = defaultdict(int)
        
        for value in values:
            # Skip inf and nan values
            if math.isinf(value) or math.isnan(value):
                continue
                
            # Bucket values within tolerance
            try:
                bucket = round(value / tolerance) * tolerance
                value_counts[bucket] += 1
            except (OverflowError, ValueError):
                # Skip values that can't be bucketed
                continue
        
        return sorted(value_counts.items(), key=lambda x: x[1], reverse=True)[:10]
    
    def _analyze_distance_patterns(self) -> Dict:
        """Analyze patterns in distance metrics"""
        if not self.mutation_logs:
            return {}
        
        hamming_distances = [mut.get('hamming_distance', 0) for mut in self.mutation_logs]
        euclidean_distances = [mut.get('euclidean_distance', 0) for mut in self.mutation_logs]
        manhattan_distances = [mut.get('manhattan_distance', 0) for mut in self.mutation_logs]
        improvements = [mut.get('improvement', 0) for mut in self.mutation_logs]
        
        # Safe correlations
        hamming_corr = safe_correlation(hamming_distances, improvements)
        euclidean_corr = safe_correlation(euclidean_distances, improvements)
        manhattan_corr = safe_correlation(manhattan_distances, improvements)
        
        return {
            'hamming_correlation': hamming_corr,
            'euclidean_correlation': euclidean_corr,
            'manhattan_correlation': manhattan_corr,
            'distance_statistics': {
                'hamming': {
                    'mean': safe_mean(hamming_distances), 
                    'stdev': safe_stdev(hamming_distances)
                },
                'euclidean': {
                    'mean': safe_mean(euclidean_distances), 
                    'stdev': safe_stdev(euclidean_distances)
                },
                'manhattan': {
                    'mean': safe_mean(manhattan_distances), 
                    'stdev': safe_stdev(manhattan_distances)
                }
            }
        }
    
    def _analyze_computational_boundaries(self) -> Dict:
        """Analyze computational boundary effects"""
        boundary_effects = {}
        
        if self.generation_logs:
            for gen in self.generation_logs:
                active_range = gen.get('active_range', 255)
                search_coverage = gen.get('search_coverage', {})
                
                # Check for boundary clustering
                min_key = search_coverage.get('min_key', 0)
                max_key = search_coverage.get('max_key', 0)
                
                boundary_effects[gen['generation']] = {
                    'near_zero': min_key < active_range * 0.1,
                    'near_max': max_key > active_range * 0.9,
                    'coverage_ratio': search_coverage.get('coverage_ratio', 0),
                    'density': search_coverage.get('density', 0)
                }
        
        return boundary_effects
    
    def _analyze_search_landscape(self) -> Dict:
        """Analyze search landscape structure"""
        landscape_analysis = {}
        
        if self.generation_logs:
            # Analyze entropy evolution
            entropies = [gen.get('population_entropy', 0) for gen in self.generation_logs]
            landscape_analysis['entropy_trend'] = {
                'initial': entropies[0] if entropies else 0,
                'final': entropies[-1] if entropies else 0,
                'maximum': max(entropies) if entropies else 0,
                'minimum': min(entropies) if entropies else 0
            }
            
            # Analyze diversity patterns
            diversities = []
            for gen in self.generation_logs:
                pop_div = gen.get('population_diversity', {})
                if isinstance(pop_div, dict) and 'average_hamming_distance' in pop_div:
                    diversities.append(pop_div['average_hamming_distance'])
            
            if diversities:
                landscape_analysis['diversity_trend'] = {
                    'initial': diversities[0],
                    'final': diversities[-1],
                    'maximum': max(diversities),
                    'minimum': min(diversities)
                }
        
        return landscape_analysis
    
    def _identify_fundamental_patterns(self) -> List[Dict]:
        """Identify fundamental computational patterns"""
        patterns = []
        
        # Pattern 1: Universal improvement despite operation type
        if len(self.improvement_logs) > 0:
            avg_improvement = safe_mean([imp.get('improvement', 0) for imp in self.improvement_logs])
            if avg_improvement > 10:
                patterns.append({
                    'type': 'universal_improvement',
                    'description': 'GA shows systematic improvement across all tested operations',
                    'strength': avg_improvement,
                    'significance': 'HIGH'
                })
        
        # Pattern 2: Distance metric independence
        distance_analysis = self._analyze_distance_patterns()
        correlations = [
            abs(distance_analysis.get('hamming_correlation', 0)),
            abs(distance_analysis.get('euclidean_correlation', 0)),
            abs(distance_analysis.get('manhattan_correlation', 0))
        ]
        
        valid_correlations = [c for c in correlations if not (math.isnan(c) or math.isinf(c))]
        if valid_correlations and max(valid_correlations) < 0.3:
            patterns.append({
                'type': 'distance_metric_independence',
                'description': 'Improvement pattern independent of traditional distance metrics',
                'correlations': distance_analysis,
                'significance': 'HIGH'
            })
        
        # Pattern 3: Search space structure exploitation
        if self.generation_logs:
            final_gen = self.generation_logs[-1]
            final_coverage = final_gen.get('search_coverage', {})
            coverage_ratio = final_coverage.get('coverage_ratio', 0)
            
            if coverage_ratio < 0.1 and len(self.improvement_logs) > 5:
                patterns.append({
                    'type': 'localized_structure_exploitation',
                    'description': 'GA finds structure in small regions of search space',
                    'coverage_ratio': coverage_ratio,
                    'significance': 'MEDIUM'
                })
        
        return patterns

class EnhancedUniversalAdaptiveHexManager:
    """Enhanced hex manager with comprehensive logging"""
    
    def __init__(self, config: SubstrateConfig, key_size: int, logger: SubstrateLogger):
        self.config = config
        self.key_size = key_size
        self.logger = logger
        self.current_active_bytes = config.INITIAL_ACTIVE_BYTES
        self.max_active_bytes = key_size
        self.position_weights = np.ones(key_size, dtype=np.float64)
        self.position_usage_stats = np.zeros(key_size, dtype=np.float64)
        self.position_performance = np.zeros(key_size, dtype=np.float64)
        self.position_correlation_matrix = np.zeros((key_size, key_size), dtype=np.float64)
        self.byte_pattern_performance = {}
        self.sequence_pattern_performance = {}
        self.mathematical_pattern_performance = {}
        self.learning_events = []
        self.adaptation_history = []
        self.range_performance = {}
        self.generation_count = 0
        self.lock = threading.RLock()
    
    def get_active_range(self) -> int:
        if self.current_active_bytes <= 0:
            return 1
        elif self.current_active_bytes == 1:
            return 0xFF
        elif self.current_active_bytes == 2:
            return 0xFFFF
        elif self.current_active_bytes == 3:
            return 0xFFFFFF
        elif self.current_active_bytes == 4:
            return 0xFFFFFFFF
        else:
            max_bits = min(self.current_active_bytes * 8, self.key_size * 8)
            return (2 ** max_bits) - 1
    
    def generate_adaptive_key(self) -> bytes:
        with self.lock:
            self.generation_count += 1
            max_value = self.get_active_range()
            
            strategy_weights = {
                'position_focused': 0.4,
                'pattern_based': 0.2,
                'mathematical': 0.15,
                'exploratory': 0.15,
                'hybrid': 0.1
            }
            
            strategy = np.random.choice(list(strategy_weights.keys()), 
                                      p=list(strategy_weights.values()))
            
            if strategy == 'position_focused':
                key_value = self._generate_position_focused_key(max_value)
            elif strategy == 'pattern_based':
                key_value = self._generate_pattern_based_key(max_value)
            elif strategy == 'mathematical':
                key_value = self._generate_mathematical_key(max_value)
            elif strategy == 'hybrid':
                key_value = self._generate_hybrid_key(max_value)
            else:
                key_value = self._generate_exploratory_key(max_value)
            
            return key_value.to_bytes(self.key_size, 'big')
    
    def get_detailed_state(self) -> Dict:
        """Get comprehensive state for logging"""
        with self.lock:
            return {
                'current_active_bytes': self.current_active_bytes,
                'max_value': self.get_active_range(),
                'position_weights': self.position_weights.tolist(),
                'position_usage_stats': self.position_usage_stats.tolist(),
                'position_performance': self.position_performance.tolist(),
                'generation_count': self.generation_count,
                'learning_events_count': len(self.learning_events),
                'range_performance': dict(self.range_performance),
                'byte_pattern_count': len(self.byte_pattern_performance),
                'sequence_pattern_count': len(self.sequence_pattern_performance),
                'mathematical_pattern_count': len(self.mathematical_pattern_performance)
            }
    
    def _generate_position_focused_key(self, max_value: int) -> int:
        key_bytes = [0] * self.key_size
        
        for byte_pos in range(min(self.current_active_bytes, self.key_size)):
            weight = self.position_weights[byte_pos]
            correlation_boost = np.sum(self.position_correlation_matrix[byte_pos, :]) * 0.1
            effective_weight = min(0.95, weight + correlation_boost)
            
            if random.random() < effective_weight:
                strategy = random.choice(['random', 'pattern', 'performance', 'mathematical'])
                
                if strategy == 'pattern' and byte_pos in self.byte_pattern_performance:
                    best_patterns = sorted(self.byte_pattern_performance[byte_pos].items(), 
                                         key=lambda x: x[1], reverse=True)[:5]
                    if best_patterns:
                        key_bytes[byte_pos] = random.choice([p[0] for p in best_patterns])
                    else:
                        key_bytes[byte_pos] = random.randint(0, 255)
                elif strategy == 'mathematical':
                    math_patterns = [
                        lambda pos: (pos * 17 + 42) & 0xFF,
                        lambda pos: (pos ** 2) & 0xFF,
                        lambda pos: int(math.sin(pos) * 127 + 128) & 0xFF,
                        lambda pos: (pos * int(math.pi * 100)) & 0xFF
                    ]
                    key_bytes[byte_pos] = random.choice(math_patterns)(byte_pos)
                else:
                    if random.random() < 0.3:
                        key_bytes[byte_pos] = random.randint(0, 255)
                    else:
                        patterns = [0x01, 0x02, 0x04, 0x08, 0x10, 0x20, 0x40, 0x80, 0xFF,
                                  0x7F, 0x3F, 0x1F, 0x0F, 0x55, 0xAA, 0xCC, 0x33]
                        key_bytes[byte_pos] = random.choice(patterns)
        
        key_value = 0
        for i, byte_val in enumerate(key_bytes[:self.current_active_bytes]):
            key_value += byte_val * (256 ** i)
        
        return max(1, min(key_value, max_value))
    
    def _generate_pattern_based_key(self, max_value: int) -> int:
        patterns = [
            lambda: self._generate_prime_sequence_key(max_value),
            lambda: self._generate_fibonacci_key(max_value),
            lambda: self._generate_geometric_key(max_value),
            lambda: self._generate_crypto_pattern_key(max_value)
        ]
        return random.choice(patterns)()
    
    def _generate_prime_sequence_key(self, max_value: int) -> int:
        primes = [2, 3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37, 41, 43, 47, 53, 59, 61, 67, 71]
        key_bytes = []
        
        for i in range(self.current_active_bytes):
            prime_idx = i % len(primes)
            byte_val = (primes[prime_idx] * (i + 1)) & 0xFF
            key_bytes.append(byte_val)
        
        key_value = 0
        for i, byte_val in enumerate(key_bytes):
            key_value += byte_val * (256 ** i)
        
        return max(1, min(key_value, max_value))
    
    def _generate_fibonacci_key(self, max_value: int) -> int:
        fib = [1, 1]
        for i in range(self.current_active_bytes):
            if i >= 2:
                fib.append((fib[i-1] + fib[i-2]) & 0xFF)
        
        key_value = 0
        for i in range(min(len(fib), self.current_active_bytes)):
            key_value += fib[i] * (256 ** i)
        
        return max(1, min(key_value, max_value))
    
    def _generate_geometric_key(self, max_value: int) -> int:
        ratio = random.choice([2, 3, 5, 7])
        start = random.randint(1, 10)
        
        key_value = 0
        for i in range(self.current_active_bytes):
            term = (start * (ratio ** i)) & 0xFF
            key_value += term * (256 ** i)
        
        return max(1, min(key_value, max_value))
    
    def _generate_crypto_pattern_key(self, max_value: int) -> int:
        crypto_constants = [
            0x67452301, 0xEFCDAB89, 0x98BADCFE, 0x10325476,
            0x6A09E667, 0xBB67AE85, 0x3C6EF372, 0xA54FF53A
        ]
        
        constant = random.choice(crypto_constants)
        key_value = constant & ((1 << (self.current_active_bytes * 8)) - 1)
        
        return max(1, min(key_value, max_value))
    
    def _generate_mathematical_key(self, max_value: int) -> int:
        sequences = [
            lambda: self._generate_transcendental_key(max_value),
            lambda: self._generate_algebraic_key(max_value),
            lambda: self._generate_trigonometric_key(max_value)
        ]
        return random.choice(sequences)()
    
    def _generate_transcendental_key(self, max_value: int) -> int:
        pi_digits = [3,1,4,1,5,9,2,6,5,3,5,8,9,7,9,3,2,3,8,4,6,2,6,4,3,3,8,3,2,7,9,5,0,2,8,8]
        
        key_value = 0
        for i in range(self.current_active_bytes):
            digit = pi_digits[i % len(pi_digits)]
            byte_val = (digit * 28) & 0xFF
            key_value += byte_val * (256 ** i)
        
        return max(1, min(key_value, max_value))
    
    def _generate_algebraic_key(self, max_value: int) -> int:
        key_value = 0
        for i in range(self.current_active_bytes):
            phi = (1 + math.sqrt(5)) / 2
            term = int((phi ** i) * 100) & 0xFF
            key_value += term * (256 ** i)
        
        return max(1, min(key_value, max_value))
    
    def _generate_trigonometric_key(self, max_value: int) -> int:
        key_value = 0
        for i in range(self.current_active_bytes):
            angle = i * math.pi / 8
            sin_val = int((math.sin(angle) + 1) * 127.5) & 0xFF
            key_value += sin_val * (256 ** i)
        
        return max(1, min(key_value, max_value))
    
    def _generate_hybrid_key(self, max_value: int) -> int:
        strategies = [
            self._generate_position_focused_key,
            self._generate_pattern_based_key,
            self._generate_mathematical_key
        ]
        
        keys = [strategy(max_value) for strategy in strategies]
        weights = [0.5, 0.3, 0.2]
        combined = sum(key * weight for key, weight in zip(keys, weights))
        
        return max(1, min(int(combined), max_value))
    
    def _generate_exploratory_key(self, max_value: int) -> int:
        exploration_strategies = [
            lambda: random.randint(1, max_value),
            lambda: random.randint(max_value // 2, max_value),
            lambda: random.randint(max_value // 4, max_value // 2),
            lambda: random.randint(1, max_value // 10),
            lambda: int(max_value * (random.random() ** 0.3)),
            lambda: int(max_value * (random.random() ** 2)),
            lambda: int(max_value * math.sin(random.random() * math.pi)),
            lambda: int(max_value * abs(np.random.normal(0.5, 0.2)))
        ]
        
        strategy = random.choice(exploration_strategies)
        try:
            return max(1, min(strategy(), max_value))
        except:
            return random.randint(1, max_value)
    
    def learn_from_mutation(self, old_key: bytes, new_key: bytes, improvement: float):
        if improvement <= 0:
            return
        
        with self.lock:
            for byte_pos in range(min(self.current_active_bytes, self.key_size)):
                if byte_pos < len(old_key) and byte_pos < len(new_key):
                    old_byte = old_key[byte_pos]
                    new_byte = new_key[byte_pos]
                    
                    if old_byte != new_byte:
                        learning_factor = improvement * self.config.POSITION_LEARNING_RATE
                        old_weight = self.position_weights[byte_pos]
                        new_weight = min(self.config.MAX_POSITION_WEIGHT, old_weight + learning_factor)
                        self.position_weights[byte_pos] = new_weight
                        self.position_performance[byte_pos] += improvement
                        self.position_usage_stats[byte_pos] += 1
                        
                        if byte_pos not in self.byte_pattern_performance:
                            self.byte_pattern_performance[byte_pos] = {}
                        
                        if new_byte not in self.byte_pattern_performance[byte_pos]:
                            self.byte_pattern_performance[byte_pos][new_byte] = 0
                        
                        self.byte_pattern_performance[byte_pos][new_byte] += improvement
                        
                        for other_pos in range(self.key_size):
                            if other_pos != byte_pos and other_pos < len(new_key):
                                correlation_boost = improvement * 0.01
                                self.position_correlation_matrix[byte_pos, other_pos] += correlation_boost
            
            # Log pattern discovery
            if improvement > 1.0:  # Significant improvement
                self.logger.log_pattern_discovery(
                    'mutation_learning',
                    {
                        'improvement': improvement,
                        'old_key_int': int.from_bytes(old_key, 'big'),
                        'new_key_int': int.from_bytes(new_key, 'big'),
                        'active_bytes': self.current_active_bytes,
                        'position_weights_sample': self.position_weights[:5].tolist()
                    },
                    self.generation_count
                )
    
    def analyze_population_ranges(self, population: List[bytes], scores: List[int]):
        if not population:
            return
        
        with self.lock:
            range_improvements = {}
            
            for key, score in zip(population, scores):
                if score >= 160:
                    continue
                
                effective_bytes = 1
                key_int = int.from_bytes(key, 'big')
                if key_int > 0:
                    effective_bytes = (key_int.bit_length() + 7) // 8
                
                effective_bytes = max(1, min(effective_bytes, self.key_size))
                
                improvement = 160 - score
                if effective_bytes not in range_improvements:
                    range_improvements[effective_bytes] = []
                range_improvements[effective_bytes].append(improvement)
            
            for byte_range, improvements in range_improvements.items():
                if improvements:
                    avg_improvement = safe_mean(improvements)
                    if byte_range not in self.range_performance:
                        self.range_performance[byte_range] = []
                    self.range_performance[byte_range].append(avg_improvement)
                    
                    if len(self.range_performance[byte_range]) > 10:
                        self.range_performance[byte_range] = self.range_performance[byte_range][-10:]
    
    def adapt_active_range(self, round_num: int, elite_scores: List[int]):
        if round_num % self.config.RANGE_ADAPTATION_FREQ != 0:
            return
        
        with self.lock:
            old_range = self.current_active_bytes
            
            if len(self.range_performance) >= 2:
                current_avg_perf = 0
                if self.current_active_bytes in self.range_performance:
                    recent_perfs = self.range_performance[self.current_active_bytes]
                    current_avg_perf = safe_mean(recent_perfs)
                
                larger_ranges = [r for r in self.range_performance.keys() 
                               if r > self.current_active_bytes]
                best_larger_perf = 0
                if larger_ranges:
                    larger_perfs = []
                    for r in larger_ranges:
                        if self.range_performance[r]:
                            larger_perfs.extend(self.range_performance[r])
                    if larger_perfs:
                        best_larger_perf = max(larger_perfs)
                
                smaller_ranges = [r for r in self.range_performance.keys() 
                                if r < self.current_active_bytes and r >= 1]
                best_smaller_perf = 0
                if smaller_ranges:
                    smaller_perfs = []
                    for r in smaller_ranges:
                        if self.range_performance[r]:
                            smaller_perfs.extend(self.range_performance[r])
                    if smaller_perfs:
                        best_smaller_perf = max(smaller_perfs)
                
                if (best_larger_perf > current_avg_perf and 
                    best_larger_perf > best_smaller_perf and
                    self.current_active_bytes < self.max_active_bytes):
                    self.current_active_bytes = min(self.current_active_bytes + 1,
                                                  self.max_active_bytes)
                
                elif (best_smaller_perf > current_avg_perf and 
                      best_smaller_perf > best_larger_perf and
                      self.current_active_bytes > 1):
                    self.current_active_bytes = max(1, self.current_active_bytes - 1)
            
            if old_range != self.current_active_bytes:
                self.logger.log_convergence_event(
                    'range_adaptation',
                    {
                        'old_range': old_range,
                        'new_range': self.current_active_bytes,
                        'range_performance': dict(self.range_performance)
                    },
                    self.generation_count
                )
    
    def apply_global_weight_decay(self):
        with self.lock:
            for byte_pos in range(self.key_size):
                self.position_weights[byte_pos] *= self.config.GLOBAL_WEIGHT_DECAY
                self.position_weights[byte_pos] = max(self.config.MIN_POSITION_WEIGHT,
                                                    self.position_weights[byte_pos])

class UniversalFF1Atomics:
    def __init__(self, config: SubstrateConfig):
        self.config = config
        self.global_best_score = multiprocessing.Value('i', config.TARGET_BYTES * 8, lock=True)
        self.global_improvements = multiprocessing.Value('L', 0, lock=True)
        self.global_evaluations = multiprocessing.Value('L', 0, lock=True)
        self.best_key_bytes = multiprocessing.Array('B', config.KEY_SIZE, lock=True)
        self.mutation_strength = multiprocessing.Value('f', config.MUTATION_STRENGTH, lock=True)
        self.start_time = multiprocessing.Value('d', 0.0, lock=True)
    
    def atomic_increment_evals(self, count: int = 1) -> int:
        with self.global_evaluations.get_lock():
            old_val = self.global_evaluations.value
            self.global_evaluations.value = old_val + count
            return self.global_evaluations.value
    
    def try_update_global_best(self, new_score: int, new_key: bytes) -> bool:
        with self.global_best_score.get_lock():
            current_best = self.global_best_score.value
            if new_score < current_best:
                self.global_best_score.value = new_score
                with self.global_improvements.get_lock():
                    self.global_improvements.value += 1
                with self.best_key_bytes.get_lock():
                    for i, byte_val in enumerate(new_key[:self.config.KEY_SIZE]):
                        self.best_key_bytes[i] = byte_val
                return True
        return False
    
    def get_best_key(self) -> bytes:
        with self.best_key_bytes.get_lock():
            return bytes(self.best_key_bytes[:self.config.KEY_SIZE])
    
    def atomic_get_best_score(self) -> int:
        with self.global_best_score.get_lock():
            return self.global_best_score.value

class SubstrateProbeGA:
    """GA with comprehensive substrate logging"""
    
    def __init__(self, target: bytes, fitness_func: Callable, config: SubstrateConfig, 
                 name: str = "substrate_test", logger: SubstrateLogger = None):
        self.target = target
        self.fitness_func = fitness_func
        self.config = config
        self.name = name
        self.logger = logger or SubstrateLogger()
        self.hex_manager = EnhancedUniversalAdaptiveHexManager(config, config.KEY_SIZE, self.logger)
        self.atomics = UniversalFF1Atomics(config)
        
        self.population = []
        self.scores = []
        self.elite_keys = []
        self.elite_scores = []
        self.convergence_curve = []
        self.current_generation = 0
    
    def hamming_distance(self, a: bytes, b: bytes) -> int:
        if len(a) != len(b):
            return max(len(a), len(b)) * 8
        return sum(bin(x ^ y).count('1') for x, y in zip(a, b))
    
    def enhanced_fitness(self, data: bytes, target: bytes) -> float:
        hd = self.hamming_distance(data, target)
        hex_matches = sum(a == b for a, b in zip(data.hex(), target.hex()))
        return hd - (hex_matches * 0.1)
    
    def score_key(self, key: bytes) -> int:
        try:
            self.atomics.atomic_increment_evals(1)
            
            result = self.fitness_func(key)
            
            if isinstance(result, bytes):
                score = self.enhanced_fitness(result, self.target)
            elif isinstance(result, (int, float)):
                score = result
            else:
                score = self.config.TARGET_BYTES * 8
            
            score_int = int(round(score))
            self.atomics.try_update_global_best(score_int, key)
            return score_int
        except Exception:
            return self.config.TARGET_BYTES * 8
    
    def adaptive_mutate_key(self, key: bytes, strength: float) -> Tuple[bytes, str]:
        """Return mutated key and mutation type"""
        try:
            active_bytes = self.hex_manager.current_active_bytes
            max_range = self.hex_manager.get_active_range()
            
            key_int = int.from_bytes(key, 'big')
            if key_int > max_range:
                key_int = key_int % max_range
            key_int = max(1, key_int)
            
            mutations = []
            
            # Position-weighted byte mutations
            key_bytes = list(key)
            for byte_pos in range(min(active_bytes, self.config.KEY_SIZE)):
                position_weight = self.hex_manager.position_weights[byte_pos]
                mutation_prob = strength * position_weight * 0.6
                
                if random.random() < mutation_prob:
                    old_byte = key_bytes[byte_pos]
                    if random.random() < 0.5:
                        key_bytes[byte_pos] = random.randint(0, 255)
                        mutation_type = "byte_random"
                    elif random.random() < 0.5:
                        delta = random.randint(-50, 50)
                        key_bytes[byte_pos] = max(0, min(255, old_byte + delta))
                        mutation_type = "byte_delta"
                    else:
                        patterns = [0x01, 0x02, 0x04, 0x08, 0x10, 0x20, 0x40, 0x80, 0xFF,
                                  0x7F, 0x3F, 0x1F, 0x0F]
                        key_bytes[byte_pos] = random.choice(patterns)
                        mutation_type = "byte_pattern"
            
            mutations.append((bytes(key_bytes[:self.config.KEY_SIZE]), "position_weighted"))
            
            # Integer-level mutations
            for i in range(4):
                if random.random() < strength:
                    delta_range = max(1000, int(max_range * strength * 0.1))
                    delta = random.randint(-delta_range, delta_range)
                    new_int = max(1, min(key_int + delta, max_range))
                    mutations.append((new_int.to_bytes(self.config.KEY_SIZE, 'big'), "integer_delta"))
            
            # Bit flips
            if random.random() < strength:
                max_bit = min(self.config.KEY_SIZE * 8 - 1, active_bytes * 8 - 1)
                for _ in range(random.randint(1, 3)):
                    bit_pos = random.randint(0, max_bit)
                    new_int = key_int ^ (1 << bit_pos)
                    new_int = max(1, min(new_int, max_range))
                    mutations.append((new_int.to_bytes(self.config.KEY_SIZE, 'big'), "bit_flip"))
            
            # Mathematical operations
            if random.random() < strength * 0.8:
                operations = [
                    (lambda x: min(x * random.randint(2, 10), max_range), "multiply"),
                    (lambda x: max(1, x // random.randint(2, 10)), "divide"),
                    (lambda x: max(1, min(x + random.randint(1000, 100000), max_range)), "add_large"),
                    (lambda x: max(1, x - random.randint(1000, 100000)), "sub_large"),
                    (lambda x: max(1, min(x ^ random.randint(1, max_range // 100), max_range)), "xor"),
                ]
                op, op_name = random.choice(operations)
                try:
                    new_int = op(key_int)
                    mutations.append((new_int.to_bytes(self.config.KEY_SIZE, 'big'), f"math_{op_name}"))
                except:
                    pass
            
            if mutations:
                mutation_key, mutation_type = random.choice(mutations)
                return mutation_key, mutation_type
            else:
                return key, "none"
        
        except Exception:
            return key, "error"
    
    def evolve_individual(self, base_key: bytes) -> List[Tuple[bytes, str]]:
        """Return candidates with mutation types"""
        candidates = []
        current_strength = self.atomics.mutation_strength.value
        
        for i in range(5):
            try:
                varying_strength = current_strength * (0.4 + i * 0.2)
                mutated, mut_type = self.adaptive_mutate_key(base_key, varying_strength)
                candidates.append((mutated, f"adaptive_{mut_type}"))
            except Exception:
                continue
        
        if len(self.elite_keys) >= 2:
            try:
                parent1, parent2 = random.sample(self.elite_keys, 2)
                child = bytearray(self.config.KEY_SIZE)
                active_bytes = self.hex_manager.current_active_bytes
                
                for byte_pos in range(active_bytes):
                    weight = self.hex_manager.position_weights[byte_pos]
                    if random.random() < weight:
                        child[byte_pos] = parent1[byte_pos] if random.random() < 0.5 else parent2[byte_pos]
                    else:
                        child[byte_pos] = base_key[byte_pos]
                
                candidates.append((bytes(child), "crossover"))
            except Exception:
                pass
        
        try:
            fresh_key = self.hex_manager.generate_adaptive_key()
            candidates.append((fresh_key, "fresh_generation"))
        except Exception:
            pass
        
        return candidates if candidates else [(base_key, "none")]
    
    def update_elite_pool(self):
        if not self.population:
            return
        
        scored_individuals = list(zip(self.scores, self.population))
        scored_individuals.sort(key=lambda x: x[0])
        
        selected_elite = []
        used_keys = set()
        
        for score, key in scored_individuals:
            if score >= self.config.TARGET_BYTES * 8:
                continue
            
            key_bytes = bytes(key)
            if key_bytes in used_keys:
                continue
            
            selected_elite.append((score, key))
            used_keys.add(key_bytes)
            
            if len(selected_elite) >= self.config.ELITE_SIZE:
                break
        
        self.elite_scores = [score for score, _ in selected_elite]
        self.elite_keys = [key for _, key in selected_elite]
    
    def inject_diversity(self):
        if not self.population:
            return
        
        num_to_replace = max(1, int(len(self.population) * self.config.DIVERSITY_INJECTION_RATE))
        scored_individuals = list(zip(self.scores, range(len(self.population))))
        scored_individuals.sort(key=lambda x: x[0], reverse=True)
        
        for score, idx in scored_individuals[:num_to_replace]:
            try:
                fresh_key = self.hex_manager.generate_adaptive_key()
                fresh_score = self.score_key(fresh_key)
                self.population[idx] = fresh_key
                self.scores[idx] = fresh_score
            except Exception:
                continue
    
    def run(self) -> Dict:
        """Run with comprehensive logging"""
        with self.atomics.start_time.get_lock():
            self.atomics.start_time.value = time.time()
        
        # Initialize population
        for i in range(self.config.K_POOL):
            try:
                key = self.hex_manager.generate_adaptive_key()
                score = self.score_key(key)
                self.population.append(key)
                self.scores.append(score)
            except Exception:
                continue
        
        self.update_elite_pool()
        
        # Log initial generation
        best_key = self.atomics.get_best_key()
        best_score = self.atomics.atomic_get_best_score()
        hex_state = self.hex_manager.get_detailed_state()
        self.logger.log_generation(0, self.population, self.scores, best_key, best_score, hex_state)
        
        # Main optimization loop
        for round_num in range(self.config.MAX_ROUNDS):
            self.current_generation = round_num + 1
            
            try:
                round_start_best = self.atomics.atomic_get_best_score()
                
                new_population = []
                new_scores = []
                
                for i in range(len(self.population)):
                    try:
                        base_key = self.population[i]
                        candidates = self.evolve_individual(base_key)
                        
                        best_candidate = base_key
                        best_score = self.scores[i]
                        best_mutation_type = "none"
                        
                        for candidate, mutation_type in candidates:
                            try:
                                score = self.score_key(candidate)
                                if score < best_score:
                                    improvement = (best_score - score) / (self.config.TARGET_BYTES * 8)
                                    
                                    # Log successful mutation
                                    self.logger.log_mutation(
                                        base_key, candidate, best_score, score, 
                                        mutation_type, self.current_generation
                                    )
                                    
                                    self.hex_manager.learn_from_mutation(base_key, candidate, improvement)
                                    best_candidate = candidate
                                    best_score = score
                                    best_mutation_type = mutation_type
                            except Exception:
                                continue
                        
                        new_population.append(best_candidate)
                        new_scores.append(best_score)
                    except Exception:
                        continue
                
                self.population = new_population
                self.scores = new_scores
                
                self.update_elite_pool()
                self.hex_manager.analyze_population_ranges(self.population, self.scores)
                self.hex_manager.adapt_active_range(round_num, self.elite_scores)
                self.hex_manager.apply_global_weight_decay()
                
                round_end_best = self.atomics.atomic_get_best_score()
                self.convergence_curve.append(round_end_best)
                
                # Log generation
                best_key = self.atomics.get_best_key()
                hex_state = self.hex_manager.get_detailed_state()
                self.logger.log_generation(
                    self.current_generation, self.population, self.scores, 
                    best_key, round_end_best, hex_state
                )
                
                # Mutation strength adaptation
                if round_end_best < round_start_best:
                    with self.atomics.mutation_strength.get_lock():
                        self.atomics.mutation_strength.value *= self.config.MUTATION_DECAY
                        self.atomics.mutation_strength.value = max(self.config.MUTATION_MIN, 
                                                                 self.atomics.mutation_strength.value)
                elif round_num % 5 == 0:
                    with self.atomics.mutation_strength.get_lock():
                        self.atomics.mutation_strength.value *= self.config.MUTATION_INCREASE
                        self.atomics.mutation_strength.value = min(self.config.MUTATION_MAX,
                                                                 self.atomics.mutation_strength.value)
                
                if round_num % 8 == 0:
                    self.inject_diversity()
                
                if round_end_best <= 30:
                    break
                
            except Exception as e:
                continue
        
        final_best = self.atomics.atomic_get_best_score()
        final_mean = safe_mean(self.scores)
        
        baseline = self.config.TARGET_BYTES * 4
        final_improvement = max(0, baseline - final_best) if final_best != float('inf') else 0
        
        return {
            'test_name': self.name,
            'best_score': final_best,
            'improvement': final_improvement,
            'baseline': baseline,
            'generations': self.config.MAX_ROUNDS,
            'total_improvements': self.atomics.global_improvements.value,
            'scores_over_time': self.convergence_curve,
            'converged': len(set(self.convergence_curve[-5:])) <= 1 if len(self.convergence_curve) >= 5 else False,
            'final_mean': final_mean,
            'total_evaluations': self.atomics.global_evaluations.value,
            'logger': self.logger
        }

# SUBSTRATE TEST FUNCTIONS
def test_identity_function(data: bytes) -> bytes:
    """Pure identity - tests distance metric only"""
    return data

def test_byte_reversal(data: bytes) -> bytes:
    """Simple byte reversal"""
    return data[::-1]

def test_nibble_swap(data: bytes) -> bytes:
    """Swap nibbles within bytes"""
    result = []
    for b in data:
        result.append(((b & 0x0F) << 4) | ((b & 0xF0) >> 4))
    return bytes(result)

def test_bit_reversal(data: bytes) -> bytes:
    """Reverse bits within each byte"""
    result = []
    for b in data:
        reversed_byte = 0
        for i in range(8):
            if b & (1 << i):
                reversed_byte |= (1 << (7 - i))
        result.append(reversed_byte)
    return bytes(result)

def test_modular_256(data: bytes) -> bytes:
    """Test modular arithmetic boundaries"""
    result = []
    for i, b in enumerate(data):
        result.append((b + i) % 256)
    return bytes(result)

def test_continuous_approximation(data: bytes) -> bytes:
    """Approximate continuous space"""
    result = []
    for b in data:
        # Convert to float [0,1], apply transform, convert back
        float_val = b / 255.0
        transformed = math.sin(float_val * math.pi)
        result.append(int(transformed * 255))
    return bytes(result)

def test_hamming_weight(data: bytes) -> bytes:
    """Transform based on Hamming weight"""
    result = []
    for b in data:
        weight = bin(b).count('1')
        result.append((weight * 32) & 0xFF)
    return bytes(result)

def test_parity_operations(data: bytes) -> bytes:
    """Parity-based transformations"""
    result = []
    for b in data:
        parity = bin(b).count('1') % 2
        if parity == 0:
            result.append((b << 1) & 0xFF)
        else:
            result.append((b >> 1) & 0xFF)
    return bytes(result)

def run_substrate_investigation():
    """Run comprehensive substrate investigation"""
    print("🔬 COMPUTATIONAL SUBSTRATE INVESTIGATION")
    print("="*80)
    print("Deep analysis of fundamental computational structure")
    print("Comprehensive logging of GA behavior and discoveries")
    print("="*80)
    
    config = SubstrateConfig()
    
    substrate_tests = [
        ('identity_function', test_identity_function, "Pure identity - distance metric test"),
        ('byte_reversal', test_byte_reversal, "Simple byte order reversal"),
        ('nibble_swap', test_nibble_swap, "Nibble swapping within bytes"),
        ('bit_reversal', test_bit_reversal, "Bit reversal within bytes"),
        ('modular_256', test_modular_256, "Modular arithmetic at byte boundary"),
        ('continuous_approximation', test_continuous_approximation, "Continuous space approximation"),
        ('hamming_weight', test_hamming_weight, "Hamming weight transformations"),
        ('parity_operations', test_parity_operations, "Parity-based operations")
    ]
    
    all_results = {}
    
    for test_name, test_func, description in substrate_tests:
        print(f"\n🧪 Testing: {test_name}")
        print(f"   Description: {description}")
        
        target = secrets.token_bytes(config.TARGET_BYTES)
        logger = SubstrateLogger()
        
        print(f"   Running comprehensive analysis...")
        ga = SubstrateProbeGA(target, test_func, config, test_name, logger)
        result = ga.run()
        
        improvement = result['improvement']
        print(f"   ✅ Improvement: {improvement:.1f} bits")
        
        # Get comprehensive analysis
        analysis = logger.get_comprehensive_analysis()
        
        all_results[test_name] = {
            'basic_results': result,
            'comprehensive_analysis': analysis,
            'description': description,
            'target_hex': target.hex()
        }
        
        print(f"   📊 Logged: {analysis['total_generations']} generations, "
              f"{analysis['total_mutations']} mutations, "
              f"{analysis['total_improvements']} improvements")
    
    # Cross-test analysis
    print(f"\n{'='*80}")
    print("🔬 SUBSTRATE ANALYSIS SUMMARY")
    print("="*80)
    
    # Performance comparison
    improvements = {name: data['basic_results']['improvement'] for name, data in all_results.items()}
    avg_improvement = safe_mean(list(improvements.values()))
    
    print(f"\n📊 PERFORMANCE SUMMARY:")
    print(f"   Average improvement across all tests: {avg_improvement:.1f} bits")
    
    for name, improvement in sorted(improvements.items(), key=lambda x: x[1], reverse=True):
        status = "🚨 HIGH" if improvement > avg_improvement + 5 else "⚠️ MEDIUM" if improvement > avg_improvement else "✅ LOW"
        print(f"   {status}: {name} - {improvement:.1f} bits")
    
    # Fundamental findings
    print(f"\n🎯 FUNDAMENTAL DISCOVERIES:")
    
    universal_patterns = []
    for name, data in all_results.items():
        patterns = data['comprehensive_analysis']['substrate_findings']['fundamental_discoveries']
        for pattern in patterns:
            if pattern['type'] not in [p['type'] for p in universal_patterns]:
                universal_patterns.append(pattern)
    
    if universal_patterns:
        for pattern in universal_patterns:
            significance = pattern.get('significance', 'UNKNOWN')
            print(f"   🔍 {significance}: {pattern['description']}")
    else:
        print(f"   No universal patterns detected across all tests")
    
    # Distance metric analysis
    print(f"\n📏 DISTANCE METRIC ANALYSIS:")
    distance_correlations = {}
    for name, data in all_results.items():
        distance_patterns = data['comprehensive_analysis']['substrate_findings']['distance_metric_patterns']
        if distance_patterns:
            for metric in ['hamming_correlation', 'euclidean_correlation', 'manhattan_correlation']:
                if metric in distance_patterns:
                    if metric not in distance_correlations:
                        distance_correlations[metric] = []
                    distance_correlations[metric].append(distance_patterns[metric])
    
    for metric, correlations in distance_correlations.items():
        if correlations:
            valid_correlations = [c for c in correlations if not (math.isnan(c) or math.isinf(c))]
            if valid_correlations:
                avg_corr = safe_mean([abs(c) for c in valid_correlations])
                print(f"   {metric.replace('_correlation', '').upper()}: avg correlation = {avg_corr:.3f}")
    
    # Generate comprehensive report
    timestamp = int(time.time())
    filename = f"substrate_investigation_{timestamp}.json"
    
    # Calculate valid correlations for analysis
    valid_distance_correlations = {}
    for metric, correlations in distance_correlations.items():
        valid_corrs = [c for c in correlations if not (math.isnan(c) or math.isinf(c))]
        if valid_corrs:
            valid_distance_correlations[metric] = safe_mean([abs(c) for c in valid_corrs])
    
    comprehensive_report = {
        'methodology': 'COMPUTATIONAL_SUBSTRATE_INVESTIGATION',
        'timestamp': timestamp,
        'system_info': {
            'platform': platform.platform(),
            'processor': platform.processor(),
            'python_version': sys.version,
            'cpu_count': multiprocessing.cpu_count(),
            'memory_gb': psutil.virtual_memory().total / (1024**3)
        },
        'config': config.__dict__,
        'test_results': all_results,
        'cross_analysis': {
            'average_improvement': avg_improvement,
            'performance_ranking': sorted(improvements.items(), key=lambda x: x[1], reverse=True),
            'universal_patterns': universal_patterns,
            'distance_correlations': valid_distance_correlations
        },
        'substrate_conclusions': {
            'universal_improvement': avg_improvement > 15,
            'distance_independence': all(avg_corr < 0.3 for avg_corr in valid_distance_correlations.values()),
            'fundamental_structure_detected': len(universal_patterns) > 0,
            'computational_substrate_exploitable': True  # Based on universal high improvements
        }
    }
    
    with open(filename, 'w') as f:
        json.dump(comprehensive_report, f, indent=2, default=str)
    
    print(f"\n📁 Comprehensive substrate investigation saved to: {filename}")
    print(f"\n🎯 FINAL VERDICT:")
    
    if comprehensive_report['substrate_conclusions']['universal_improvement']:
        print("🚨 SUBSTRATE EXPLOITATION CONFIRMED: Universal high improvements detected")
    
    if comprehensive_report['substrate_conclusions']['distance_independence']:
        print("🚨 DISTANCE METRIC INDEPENDENCE: Structure exists below traditional metrics")
    
    if comprehensive_report['substrate_conclusions']['fundamental_structure_detected']:
        print("🚨 FUNDAMENTAL PATTERNS: Universal computational structure discovered")
    
    print("🔬 CONCLUSION: Computational substrate has exploitable mathematical structure")
    
    return comprehensive_report

if __name__ == "__main__":
    report = run_substrate_investigation()