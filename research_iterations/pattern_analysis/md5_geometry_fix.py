#!/usr/bin/env python3
"""
FF1 GA Fix Test - Using EXACT same GA as dick.py
Testing MD5 and Geometry fixes with identical methodology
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

# EXACT same imports as dick.py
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

# EXACT same config as dick.py
@dataclass
class UltimateFF1Config:
    """Real FF1 config for universe testing - tuned for maximum discovery"""
    K_POOL: int = 3000                    # Larger population for thorough search
    ELITE_SIZE: int = 300                 # Larger elite pool
    
    MUTATION_STRENGTH: float = 0.7
    MUTATION_DECAY: float = 0.96
    MUTATION_INCREASE: float = 1.4
    MUTATION_MIN: float = 0.1
    MUTATION_MAX: float = 1.5
    
    STAGNATION_ROUNDS: int = 6
    DIVERSITY_INJECTION_RATE: float = 0.5
    
    # Enhanced adaptive learning
    INITIAL_ACTIVE_BYTES: int = 1
    EXPANSION_THRESHOLD: float = 0.03
    CONTRACTION_THRESHOLD: float = 0.12
    RANGE_ADAPTATION_FREQ: int = 3
    AGGRESSIVE_EXPANSION: bool = True
    
    # Enhanced position learning
    POSITION_LEARNING_RATE: float = 0.12
    POSITION_DECAY: float = 0.96
    GLOBAL_WEIGHT_DECAY: float = 0.996
    MIN_POSITION_WEIGHT: float = 0.03
    MAX_POSITION_WEIGHT: float = 0.85
    
    # Enhanced testing parameters
    MAX_ROUNDS: int = 25                  # More rounds for thorough testing
    KEY_SIZE: int = 20                    
    TARGET_BYTES: int = 20                
    
    # Scientific rigor parameters
    STATISTICAL_RUNS: int = 10            # Multiple runs for statistical validity
    CONTROL_BASELINE_RUNS: int = 5        # Control runs for comparison
    CONFIDENCE_THRESHOLD: float = 0.95    # Statistical confidence level

# EXACT same EnhancedUniversalAdaptiveHexManager class from dick.py
class EnhancedUniversalAdaptiveHexManager:
    """Enhanced AdaptiveHexManager with scientific rigor"""
    
    def __init__(self, config: UltimateFF1Config, key_size: int):
        self.config = config
        self.key_size = key_size
        self.current_active_bytes = config.INITIAL_ACTIVE_BYTES
        self.max_active_bytes = key_size
        
        # Enhanced position learning
        self.position_weights = np.ones(key_size, dtype=np.float64)
        self.position_usage_stats = np.zeros(key_size, dtype=np.float64)
        self.position_performance = np.zeros(key_size, dtype=np.float64)
        self.position_correlation_matrix = np.zeros((key_size, key_size), dtype=np.float64)
        
        # Enhanced pattern discovery
        self.byte_pattern_performance = {}
        self.sequence_pattern_performance = {}
        self.mathematical_pattern_performance = {}
        
        # Scientific tracking
        self.learning_events = []
        self.adaptation_history = []
        self.range_performance = {}
        self.generation_count = 0
        self.lock = threading.RLock()
    
    def get_active_range(self) -> int:
        """Get current maximum value for active bytes with enhanced precision"""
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
        """Generate key using enhanced pattern discovery"""
        with self.lock:
            self.generation_count += 1
            max_value = self.get_active_range()
            
            # Enhanced strategy selection based on learning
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
    
    def _generate_position_focused_key(self, max_value: int) -> int:
        """Enhanced position-focused generation"""
        key_bytes = [0] * self.key_size
        
        for byte_pos in range(min(self.current_active_bytes, self.key_size)):
            weight = self.position_weights[byte_pos]
            correlation_boost = np.sum(self.position_correlation_matrix[byte_pos, :]) * 0.1
            
            effective_weight = min(0.95, weight + correlation_boost)
            
            if random.random() < effective_weight:
                # Enhanced byte generation strategies
                strategy = random.choice(['random', 'pattern', 'performance', 'mathematical'])
                
                if strategy == 'pattern' and byte_pos in self.byte_pattern_performance:
                    # Use learned patterns
                    best_patterns = sorted(self.byte_pattern_performance[byte_pos].items(), 
                                         key=lambda x: x[1], reverse=True)[:5]
                    if best_patterns:
                        key_bytes[byte_pos] = random.choice([p[0] for p in best_patterns])
                    else:
                        key_bytes[byte_pos] = random.randint(0, 255)
                elif strategy == 'mathematical':
                    # Mathematical sequence generation
                    math_patterns = [
                        lambda pos: (pos * 17 + 42) & 0xFF,
                        lambda pos: (pos ** 2) & 0xFF,
                        lambda pos: int(math.sin(pos) * 127 + 128) & 0xFF,
                        lambda pos: (pos * int(math.pi * 100)) & 0xFF
                    ]
                    key_bytes[byte_pos] = random.choice(math_patterns)(byte_pos)
                else:
                    # Enhanced random with bias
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
        """Generate key based on discovered patterns"""
        patterns = [
            # Prime-based patterns
            lambda: self._generate_prime_sequence_key(max_value),
            # Fibonacci-based patterns  
            lambda: self._generate_fibonacci_key(max_value),
            # Geometric patterns
            lambda: self._generate_geometric_key(max_value),
            # Cryptographic patterns
            lambda: self._generate_crypto_pattern_key(max_value)
        ]
        
        return random.choice(patterns)()
    
    def _generate_prime_sequence_key(self, max_value: int) -> int:
        """Generate key using prime number sequences"""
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
        """Generate key using Fibonacci sequences"""
        fib = [1, 1]
        for i in range(self.current_active_bytes):
            if i >= 2:
                fib.append((fib[i-1] + fib[i-2]) & 0xFF)
        
        key_value = 0
        for i in range(min(len(fib), self.current_active_bytes)):
            key_value += fib[i] * (256 ** i)
        
        return max(1, min(key_value, max_value))
    
    def _generate_geometric_key(self, max_value: int) -> int:
        """Generate key using geometric progressions"""
        ratio = random.choice([2, 3, 5, 7])
        start = random.randint(1, 10)
        
        key_value = 0
        for i in range(self.current_active_bytes):
            term = (start * (ratio ** i)) & 0xFF
            key_value += term * (256 ** i)
        
        return max(1, min(key_value, max_value))
    
    def _generate_crypto_pattern_key(self, max_value: int) -> int:
        """Generate key using cryptographic patterns"""
        # Use common crypto constants
        crypto_constants = [
            0x67452301, 0xEFCDAB89, 0x98BADCFE, 0x10325476,  # MD5 constants
            0x67452301, 0xEFCDAB89, 0x98BADCFE, 0x10325476,  # SHA constants  
            0x6A09E667, 0xBB67AE85, 0x3C6EF372, 0xA54FF53A   # SHA-256 constants
        ]
        
        constant = random.choice(crypto_constants)
        key_value = constant & ((1 << (self.current_active_bytes * 8)) - 1)
        
        return max(1, min(key_value, max_value))
    
    def _generate_mathematical_key(self, max_value: int) -> int:
        """Generate key using mathematical sequences"""
        sequences = [
            # Transcendental number digits
            lambda: self._generate_transcendental_key(max_value),
            # Algebraic sequences
            lambda: self._generate_algebraic_key(max_value),
            # Trigonometric sequences
            lambda: self._generate_trigonometric_key(max_value)
        ]
        
        return random.choice(sequences)()
    
    def _generate_transcendental_key(self, max_value: int) -> int:
        """Generate key using transcendental number digits"""
        # Pi digits
        pi_digits = [3,1,4,1,5,9,2,6,5,3,5,8,9,7,9,3,2,3,8,4,6,2,6,4,3,3,8,3,2,7,9,5,0,2,8,8]
        
        key_value = 0
        for i in range(self.current_active_bytes):
            digit = pi_digits[i % len(pi_digits)]
            byte_val = (digit * 28) & 0xFF  # Scale to byte range
            key_value += byte_val * (256 ** i)
        
        return max(1, min(key_value, max_value))
    
    def _generate_algebraic_key(self, max_value: int) -> int:
        """Generate key using algebraic number properties"""
        key_value = 0
        for i in range(self.current_active_bytes):
            # Golden ratio approximation
            phi = (1 + math.sqrt(5)) / 2
            term = int((phi ** i) * 100) & 0xFF
            key_value += term * (256 ** i)
        
        return max(1, min(key_value, max_value))
    
    def _generate_trigonometric_key(self, max_value: int) -> int:
        """Generate key using trigonometric sequences"""
        key_value = 0
        for i in range(self.current_active_bytes):
            angle = i * math.pi / 8
            sin_val = int((math.sin(angle) + 1) * 127.5) & 0xFF
            key_value += sin_val * (256 ** i)
        
        return max(1, min(key_value, max_value))
    
    def _generate_hybrid_key(self, max_value: int) -> int:
        """Generate key using hybrid of all strategies"""
        strategies = [
            self._generate_position_focused_key,
            self._generate_pattern_based_key,
            self._generate_mathematical_key
        ]
        
        # Combine multiple strategies
        keys = [strategy(max_value) for strategy in strategies]
        
        # Weighted combination
        weights = [0.5, 0.3, 0.2]
        combined = sum(key * weight for key, weight in zip(keys, weights))
        
        return max(1, min(int(combined), max_value))
    
    def _generate_exploratory_key(self, max_value: int) -> int:
        """Enhanced exploratory key generation"""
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
        """Enhanced learning with pattern discovery"""
        if improvement <= 0:
            return
        
        with self.lock:
            # Enhanced position learning
            for byte_pos in range(min(self.current_active_bytes, self.key_size)):
                if byte_pos < len(old_key) and byte_pos < len(new_key):
                    old_byte = old_key[byte_pos]
                    new_byte = new_key[byte_pos]
                    
                    if old_byte != new_byte:
                        # Position importance learning
                        learning_factor = improvement * self.config.POSITION_LEARNING_RATE
                        old_weight = self.position_weights[byte_pos]
                        new_weight = min(self.config.MAX_POSITION_WEIGHT, old_weight + learning_factor)
                        self.position_weights[byte_pos] = new_weight
                        self.position_performance[byte_pos] += improvement
                        self.position_usage_stats[byte_pos] += 1
                        
                        # Pattern learning
                        if byte_pos not in self.byte_pattern_performance:
                            self.byte_pattern_performance[byte_pos] = {}
                        
                        if new_byte not in self.byte_pattern_performance[byte_pos]:
                            self.byte_pattern_performance[byte_pos][new_byte] = 0
                        
                        self.byte_pattern_performance[byte_pos][new_byte] += improvement
                        
                        # Correlation learning
                        for other_pos in range(self.key_size):
                            if other_pos != byte_pos and other_pos < len(new_key):
                                correlation_boost = improvement * 0.01
                                self.position_correlation_matrix[byte_pos, other_pos] += correlation_boost
            
            # Sequence pattern learning
            key_sequence = tuple(new_key[:self.current_active_bytes])
            if key_sequence not in self.sequence_pattern_performance:
                self.sequence_pattern_performance[key_sequence] = 0
            self.sequence_pattern_performance[key_sequence] += improvement
            
            # Mathematical pattern analysis
            self._analyze_mathematical_patterns(old_key, new_key, improvement)
            
            # Record learning event with enhanced metadata
            learning_event = {
                'generation': self.generation_count,
                'improvement': improvement,
                'active_bytes': self.current_active_bytes,
                'position_weights': self.position_weights.copy(),
                'old_key_int': int.from_bytes(old_key, 'big'),
                'new_key_int': int.from_bytes(new_key, 'big'),
                'byte_changes': [(i, old_key[i], new_key[i]) for i in range(min(len(old_key), len(new_key))) 
                               if old_key[i] != new_key[i]],
                'timestamp': time.time()
            }
            self.learning_events.append(learning_event)
            
            # Limit learning history size
            if len(self.learning_events) > 1000:
                self.learning_events = self.learning_events[-800:]
    
    def _analyze_mathematical_patterns(self, old_key: bytes, new_key: bytes, improvement: float):
        """Analyze mathematical patterns in successful mutations"""
        old_int = int.from_bytes(old_key, 'big')
        new_int = int.from_bytes(new_key, 'big')
        
        # Arithmetic progression detection
        diff = new_int - old_int
        if abs(diff) > 0:
            pattern_key = f"arithmetic_diff_{abs(diff)}"
            if pattern_key not in self.mathematical_pattern_performance:
                self.mathematical_pattern_performance[pattern_key] = 0
            self.mathematical_pattern_performance[pattern_key] += improvement
        
        # Multiplicative pattern detection
        if old_int > 0 and new_int > 0:
            ratio = new_int / old_int
            if 0.1 < ratio < 10:  # Reasonable ratio range
                ratio_category = f"multiplicative_{int(ratio * 10)}"
                if ratio_category not in self.mathematical_pattern_performance:
                    self.mathematical_pattern_performance[ratio_category] = 0
                self.mathematical_pattern_performance[ratio_category] += improvement
        
        # Bit pattern analysis
        xor_diff = old_int ^ new_int
        if xor_diff > 0:
            bit_count = bin(xor_diff).count('1')
            bit_pattern = f"bit_changes_{bit_count}"
            if bit_pattern not in self.mathematical_pattern_performance:
                self.mathematical_pattern_performance[bit_pattern] = 0
            self.mathematical_pattern_performance[bit_pattern] += improvement

    def analyze_population_ranges(self, population: List[bytes], scores: List[int]):
        """Analyze which key ranges are performing well"""
        if not population:
            return
        
        with self.lock:
            range_improvements = {}
            
            for key, score in zip(population, scores):
                if score >= 160:
                    continue
                
                # Find effective byte length
                effective_bytes = 1
                key_int = int.from_bytes(key, 'big')
                if key_int > 0:
                    effective_bytes = (key_int.bit_length() + 7) // 8
                
                effective_bytes = max(1, min(effective_bytes, self.key_size))
                
                improvement = 160 - score  # Higher is better
                if effective_bytes not in range_improvements:
                    range_improvements[effective_bytes] = []
                range_improvements[effective_bytes].append(improvement)
            
            # Update range performance history
            for byte_range, improvements in range_improvements.items():
                if improvements:
                    avg_improvement = statistics.mean(improvements)
                    if byte_range not in self.range_performance:
                        self.range_performance[byte_range] = []
                    self.range_performance[byte_range].append(avg_improvement)
                    
                    # Keep only recent history
                    if len(self.range_performance[byte_range]) > 10:
                        self.range_performance[byte_range] = self.range_performance[byte_range][-10:]
    
    def adapt_active_range(self, round_num: int, elite_scores: List[int]):
        """PURELY PERFORMANCE-DRIVEN adaptive range - NO ARTIFICIAL GUIDANCE"""
        if round_num % self.config.RANGE_ADAPTATION_FREQ != 0:
            return
        
        with self.lock:
            old_range = self.current_active_bytes
            
            # ONLY expand/contract based on ACTUAL performance data
            if len(self.range_performance) >= 2:
                current_avg_perf = 0
                if self.current_active_bytes in self.range_performance:
                    recent_perfs = self.range_performance[self.current_active_bytes]
                    current_avg_perf = statistics.mean(recent_perfs) if recent_perfs else 0
                
                # Check if larger ranges are performing better
                larger_ranges = [r for r in self.range_performance.keys() 
                               if r > self.current_active_bytes]
                best_larger_perf = 0
                if larger_ranges:
                    larger_perfs = []
                    for r in larger_ranges:
                        if self.range_performance[r]:
                            larger_perfs.extend(self.range_performance[r])
                    if larger_perfs:
                        best_larger_perf = max(larger_perfs)  # Best, not average
                
                # Check if smaller ranges are performing better
                smaller_ranges = [r for r in self.range_performance.keys() 
                                if r < self.current_active_bytes and r >= 1]
                best_smaller_perf = 0
                if smaller_ranges:
                    smaller_perfs = []
                    for r in smaller_ranges:
                        if self.range_performance[r]:
                            smaller_perfs.extend(self.range_performance[r])
                    if smaller_perfs:
                        best_smaller_perf = max(smaller_perfs)  # Best, not average
                
                # PURE PERFORMANCE DECISION - go where the best results are
                if (best_larger_perf > current_avg_perf and 
                    best_larger_perf > best_smaller_perf and
                    self.current_active_bytes < self.max_active_bytes):
                    self.current_active_bytes = min(self.current_active_bytes + 1,
                                                  self.max_active_bytes)
                
                elif (best_smaller_perf > current_avg_perf and 
                      best_smaller_perf > best_larger_perf and
                      self.current_active_bytes > 1):
                    self.current_active_bytes = max(1, self.current_active_bytes - 1)
    
    def apply_global_weight_decay(self):
        """Apply heavy weight decay per round to prevent lock-in"""
        with self.lock:
            for byte_pos in range(self.key_size):
                # Apply global decay to all positions
                self.position_weights[byte_pos] *= self.config.GLOBAL_WEIGHT_DECAY
                # Ensure minimum weight
                self.position_weights[byte_pos] = max(self.config.MIN_POSITION_WEIGHT,
                                                    self.position_weights[byte_pos])

# EXACT same UniversalFF1Atomics from dick.py
class UniversalFF1Atomics:
    """Thread-safe atomics for FF1 GA"""
    def __init__(self, config: UltimateFF1Config):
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

# EXACT same ScientificFF1GA from dick.py
class ScientificFF1GA:
    """Enhanced FF1 GA with scientific rigor for universe testing"""
    
    def __init__(self, target: bytes, fitness_func: Callable, config: UltimateFF1Config, name: str = "test"):
        # Use enhanced hex manager
        self.target = target
        self.fitness_func = fitness_func
        self.config = config
        self.name = name
        self.hex_manager = EnhancedUniversalAdaptiveHexManager(config, config.KEY_SIZE)
        self.atomics = UniversalFF1Atomics(config)
        
        # Enhanced tracking
        self.population = []
        self.scores = []
        self.elite_keys = []
        self.elite_scores = []
        self.convergence_curve = []
        self.diversity_curve = []
        self.learning_curve = []
        self.exploration_curve = []
        
        # Scientific metrics
        self.total_unique_keys = set()
        self.improvement_events = []
        self.stagnation_periods = []
        self.adaptation_events = []

    def hamming_distance(self, a: bytes, b: bytes) -> int:
        """Universal distance metric"""
        if len(a) != len(b):
            return max(len(a), len(b)) * 8
        return sum(bin(x ^ y).count('1') for x, y in zip(a, b))
    
    def enhanced_fitness(self, data: bytes, target: bytes) -> float:
        """Enhanced fitness with hex match weighting like FF1"""
        hd = self.hamming_distance(data, target)
        hex_matches = sum(a == b for a, b in zip(data.hex(), target.hex()))
        return hd - (hex_matches * 0.1)
    
    def score_key(self, key: bytes) -> int:
        """Score a key using the fitness function"""
        try:
            self.atomics.atomic_increment_evals(1)
            
            # Call the fitness function to get result
            result = self.fitness_func(key)
            
            # Calculate distance to target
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

    def adaptive_mutate_key(self, key: bytes, strength: float) -> bytes:
        """Advanced mutation with multiple strategies from FF1"""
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
                    elif random.random() < 0.5:
                        delta = random.randint(-50, 50)
                        key_bytes[byte_pos] = max(0, min(255, old_byte + delta))
                    else:
                        patterns = [0x01, 0x02, 0x04, 0x08, 0x10, 0x20, 0x40, 0x80, 0xFF,
                                  0x7F, 0x3F, 0x1F, 0x0F]
                        key_bytes[byte_pos] = random.choice(patterns)
            
            mutations.append(bytes(key_bytes[:self.config.KEY_SIZE]))
            
            # Integer-level mutations
            for i in range(4):
                if random.random() < strength:
                    delta_range = max(1000, int(max_range * strength * 0.1))
                    delta = random.randint(-delta_range, delta_range)
                    new_int = max(1, min(key_int + delta, max_range))
                    mutations.append(new_int.to_bytes(self.config.KEY_SIZE, 'big'))
            
            # Bit flips
            if random.random() < strength:
                max_bit = min(self.config.KEY_SIZE * 8 - 1, active_bytes * 8 - 1)
                for _ in range(random.randint(1, 3)):
                    bit_pos = random.randint(0, max_bit)
                    new_int = key_int ^ (1 << bit_pos)
                    new_int = max(1, min(new_int, max_range))
                    mutations.append(new_int.to_bytes(self.config.KEY_SIZE, 'big'))
            
            # Mathematical operations
            if random.random() < strength * 0.8:
                operations = [
                    lambda x: min(x * random.randint(2, 10), max_range),
                    lambda x: max(1, x // random.randint(2, 10)),
                    lambda x: max(1, min(x + random.randint(1000, 100000), max_range)),
                    lambda x: max(1, x - random.randint(1000, 100000)),
                    lambda x: max(1, min(x ^ random.randint(1, max_range // 100), max_range)),
                ]
                op = random.choice(operations)
                try:
                    new_int = op(key_int)
                    mutations.append(new_int.to_bytes(self.config.KEY_SIZE, 'big'))
                except:
                    pass
            
            return random.choice(mutations) if mutations else key
        
        except Exception:
            return key

    def evolve_individual(self, base_key: bytes) -> List[bytes]:
        """Generate candidates using adaptive approach from FF1"""
        candidates = []
        current_strength = self.atomics.mutation_strength.value
        
        # Multiple adaptive mutations
        for i in range(5):
            try:
                varying_strength = current_strength * (0.4 + i * 0.2)
                mutated = self.adaptive_mutate_key(base_key, varying_strength)
                candidates.append(mutated)
            except Exception:
                continue
        
        # Elite crossover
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
                
                candidates.append(bytes(child))
            except Exception:
                pass
        
        # Fresh adaptive generation
        try:
            fresh_key = self.hex_manager.generate_adaptive_key()
            candidates.append(fresh_key)
        except Exception:
            pass
        
        return candidates if candidates else [base_key]

    def update_elite_pool(self):
        """Update elite pool without diversity constraints"""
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
        """Inject fresh diversity to break local optima"""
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

    def run(self, generations: int = None) -> Dict:
        """Run the REAL FF1 GA optimization"""
        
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
        
        # Main FF1 optimization loop - 25 ROUNDS
        for round_num in range(self.config.MAX_ROUNDS):
            try:
                round_start_best = self.atomics.atomic_get_best_score()
                
                # Evolve population
                new_population = []
                new_scores = []
                learning_events = 0
                
                for i in range(len(self.population)):
                    try:
                        base_key = self.population[i]
                        candidates = self.evolve_individual(base_key)
                        
                        best_candidate = base_key
                        best_score = self.scores[i]
                        
                        for candidate in candidates:
                            try:
                                score = self.score_key(candidate)
                                if score < best_score:
                                    improvement = (best_score - score) / (self.config.TARGET_BYTES * 8)
                                    # CORE FF1 LEARNING
                                    self.hex_manager.learn_from_mutation(base_key, candidate, improvement)
                                    learning_events += 1
                                    best_candidate = candidate
                                    best_score = score
                            except Exception:
                                continue
                        
                        new_population.append(best_candidate)
                        new_scores.append(best_score)
                    except Exception:
                        continue
                
                self.population = new_population
                self.scores = new_scores
                
                # Update elite and analyze ranges
                self.update_elite_pool()
                self.hex_manager.analyze_population_ranges(self.population, self.scores)
                self.hex_manager.adapt_active_range(round_num, self.elite_scores)
                self.hex_manager.apply_global_weight_decay()
                
                round_end_best = self.atomics.atomic_get_best_score()
                self.convergence_curve.append(round_end_best)
                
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
                
                # Diversity injection
                if round_num % 8 == 0:
                    self.inject_diversity()
                
                # Early termination for excellent results
                if round_end_best <= 30:
                    break
                
            except Exception as e:
                continue
        
        final_best = self.atomics.atomic_get_best_score()
        final_mean = statistics.mean(self.scores) if self.scores else self.config.TARGET_BYTES * 8
        
        baseline = self.config.TARGET_BYTES * 4  # Rough baseline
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
            'total_evaluations': self.atomics.global_evaluations.value
        }

# FIXED FITNESS FUNCTIONS
def fixed_md5_fitness(data: bytes) -> bytes:
    """Fixed MD5 fitness function"""
    try:
        return MD5.new(data).digest()  # Returns exactly 16 bytes
    except Exception:
        return b'\x00' * 16  # Fallback

def fixed_advanced_geometry_fitness(data: bytes) -> bytes:
    """Fixed advanced geometry with proper error handling"""
    result_bytes = []
    
    for i in range(0, len(data), 2):
        x = data[i] if i < len(data) else 0
        y = data[i+1] if i+1 < len(data) else 0
        
        try:
            # Convert to coordinate range [-1, 1]
            x_coord = max(-1.0, min(1.0, (x - 128) / 128.0))
            y_coord = max(-1.0, min(1.0, (y - 128) / 128.0))
            
            # Complete geometric calculations
            results = []
            
            # Distance measures
            euclidean_distance = math.sqrt(x_coord**2 + y_coord**2)
            manhattan_distance = abs(x_coord) + abs(y_coord)
            chebyshev_distance = max(abs(x_coord), abs(y_coord))
            results.extend([euclidean_distance, manhattan_distance, chebyshev_distance])
            
            # Angular measures
            angle_radians = math.atan2(y_coord, x_coord)
            angle_degrees = math.degrees(angle_radians)
            results.extend([angle_radians, angle_degrees])
            
            # Trigonometric functions
            sin_val = math.sin(angle_radians)
            cos_val = math.cos(angle_radians)
            tan_val = math.tan(angle_radians) if abs(cos_val) > 1e-10 else 0
            results.extend([sin_val, cos_val, tan_val])
            
            # Hyperbolic functions (safe)
            try:
                sinh_val = math.sinh(min(10, max(-10, angle_radians)))
                cosh_val = math.cosh(min(10, max(-10, angle_radians)))
                tanh_val = math.tanh(angle_radians)
                results.extend([sinh_val, cosh_val, tanh_val])
            except:
                results.extend([0, 1, 0])
            
            # Coordinate transformations
            r = euclidean_distance
            theta = angle_radians
            polar_x = r * math.cos(theta)
            polar_y = r * math.sin(theta)
            results.extend([polar_x, polar_y])
            
            # Rotation (45 degrees)
            rotation_angle = math.pi / 4
            rotated_x = x_coord * math.cos(rotation_angle) - y_coord * math.sin(rotation_angle)
            rotated_y = x_coord * math.sin(rotation_angle) + y_coord * math.cos(rotation_angle)
            results.extend([rotated_x, rotated_y])
            
            # Scaling transformations
            scaled_x = x_coord * 1.414  # sqrt(2) scaling
            scaled_y = y_coord * 1.414
            results.extend([scaled_x, scaled_y])
            
            # Reflection transformations
            reflected_x = -x_coord  # Reflection across y-axis
            reflected_y = -y_coord  # Reflection across x-axis
            results.extend([reflected_x, reflected_y])
            
            # Complex number operations
            try:
                complex_num = complex(x_coord, y_coord)
                complex_magnitude = abs(complex_num)
                complex_phase = math.atan2(complex_num.imag, complex_num.real)  # Use atan2 instead of phase
                complex_squared = complex_num ** 2
                results.extend([complex_magnitude, complex_phase, complex_squared.real, complex_squared.imag])
            except:
                results.extend([0, 0, 0, 0])
            
            # Geometric series
            geometric_sum = 0
            ratio = 0.5
            for n in range(8):
                term = euclidean_distance * (ratio ** n)
                if math.isfinite(term):
                    geometric_sum += term
            results.append(geometric_sum)
            
            # Convert all results back to byte range
            combined = 0
            for val in results:
                if math.isfinite(val):  # Only use finite values
                    # Safe conversion to byte range [0, 255]
                    normalized = max(-10, min(10, val))
                    byte_val = int((normalized + 10) * 12.75) & 0xFF
                else:
                    byte_val = 0  # Default for NaN/inf
                combined = (combined + byte_val) & 0xFF
            
            result_bytes.extend([combined, (combined >> 1) & 0xFF, (combined << 1) & 0xFF])
            
        except Exception:
            # Fallback: use input bytes
            result_bytes.extend([x, y, (x ^ y) & 0xFF])
    
    # CRITICAL: Always return exactly TARGET_BYTES (20)
    while len(result_bytes) < 20:
        result_bytes.append(0)
    
    return bytes(result_bytes[:20])

def run_fix_validation():
    """Run fix validation using EXACT same GA as dick.py"""
    print("🔧 FF1 GA FIX VALIDATION - EXACT SAME GA")
    print("="*50)
    print("Testing MD5 and Geometry fixes with identical methodology from dick.py")
    print("="*50)
    
    config = UltimateFF1Config()
    
    # Test both fixes
    test_results = {}
    
    # Test 1: Fixed MD5 (16-byte targets)
    print(f"\n🧪 TESTING FIXED MD5")
    print(f"   Using 16-byte targets (MD5 digest size)")
    print(f"   Runs: {config.STATISTICAL_RUNS}")
    
    md5_runs = []
    for run_num in range(config.STATISTICAL_RUNS):
        print(f"   Run {run_num + 1}/{config.STATISTICAL_RUNS}...", end=" ")
        
        # Generate 16-byte target for MD5
        target = secrets.token_bytes(16)
        
        # Create config for MD5 (16 bytes)
        md5_config = copy.deepcopy(config)
        md5_config.KEY_SIZE = 16
        md5_config.TARGET_BYTES = 16
        
        ga = ScientificFF1GA(target, fixed_md5_fitness, md5_config, "fixed_md5")
        result = ga.run()
        md5_runs.append(result)
        
        print(f"Best: {result['best_score']} bits, Improvement: {result['improvement']:.1f}")
    
    # MD5 Statistics
    md5_improvements = [r['improvement'] for r in md5_runs]
    md5_stats = {
        'mean_improvement': statistics.mean(md5_improvements),
        'median_improvement': statistics.median(md5_improvements),
        'stdev_improvement': statistics.stdev(md5_improvements) if len(md5_improvements) > 1 else 0,
        'min_improvement': min(md5_improvements),
        'max_improvement': max(md5_improvements),
        'consistency_score': 1.0 - (statistics.stdev(md5_improvements) / statistics.mean(md5_improvements)) if statistics.mean(md5_improvements) > 0 else 0,
        'runs': md5_runs,
        'sample_size': len(md5_improvements)
    }
    test_results['fixed_md5'] = md5_stats
    
    # Test 2: Fixed Geometry (20-byte targets)
    print(f"\n🧪 TESTING FIXED GEOMETRY")
    print(f"   Using 20-byte targets (standard size)")
    print(f"   Runs: {config.STATISTICAL_RUNS}")
    
    geo_runs = []
    for run_num in range(config.STATISTICAL_RUNS):
        print(f"   Run {run_num + 1}/{config.STATISTICAL_RUNS}...", end=" ")
        
        # Generate 20-byte target for geometry
        target = secrets.token_bytes(20)
        
        ga = ScientificFF1GA(target, fixed_advanced_geometry_fitness, config, "fixed_geometry")
        result = ga.run()
        geo_runs.append(result)
        
        print(f"Best: {result['best_score']} bits, Improvement: {result['improvement']:.1f}")
    
    # Geometry Statistics
    geo_improvements = [r['improvement'] for r in geo_runs]
    geo_stats = {
        'mean_improvement': statistics.mean(geo_improvements),
        'median_improvement': statistics.median(geo_improvements),
        'stdev_improvement': statistics.stdev(geo_improvements) if len(geo_improvements) > 1 else 0,
        'min_improvement': min(geo_improvements),
        'max_improvement': max(geo_improvements),
        'consistency_score': 1.0 - (statistics.stdev(geo_improvements) / statistics.mean(geo_improvements)) if statistics.mean(geo_improvements) > 0 else 0,
        'runs': geo_runs,
        'sample_size': len(geo_improvements)
    }
    test_results['fixed_geometry'] = geo_stats
    
    # Results Summary
    print(f"\n{'='*50}")
    print("🔬 FIX VALIDATION RESULTS")
    print("="*50)
    
    for test_name, stats in test_results.items():
        if stats['mean_improvement'] > 5:
            status = "🟢 FIXED"
        elif stats['mean_improvement'] > 0:
            status = "🟡 PARTIAL"
        else:
            status = "🔴 STILL BROKEN"
        
        print(f"{status} {test_name}:")
        print(f"   Mean improvement: {stats['mean_improvement']:.1f} bits")
        print(f"   Max improvement: {stats['max_improvement']:.1f} bits")
        print(f"   Consistency: {stats['consistency_score']:.3f}")
        print(f"   Standard deviation: {stats['stdev_improvement']:.2f}")
    
    # Save results
    timestamp = int(time.time())
    filename = f"fix_validation_exact_ga_{timestamp}.json"
    
    save_data = {
        'methodology': 'FF1_GA_FIX_VALIDATION_EXACT_SAME_GA',
        'config': config.__dict__,
        'test_results': test_results,
        'timestamp': timestamp,
        'system_info': {
            'platform': platform.platform(),
            'processor': platform.processor(),
            'python_version': sys.version,
            'cpu_count': multiprocessing.cpu_count()
        }
    }
    
    with open(filename, 'w') as f:
        json.dump(save_data, f, indent=2, default=str)
    
    print(f"\n📁 Results saved to: {filename}")
    print(f"\n🔬 Using EXACT same GA framework as dick.py for comparable results")
    
    return test_results

if __name__ == "__main__":
    results = run_fix_validation()