#!/usr/bin/env python3
"""
FF1 GA Scaling Law PRESSURE TESTS - IMPROVED VERSION
Testing the "curve-breaker" hypothesis with scientific rigor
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
import math
import threading
import multiprocessing
from typing import List, Dict, Tuple, Any, Optional, Callable
from dataclasses import dataclass
import subprocess
import copy
import numpy as np
import zlib
import argparse
import csv
from pathlib import Path

# Same imports as dick.py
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

# Optional plotting
try:
    import matplotlib.pyplot as plt
    import seaborn as sns
    HAS_PLOTTING = True
except ImportError:
    HAS_PLOTTING = False
    print("⚠️ matplotlib/seaborn not available - no plots will be generated")

@dataclass
class PressureTestConfig:
    """Configuration for pressure testing the scaling law breaker hypothesis"""
    # Base GA parameters (exact same as dick.py)
    K_POOL: int = 3000
    ELITE_SIZE: int = 300
    
    MUTATION_STRENGTH: float = 0.7
    MUTATION_DECAY: float = 0.96
    MUTATION_INCREASE: float = 1.4
    MUTATION_MIN: float = 1e-3  # FIX: Proper minimum
    MUTATION_MAX: float = 1.5
    
    STAGNATION_ROUNDS: int = 6
    DIVERSITY_INJECTION_RATE: float = 0.5
    
    # Adaptive learning (exact same as dick.py)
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
    
    MAX_ROUNDS: int = 25
    KEY_SIZE: int = 20
    TARGET_BYTES: int = 20
    
    # Pressure test specific parameters
    STATISTICAL_RUNS: int = 8
    NOISE_LEVELS: List[float] = None
    KOLMOGOROV_SIZES: List[int] = None
    TRANSFER_TASKS: int = 5
    
    # NEW: Control and logging options
    USE_CROSSOVER: bool = False           # Enable crossover testing
    CROSSOVER_RATE: float = 0.3          # Crossover probability
    VERBOSE_LOGGING: bool = False        # Detailed per-generation logging
    TRACE_LEARNING: bool = False         # Track learning curve
    BASELINE_COMPARISON: bool = True     # Run naive GA baseline
    
    def __post_init__(self):
        if self.NOISE_LEVELS is None:
            self.NOISE_LEVELS = [0.0, 0.01, 0.05, 0.10, 0.20]
        if self.KOLMOGOROV_SIZES is None:
            self.KOLMOGOROV_SIZES = [8, 16, 32, 64, 128]

# Enhanced hex manager with better logging
class PressureTestHexManager:
    """Enhanced hex manager with detailed logging and state tracking"""
    
    def __init__(self, config: PressureTestConfig, key_size: int):
        self.config = config
        self.key_size = key_size
        self.current_active_bytes = config.INITIAL_ACTIVE_BYTES
        self.max_active_bytes = key_size
        
        # Enhanced position learning (same as dick.py)
        self.position_weights = np.ones(key_size, dtype=np.float64)
        self.position_usage_stats = np.zeros(key_size, dtype=np.float64)
        self.position_performance = np.zeros(key_size, dtype=np.float64)
        self.position_correlation_matrix = np.zeros((key_size, key_size), dtype=np.float64)
        
        # Pattern discovery (same as dick.py)
        self.byte_pattern_performance = {}
        self.sequence_pattern_performance = {}
        self.mathematical_pattern_performance = {}
        
        # Enhanced tracking
        self.learning_events = []
        self.adaptation_history = []
        self.range_performance = {}
        self.generation_count = 0
        self.strategy_usage = {
            'position_focused': 0,
            'pattern_based': 0,
            'mathematical': 0,
            'exploratory': 0,
            'hybrid': 0
        }
        self.lock = threading.RLock()
    
    def get_generation_stats(self) -> Dict:
        """Get detailed stats for current generation"""
        with self.lock:
            return {
                'generation': self.generation_count,
                'active_bytes': self.current_active_bytes,
                'active_range': f"0x{self.get_active_range():X}",
                'avg_position_weight': float(np.mean(self.position_weights[:self.current_active_bytes])),
                'max_position_weight': float(np.max(self.position_weights[:self.current_active_bytes])),
                'strategy_usage': self.strategy_usage.copy(),
                'total_patterns': len(self.byte_pattern_performance),
                'learning_events': len(self.learning_events)
            }
    
    def save_learned_state(self) -> Dict:
        """Save all learned patterns and weights for transfer testing"""
        with self.lock:
            return {
                'position_weights': self.position_weights.copy(),
                'position_usage_stats': self.position_usage_stats.copy(),
                'position_performance': self.position_performance.copy(),
                'position_correlation_matrix': self.position_correlation_matrix.copy(),
                'byte_pattern_performance': copy.deepcopy(self.byte_pattern_performance),
                'sequence_pattern_performance': copy.deepcopy(self.sequence_pattern_performance),
                'mathematical_pattern_performance': copy.deepcopy(self.mathematical_pattern_performance),
                'range_performance': copy.deepcopy(self.range_performance),
                'current_active_bytes': self.current_active_bytes,
                'generation_count': self.generation_count,
                'strategy_usage': self.strategy_usage.copy()
            }
    
    def load_learned_state(self, state: Dict):
        """Load learned patterns and weights from another task"""
        with self.lock:
            self.position_weights = state['position_weights'].copy()
            self.position_usage_stats = state['position_usage_stats'].copy()
            self.position_performance = state['position_performance'].copy()
            self.position_correlation_matrix = state['position_correlation_matrix'].copy()
            self.byte_pattern_performance = copy.deepcopy(state['byte_pattern_performance'])
            self.sequence_pattern_performance = copy.deepcopy(state['sequence_pattern_performance'])
            self.mathematical_pattern_performance = copy.deepcopy(state['mathematical_pattern_performance'])
            self.range_performance = copy.deepcopy(state['range_performance'])
            self.current_active_bytes = state['current_active_bytes']
            self.generation_count = state['generation_count']
            if 'strategy_usage' in state:
                self.strategy_usage = state['strategy_usage'].copy()
    
    def get_active_range(self) -> int:
        """Same as dick.py"""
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
        """Enhanced strategy selection with usage tracking"""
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
            
            # Track strategy usage
            self.strategy_usage[strategy] += 1
            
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
    
    # Same generation methods as before (position_focused, pattern_based, etc.)
    def _generate_position_focused_key(self, max_value: int) -> int:
        # ... [same implementation as before] ...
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
        """Enhanced learning with detailed tracking"""
        if improvement <= 0:
            return
        
        with self.lock:
            learning_event = {
                'generation': self.generation_count,
                'improvement': improvement,
                'positions_changed': [],
                'pattern_discoveries': []
            }
            
            for byte_pos in range(min(self.current_active_bytes, self.key_size)):
                if byte_pos < len(old_key) and byte_pos < len(new_key):
                    old_byte = old_key[byte_pos]
                    new_byte = new_key[byte_pos]
                    
                    if old_byte != new_byte:
                        learning_event['positions_changed'].append({
                            'position': byte_pos,
                            'old_value': old_byte,
                            'new_value': new_byte,
                            'improvement': improvement
                        })
                        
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
                        learning_event['pattern_discoveries'].append(f"pos_{byte_pos}_val_{new_byte}")
                        
                        for other_pos in range(self.key_size):
                            if other_pos != byte_pos and other_pos < len(new_key):
                                correlation_boost = improvement * 0.01
                                self.position_correlation_matrix[byte_pos, other_pos] += correlation_boost
            
            self.learning_events.append(learning_event)
    
    def apply_global_weight_decay(self):
        """Same decay as dick.py"""
        with self.lock:
            for byte_pos in range(self.key_size):
                self.position_weights[byte_pos] *= self.config.GLOBAL_WEIGHT_DECAY
                self.position_weights[byte_pos] = max(self.config.MIN_POSITION_WEIGHT,
                                                    self.position_weights[byte_pos])

# Enhanced atomics with better clamping
class PressureTestAtomics:
    def __init__(self, config: PressureTestConfig):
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
    
    def atomic_update_mutation_strength(self, multiplier: float) -> float:
        """FIX: Proper mutation strength clamping"""
        with self.mutation_strength.get_lock():
            old_value = self.mutation_strength.value
            new_value = old_value * multiplier
            # CRITICAL: Proper clamping
            new_value = max(self.config.MUTATION_MIN, min(self.config.MUTATION_MAX, new_value))
            self.mutation_strength.value = new_value
            return new_value
    
    def get_mutation_strength(self) -> float:
        with self.mutation_strength.get_lock():
            return self.mutation_strength.value

# Enhanced GA with crossover and detailed logging
class PressureTestGA:
    """Enhanced FF1 GA with crossover, baselines, and detailed logging"""
    
    def __init__(self, target: bytes, fitness_func: Callable, config: PressureTestConfig, 
                 name: str = "pressure_test", hex_manager: PressureTestHexManager = None,
                 naive_baseline: bool = False):
        self.target = target
        self.fitness_func = fitness_func
        self.config = config
        self.name = name
        self.naive_baseline = naive_baseline  # NEW: Baseline mode
        
        # Allow injecting pre-trained hex manager for transfer testing
        if hex_manager is None:
            self.hex_manager = PressureTestHexManager(config, config.KEY_SIZE)
        else:
            self.hex_manager = hex_manager
            
        self.atomics = PressureTestAtomics(config)
        
        # Population storage
        self.population = []
        self.scores = []
        self.elite_keys = []
        self.elite_scores = []
        self.convergence_curve = []
        
        # Enhanced tracking
        self.generation_stats = []  # Per-generation detailed stats
        self.learning_curve = []    # Learning progress over time
        self.timing_stats = []      # Timing per generation
    
    def hamming_distance(self, a: bytes, b: bytes) -> int:
        """Same as dick.py"""
        if len(a) != len(b):
            return max(len(a), len(b)) * 8
        return sum(bin(x ^ y).count('1') for x, y in zip(a, b))
    
    def enhanced_fitness(self, data: bytes, target: bytes) -> float:
        """Same as dick.py"""
        hd = self.hamming_distance(data, target)
        hex_matches = sum(a == b for a, b in zip(data.hex(), target.hex()))
        return hd - (hex_matches * 0.1)
    
    def score_key(self, key: bytes) -> int:
        """Enhanced scoring with timing"""
        try:
            start_time = time.time()
            self.atomics.atomic_increment_evals(1)
            
            result = self.fitness_func(key)
            
            if isinstance(result, bytes):
                score = self.enhanced_fitness(result, self.target)
            elif isinstance(result, (int, float)):
                score = result
            else:
                score = self.config.TARGET_BYTES * 8
            
            score_int = int(round(score))
            improved = self.atomics.try_update_global_best(score_int, key)
            
            eval_time = time.time() - start_time
            self.timing_stats.append(eval_time)
            
            return score_int
        except Exception:
            return self.config.TARGET_BYTES * 8

    def naive_mutation(self, key: bytes) -> bytes:
        """NEW: Naive baseline mutation without position learning or patterns"""
        mutated = bytearray(key)
        
        # Simple random mutations
        num_mutations = random.randint(1, 4)
        for _ in range(num_mutations):
            pos = random.randint(0, len(mutated) - 1)
            mutated[pos] = random.randint(0, 255)
        
        return bytes(mutated)
    
    def crossover(self, parent1: bytes, parent2: bytes) -> bytes:
        """NEW: Simple n-point crossover"""
        if len(parent1) != len(parent2):
            return parent1
        
        child = bytearray(len(parent1))
        
        # 2-point crossover
        cut1 = random.randint(1, len(parent1) - 2)
        cut2 = random.randint(cut1 + 1, len(parent1) - 1)
        
        # Copy segments
        child[:cut1] = parent1[:cut1]
        child[cut1:cut2] = parent2[cut1:cut2]
        child[cut2:] = parent1[cut2:]
        
        return bytes(child)

    def adaptive_mutate_key(self, key: bytes, strength: float) -> bytes:
        """Enhanced mutation with crossover option"""
        if self.naive_baseline:
            return self.naive_mutation(key)
        
        try:
            active_bytes = self.hex_manager.current_active_bytes
            max_range = self.hex_manager.get_active_range()
            
            key_int = int.from_bytes(key, 'big')
            if key_int > max_range:
                key_int = key_int % max_range
            key_int = max(1, key_int)
            
            mutations = []
            
            # Original position-weighted mutations (same as dick.py)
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
            
            # Integer-level mutations (same as dick.py)
            for i in range(4):
                if random.random() < strength:
                    delta_range = max(1000, int(max_range * strength * 0.1))
                    delta = random.randint(-delta_range, delta_range)
                    new_int = max(1, min(key_int + delta, max_range))
                    mutations.append(new_int.to_bytes(self.config.KEY_SIZE, 'big'))
            
            # Bit flips (same as dick.py)
            if random.random() < strength:
                max_bit = min(self.config.KEY_SIZE * 8 - 1, active_bytes * 8 - 1)
                for _ in range(random.randint(1, 3)):
                    bit_pos = random.randint(0, max_bit)
                    new_int = key_int ^ (1 << bit_pos)
                    new_int = max(1, min(new_int, max_range))
                    mutations.append(new_int.to_bytes(self.config.KEY_SIZE, 'big'))
            
            # Mathematical operations (same as dick.py)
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

    def run(self) -> Dict:
        """Enhanced GA run with detailed logging"""
        
        start_time = time.time()
        with self.atomics.start_time.get_lock():
            self.atomics.start_time.value = start_time
        
        # Initialize population
        for i in range(self.config.K_POOL):
            try:
                if self.naive_baseline:
                    # Naive baseline: pure random keys
                    key = secrets.token_bytes(self.config.KEY_SIZE)
                else:
                    key = self.hex_manager.generate_adaptive_key()
                
                score = self.score_key(key)
                self.population.append(key)
                self.scores.append(score)
            except Exception:
                continue
        
        initial_best = self.atomics.atomic_get_best_score()
        if self.config.VERBOSE_LOGGING:
            print(f"      Initial best: {initial_best} bits")
        
        # Main optimization loop with enhanced tracking
        for round_num in range(self.config.MAX_ROUNDS):
            try:
                round_start_time = time.time()
                round_start_best = self.atomics.atomic_get_best_score()
                
                # Track generation stats
                if not self.naive_baseline and self.config.TRACE_LEARNING:
                    gen_stats = self.hex_manager.get_generation_stats()
                    gen_stats['round'] = round_num
                    gen_stats['best_score'] = round_start_best
                    gen_stats['mutation_strength'] = self.atomics.get_mutation_strength()
                    self.generation_stats.append(gen_stats)
                
                # Evolve population
                new_population = []
                new_scores = []
                learning_events = 0
                crossover_attempts = 0
                
                for i in range(len(self.population)):
                    try:
                        base_key = self.population[i]
                        
                        # Generate candidates
                        candidates = [base_key]
                        current_strength = self.atomics.get_mutation_strength()
                        
                        # Mutations
                        for j in range(5):
                            varying_strength = current_strength * (0.4 + j * 0.2)
                            mutated = self.adaptive_mutate_key(base_key, varying_strength)
                            candidates.append(mutated)
                        
                        # NEW: Optional crossover
                        if (self.config.USE_CROSSOVER and not self.naive_baseline and 
                            len(self.elite_keys) >= 2 and random.random() < self.config.CROSSOVER_RATE):
                            parent1, parent2 = random.sample(self.elite_keys, 2)
                            child = self.crossover(parent1, parent2)
                            candidates.append(child)
                            crossover_attempts += 1
                        
                        # Elite crossover (same as dick.py but conditional)
                        elif len(self.elite_keys) >= 2 and not self.naive_baseline:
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
                        
                        # Fresh generation
                        if not self.naive_baseline:
                            fresh_key = self.hex_manager.generate_adaptive_key()
                            candidates.append(fresh_key)
                        else:
                            fresh_key = secrets.token_bytes(self.config.KEY_SIZE)
                            candidates.append(fresh_key)
                        
                        # Select best candidate
                        best_candidate = base_key
                        best_score = self.scores[i]
                        
                        for candidate in candidates:
                            try:
                                score = self.score_key(candidate)
                                if score < best_score:
                                    improvement = (best_score - score) / (self.config.TARGET_BYTES * 8)
                                    if not self.naive_baseline:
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
                
                # Update elite pool
                if self.population:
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
                
                # Adaptive updates (only for non-naive)
                if not self.naive_baseline:
                    self.hex_manager.apply_global_weight_decay()
                
                round_end_best = self.atomics.atomic_get_best_score()
                round_time = time.time() - round_start_time
                
                self.convergence_curve.append(round_end_best)
                
                # Learning curve tracking
                if self.config.TRACE_LEARNING:
                    learning_entry = {
                        'round': round_num,
                        'best_score': round_end_best,
                        'learning_events': learning_events,
                        'crossover_attempts': crossover_attempts,
                        'round_time': round_time,
                        'population_diversity': len(set(tuple(k) for k in self.population)),
                        'elite_count': len(self.elite_keys)
                    }
                    self.learning_curve.append(learning_entry)
                
                # FIX: Proper mutation strength adaptation with clamping
                if round_end_best < round_start_best:
                    self.atomics.atomic_update_mutation_strength(self.config.MUTATION_DECAY)
                elif round_num % 5 == 0:
                    self.atomics.atomic_update_mutation_strength(self.config.MUTATION_INCREASE)
                
                # Verbose logging
                if self.config.VERBOSE_LOGGING and round_num % 5 == 0:
                    print(f"      Round {round_num}: {round_end_best} bits, "
                          f"learning: {learning_events}, time: {round_time:.2f}s")
                
                # Diversity injection (same as dick.py)
                if round_num % 8 == 0:
                    num_to_replace = max(1, int(len(self.population) * self.config.DIVERSITY_INJECTION_RATE))
                    scored_individuals = list(zip(self.scores, range(len(self.population))))
                    scored_individuals.sort(key=lambda x: x[0], reverse=True)
                    
                    for score, idx in scored_individuals[:num_to_replace]:
                        try:
                            if self.naive_baseline:
                                fresh_key = secrets.token_bytes(self.config.KEY_SIZE)
                            else:
                                fresh_key = self.hex_manager.generate_adaptive_key()
                            fresh_score = self.score_key(fresh_key)
                            self.population[idx] = fresh_key
                            self.scores[idx] = fresh_score
                        except Exception:
                            continue
                
                # Early termination
                if round_end_best <= 30:
                    break
                
            except Exception:
                continue
        
        # Final results with enhanced metrics
        total_time = time.time() - start_time
        final_best = self.atomics.atomic_get_best_score()
        final_mean = statistics.mean(self.scores) if self.scores else self.config.TARGET_BYTES * 8
        
        baseline = self.config.TARGET_BYTES * 4
        final_improvement = max(0, baseline - final_best) if final_best != float('inf') else 0
        
        # Enhanced result metrics
        result = {
            'test_name': self.name,
            'naive_baseline': self.naive_baseline,
            'best_score': final_best,
            'improvement': final_improvement,
            'baseline': baseline,
            'convergence_curve': self.convergence_curve,
            'final_mean': final_mean,
            'total_time': total_time,
            'total_evaluations': self.atomics.global_evaluations.value,
            'avg_eval_time': statistics.mean(self.timing_stats) if self.timing_stats else 0,
            'evaluations_per_second': self.atomics.global_evaluations.value / total_time if total_time > 0 else 0,
            'final_mutation_strength': self.atomics.get_mutation_strength()
        }
        
        # Add enhanced tracking data
        if not self.naive_baseline:
            result['hex_manager_state'] = self.hex_manager.save_learned_state()
            
        if self.config.TRACE_LEARNING:
            result['generation_stats'] = self.generation_stats
            result['learning_curve'] = self.learning_curve
        
        return result

# Enhanced utility functions

def apply_noise_to_target(target: bytes, noise_level: float) -> bytes:
    """Apply bit-flip noise to target"""
    if noise_level <= 0:
        return target
    
    noisy_target = bytearray(target)
    total_bits = len(target) * 8
    bits_to_flip = int(total_bits * noise_level)
    
    for _ in range(bits_to_flip):
        byte_idx = random.randint(0, len(noisy_target) - 1)
        bit_idx = random.randint(0, 7)
        noisy_target[byte_idx] ^= (1 << bit_idx)
    
    return bytes(noisy_target)

def analyze_target_complexity(target: bytes) -> Dict:
    """NEW: Analyze actual complexity of target data"""
    analysis = {
        'size_bytes': len(target),
        'size_bits': len(target) * 8,
        'unique_bytes': len(set(target)),
        'byte_entropy': 0.0,
        'compression_ratio': 1.0,
        'compressibility': 'unknown'
    }
    
    # Shannon entropy
    byte_counts = {}
    for byte in target:
        byte_counts[byte] = byte_counts.get(byte, 0) + 1
    
    total_bytes = len(target)
    entropy = 0.0
    for count in byte_counts.values():
        prob = count / total_bytes
        entropy -= prob * math.log2(prob)
    
    analysis['byte_entropy'] = entropy
    analysis['entropy_bits'] = entropy * len(target)
    
    # Compression analysis
    try:
        compressed = zlib.compress(target, level=9)
        analysis['compressed_size'] = len(compressed)
        analysis['compression_ratio'] = len(compressed) / len(target)
        
        if analysis['compression_ratio'] < 0.3:
            analysis['compressibility'] = 'highly_compressible'
        elif analysis['compression_ratio'] < 0.7:
            analysis['compressibility'] = 'moderately_compressible'
        else:
            analysis['compressibility'] = 'poorly_compressible'
    except:
        pass
    
    # Pattern analysis
    repeating_patterns = []
    for pattern_len in [1, 2, 4]:
        for i in range(len(target) - pattern_len):
            pattern = target[i:i+pattern_len]
            count = sum(1 for j in range(len(target) - pattern_len + 1) 
                       if target[j:j+pattern_len] == pattern)
            if count >= 3:  # Pattern repeats at least 3 times
                repeating_patterns.append({
                    'pattern': pattern.hex(),
                    'length': pattern_len,
                    'count': count
                })
    
    analysis['repeating_patterns'] = repeating_patterns[:5]  # Top 5
    
    return analysis

def generate_kolmogorov_target(complexity_bits: int, target_size: int = 20) -> Tuple[bytes, int, float]:
    """Enhanced Kolmogorov target generation with verified complexity"""
    
    if complexity_bits <= 8:
        # Very low complexity - repeating pattern
        pattern = b'\x42'
        target = (pattern * target_size)[:target_size]
        actual_complexity = 8
        
    elif complexity_bits <= 16:
        # Low complexity - simple mathematical sequence
        target = bytearray()
        for i in range(target_size):
            val = (i * 17 + 42) & 0xFF
            target.append(val)
        target = bytes(target)
        actual_complexity = 16
        
    elif complexity_bits <= 32:
        # Medium complexity - fibonacci-like
        target = bytearray()
        a, b = 1, 1
        for i in range(target_size):
            target.append(a & 0xFF)
            a, b = b, (a + b) & 0xFFFF
        target = bytes(target)
        actual_complexity = 32
        
    elif complexity_bits <= 64:
        # Higher complexity - pseudorandom with seed
        seed = 0x12345678
        target = bytearray()
        for i in range(target_size):
            seed = (seed * 1103515245 + 12345) & 0x7FFFFFFF
            target.append((seed >> 16) & 0xFF)
        target = bytes(target)
        actual_complexity = 64
        
    else:
        # High complexity - compressed random data
        random_data = secrets.token_bytes(target_size * 2)
        compressed = zlib.compress(random_data, level=9)
        
        if len(compressed) >= target_size:
            target = compressed[:target_size]
        else:
            target = compressed + secrets.token_bytes(target_size - len(compressed))
        
        actual_complexity = min(complexity_bits, len(compressed) * 8)
    
    # Verify actual complexity
    complexity_analysis = analyze_target_complexity(target)
    
    # Calculate theoretical minimum distance
    theoretical_min_bits = max(0, (target_size * 8) - actual_complexity)
    
    return target, actual_complexity, theoretical_min_bits

# Fitness functions for transfer testing
def crypto_sha256_fitness(data: bytes) -> bytes:
    return hashlib.sha256(data).digest()[:20]

def pattern_sequence_fitness(data: bytes) -> bytes:
    result = bytearray(20)
    for i, byte_val in enumerate(data[:20]):
        result[i] = ((byte_val * 3 + 7) ^ (i * 11)) & 0xFF
    return bytes(result)

def compression_fitness(data: bytes) -> bytes:
    try:
        compressed = zlib.compress(data, level=9)
        ratio = len(compressed) / len(data) if len(data) > 0 else 1.0
        result = bytearray(20)
        for i in range(20):
            result[i] = int((ratio * 255 * (i + 1)) % 256)
        return bytes(result)
    except:
        return data[:20] if len(data) >= 20 else data + b'\x00' * (20 - len(data))

def prime_number_fitness(data: bytes) -> bytes:
    primes = [2, 3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37, 41, 43, 47, 53, 59, 61, 67, 71, 73, 79, 83, 89, 97]
    result = bytearray(20)
    for i, byte_val in enumerate(data[:20]):
        prime_idx = byte_val % len(primes)
        result[i] = (primes[prime_idx] * (i + 1)) & 0xFF
    return bytes(result)

def fibonacci_fitness(data: bytes) -> bytes:
    result = bytearray(20)
    fib = [1, 1]
    for i in range(2, 100):
        fib.append((fib[i-1] + fib[i-2]) & 0xFF)
    
    for i, byte_val in enumerate(data[:20]):
        fib_idx = byte_val % len(fib)
        result[i] = (fib[fib_idx] + byte_val) & 0xFF
    return bytes(result)

# Plotting functions
def plot_results(results: Dict, output_dir: str):
    """Generate plots for pressure test results"""
    if not HAS_PLOTTING:
        return
    
    output_dir = Path(output_dir)
    output_dir.mkdir(exist_ok=True)
    
    # Plot 1: Noise resistance
    if 'noise_resistance' in results:
        plt.figure(figsize=(10, 6))
        noise_data = results['noise_resistance']
        
        noise_levels = []
        mean_improvements = []
        error_bars = []
        
        for noise_level, stats in noise_data.items():
            noise_levels.append(noise_level * 100)  # Convert to percentage
            mean_improvements.append(stats['mean_improvement'])
            error_bars.append(stats['stdev_improvement'])
        
        plt.errorbar(noise_levels, mean_improvements, yerr=error_bars, 
                    marker='o', capsize=5, capthick=2)
        plt.xlabel('Noise Level (%)')
        plt.ylabel('Mean Improvement (bits)')
        plt.title('FF1 GA Performance vs Target Noise Level')
        plt.grid(True, alpha=0.3)
        plt.savefig(output_dir / 'noise_resistance.png', dpi=300, bbox_inches='tight')
        plt.close()
    
    # Plot 2: Kolmogorov complexity
    if 'kolmogorov_matching' in results:
        plt.figure(figsize=(10, 6))
        kolmo_data = results['kolmogorov_matching']
        
        complexities = []
        distances = []
        theoretical_mins = []
        
        for complexity, stats in kolmo_data.items():
            complexities.append(complexity)
            distances.append(stats['mean_distance'])
            theoretical_mins.append(stats['theoretical_min'])
        
        plt.plot(complexities, distances, 'o-', label='Achieved Distance', linewidth=2)
        plt.plot(complexities, theoretical_mins, 's--', label='Theoretical Minimum', linewidth=2)
        plt.xlabel('Target Complexity (bits)')
        plt.ylabel('Distance to Target (bits)')
        plt.title('FF1 GA Performance vs Kolmogorov Complexity')
        plt.legend()
        plt.grid(True, alpha=0.3)
        plt.savefig(output_dir / 'kolmogorov_complexity.png', dpi=300, bbox_inches='tight')
        plt.close()
    
    # Plot 3: Transfer learning heatmap
    if 'transfer_learning' in results:
        transfer_data = results['transfer_learning']
        
        # Create transfer benefit matrix
        tasks = list(transfer_data.keys())
        n_tasks = len(tasks)
        transfer_matrix = np.zeros((n_tasks, n_tasks))
        
        for i, source_task in enumerate(tasks):
            for j, target_task in enumerate(tasks):
                if target_task in transfer_data[source_task]['transfers']:
                    benefit = transfer_data[source_task]['transfers'][target_task]['transfer_benefit']
                    transfer_matrix[i, j] = benefit * 100  # Convert to percentage
        
        plt.figure(figsize=(10, 8))
        sns.heatmap(transfer_matrix, 
                   xticklabels=tasks, yticklabels=tasks,
                   annot=True, fmt='.1f', cmap='RdBu_r', center=0,
                   cbar_kws={'label': 'Transfer Benefit (%)'})
        plt.xlabel('Target Task')
        plt.ylabel('Source Task')
        plt.title('Transfer Learning Benefits Between Tasks')
        plt.tight_layout()
        plt.savefig(output_dir / 'transfer_learning.png', dpi=300, bbox_inches='tight')
        plt.close()

def save_csv_summary(results: Dict, output_dir: str):
    """Save human-readable CSV summaries"""
    output_dir = Path(output_dir)
    output_dir.mkdir(exist_ok=True)
    
    # Noise resistance CSV
    if 'noise_resistance' in results:
        with open(output_dir / 'noise_resistance.csv', 'w', newline='') as f:
            writer = csv.writer(f)
            writer.writerow(['Noise_Level_Percent', 'Mean_Improvement', 'StdDev', 'Max_Improvement', 'Consistency'])
            
            for noise_level, stats in results['noise_resistance'].items():
                writer.writerow([
                    f"{noise_level*100:.1f}",
                    f"{stats['mean_improvement']:.2f}",
                    f"{stats['stdev_improvement']:.2f}",
                    f"{stats['max_improvement']:.2f}",
                    f"{stats['consistency']:.3f}"
                ])
    
    # Kolmogorov CSV
    if 'kolmogorov_matching' in results:
        with open(output_dir / 'kolmogorov_matching.csv', 'w', newline='') as f:
            writer = csv.writer(f)
            writer.writerow(['Target_Complexity', 'Mean_Distance', 'Theoretical_Min', 'Optimality_Ratio', 'Best_Distance'])
            
            for complexity, stats in results['kolmogorov_matching'].items():
                writer.writerow([
                    complexity,
                    f"{stats['mean_distance']:.2f}",
                    f"{stats['theoretical_min']:.2f}",
                    f"{stats['mean_optimality_ratio']:.3f}",
                    f"{stats['best_distance']:.2f}"
                ])

# Main test functions with routing

def run_noise_test(config: PressureTestConfig) -> Dict:
    """Run only the noise resistance test"""
    print("🔧 PRESSURE TEST: NOISY TARGETS")
    print("Testing robustness to target corruption")
    print("-" * 40)
    
    noise_results = {}
    
    for noise_level in config.NOISE_LEVELS:
        print(f"\n   🎯 Noise Level: {noise_level*100:.1f}% bit flips")
        
        noise_runs = []
        baseline_runs = []
        
        for run_num in range(config.STATISTICAL_RUNS):
            print(f"      Run {run_num + 1}/{config.STATISTICAL_RUNS}...", end=" ")
            
            # Generate clean target, then add noise
            clean_target = secrets.token_bytes(20)
            noisy_target = apply_noise_to_target(clean_target, noise_level)
            
            # Test with FF1 GA
            ga = PressureTestGA(noisy_target, crypto_sha256_fitness, config, f"noise_{noise_level}")
            result = ga.run()
            noise_runs.append(result)
            
            # Test with naive baseline if enabled
            if config.BASELINE_COMPARISON:
                baseline_ga = PressureTestGA(noisy_target, crypto_sha256_fitness, config, 
                                           f"baseline_noise_{noise_level}", naive_baseline=True)
                baseline_result = baseline_ga.run()
                baseline_runs.append(baseline_result)
            
            print(f"FF1: {result['improvement']:.1f} bits", end="")
            if baseline_runs:
                print(f", Baseline: {baseline_result['improvement']:.1f} bits")
            else:
                print()
        
        # Calculate statistics
        improvements = [r['improvement'] for r in noise_runs]
        noise_stats = {
            'noise_level': noise_level,
            'mean_improvement': statistics.mean(improvements),
            'stdev_improvement': statistics.stdev(improvements) if len(improvements) > 1 else 0,
            'max_improvement': max(improvements),
            'consistency': 1.0 - (statistics.stdev(improvements) / statistics.mean(improvements)) if statistics.mean(improvements) > 0 else 0,
            'runs': noise_runs
        }
        
        if baseline_runs:
            baseline_improvements = [r['improvement'] for r in baseline_runs]
            noise_stats['baseline_mean'] = statistics.mean(baseline_improvements)
            noise_stats['baseline_stdev'] = statistics.stdev(baseline_improvements) if len(baseline_improvements) > 1 else 0
            noise_stats['ff1_advantage'] = noise_stats['mean_improvement'] - statistics.mean(baseline_improvements)
            noise_stats['baseline_runs'] = baseline_runs
        
        noise_results[noise_level] = noise_stats
    
    return {'noise_resistance': noise_results}

def run_kolmogorov_test(config: PressureTestConfig) -> Dict:
    """Run only the Kolmogorov complexity test"""
    print("🔧 PRESSURE TEST: KOLMOGOROV COMPLEXITY MATCHING")
    print("Testing distance to targets with known compression lengths")
    print("-" * 40)
    
    kolmogorov_results = {}
    
    for complexity_bits in config.KOLMOGOROV_SIZES:
        print(f"\n   🎯 Target Complexity: {complexity_bits} bits")
        
        complexity_runs = []
        baseline_runs = []
        
        for run_num in range(config.STATISTICAL_RUNS):
            print(f"      Run {run_num + 1}/{config.STATISTICAL_RUNS}...", end=" ")
            
            # Generate target with known complexity
            target, actual_complexity, theoretical_min_bits = generate_kolmogorov_target(complexity_bits, 20)
            
            # Analyze target complexity
            target_analysis = analyze_target_complexity(target)
            
            # Test with FF1 GA
            ga = PressureTestGA(target, pattern_sequence_fitness, config, f"kolmogorov_{complexity_bits}")
            result = ga.run()
            
            # Calculate optimality metrics
            actual_distance = result['best_score']
            if theoretical_min_bits > 0:
                optimality_ratio = theoretical_min_bits / actual_distance if actual_distance > 0 else float('inf')
            else:
                optimality_ratio = float('inf') if actual_distance == 0 else 0
            
            run_result = {
                **result,
                'target_complexity': actual_complexity,
                'theoretical_min_bits': theoretical_min_bits,
                'actual_distance': actual_distance,
                'optimality_ratio': optimality_ratio,
                'target_analysis': target_analysis
            }
            complexity_runs.append(run_result)
            
            # Test with naive baseline if enabled
            if config.BASELINE_COMPARISON:
                baseline_ga = PressureTestGA(target, pattern_sequence_fitness, config, 
                                           f"baseline_kolmo_{complexity_bits}", naive_baseline=True)
                baseline_result = baseline_ga.run()
                baseline_distance = baseline_result['best_score']
                baseline_optimality = theoretical_min_bits / baseline_distance if baseline_distance > 0 and theoretical_min_bits > 0 else 0
                
                baseline_run = {
                    **baseline_result,
                    'target_complexity': actual_complexity,
                    'theoretical_min_bits': theoretical_min_bits,
                    'actual_distance': baseline_distance,
                    'optimality_ratio': baseline_optimality
                }
                baseline_runs.append(baseline_run)
            
            print(f"FF1: {actual_distance} bits (theoretical min: {theoretical_min_bits})", end="")
            if baseline_runs:
                print(f", Baseline: {baseline_distance} bits")
            else:
                print()
        
        # Calculate statistics
        distances = [r['actual_distance'] for r in complexity_runs]
        optimality_ratios = [r['optimality_ratio'] for r in complexity_runs if r['optimality_ratio'] != float('inf')]
        
        kolmogorov_stats = {
            'target_complexity': complexity_bits,
            'mean_distance': statistics.mean(distances),
            'theoretical_min': theoretical_min_bits,
            'mean_optimality_ratio': statistics.mean(optimality_ratios) if optimality_ratios else 0,
            'best_distance': min(distances),
            'runs': complexity_runs
        }
        
        if baseline_runs:
            baseline_distances = [r['actual_distance'] for r in baseline_runs]
            baseline_optimality_ratios = [r['optimality_ratio'] for r in baseline_runs if r['optimality_ratio'] != float('inf')]
            
            kolmogorov_stats['baseline_mean_distance'] = statistics.mean(baseline_distances)
            kolmogorov_stats['baseline_mean_optimality'] = statistics.mean(baseline_optimality_ratios) if baseline_optimality_ratios else 0
            kolmogorov_stats['ff1_distance_advantage'] = statistics.mean(baseline_distances) - statistics.mean(distances)
            kolmogorov_stats['baseline_runs'] = baseline_runs
        
        kolmogorov_results[complexity_bits] = kolmogorov_stats
    
    return {'kolmogorov_matching': kolmogorov_results}

def run_transfer_test(config: PressureTestConfig) -> Dict:
    """Run only the transfer learning test"""
    print("🔧 PRESSURE TEST: CROSS-SUITE GENERALIZATION")
    print("Testing transfer of learned weights/patterns across tasks")
    print("-" * 40)
    
    # Define transfer tasks
    transfer_tasks = [
        ('crypto_sha256', crypto_sha256_fitness, "SHA256 cryptographic hash"),
        ('pattern_sequence', pattern_sequence_fitness, "Mathematical pattern sequence"),
        ('compression', compression_fitness, "Compression-based patterns"),
        ('prime_numbers', prime_number_fitness, "Prime number operations"),
        ('fibonacci', fibonacci_fitness, "Fibonacci sequence patterns")
    ]
    
    transfer_results = {}
    
    # Train on each task and test transfer to others
    for source_idx, (source_name, source_fitness, source_desc) in enumerate(transfer_tasks):
        print(f"\n   🎓 Training on: {source_desc}")
        
        # Train source model
        source_target = secrets.token_bytes(20)
        source_ga = PressureTestGA(source_target, source_fitness, config, f"source_{source_name}")
        source_result = source_ga.run()
        
        # Extract learned state
        learned_state = source_result['hex_manager_state']
        
        print(f"      Source performance: {source_result['improvement']:.1f} bits")
        print(f"      Testing transfer to other tasks...")
        
        task_transfers = {}
        
        # Test transfer to all other tasks
        for target_idx, (target_name, target_fitness, target_desc) in enumerate(transfer_tasks):
            if target_idx == source_idx:
                continue  # Skip self-transfer
            
            print(f"         → {target_name}: ", end="")
            
            # Test with fresh model (baseline)
            target_target = secrets.token_bytes(20)
            baseline_ga = PressureTestGA(target_target, target_fitness, config, f"baseline_{target_name}")
            baseline_result = baseline_ga.run()
            baseline_perf = baseline_result['improvement']
            
            # Test with transferred model
            transfer_hex_manager = PressureTestHexManager(config, config.KEY_SIZE)
            transfer_hex_manager.load_learned_state(learned_state)
            
            transfer_ga = PressureTestGA(target_target, target_fitness, config, 
                                       f"transfer_{target_name}", transfer_hex_manager)
            transfer_result = transfer_ga.run()
            transfer_perf = transfer_result['improvement']
            
            # Test with naive baseline if enabled
            naive_baseline_perf = 0
            if config.BASELINE_COMPARISON:
                naive_ga = PressureTestGA(target_target, target_fitness, config, 
                                        f"naive_{target_name}", naive_baseline=True)
                naive_result = naive_ga.run()
                naive_baseline_perf = naive_result['improvement']
            
            # Calculate transfer effectiveness
            if baseline_perf > 0:
                transfer_benefit = (transfer_perf - baseline_perf) / baseline_perf
            else:
                transfer_benefit = 0
            
            task_transfers[target_name] = {
                'baseline_performance': baseline_perf,
                'transfer_performance': transfer_perf,
                'naive_baseline_performance': naive_baseline_perf,
                'transfer_benefit': transfer_benefit,
                'baseline_result': baseline_result,
                'transfer_result': transfer_result
            }
            
            output_str = f"Baseline: {baseline_perf:.1f}, Transfer: {transfer_perf:.1f} ({transfer_benefit*100:+.1f}%)"
            if config.BASELINE_COMPARISON:
                output_str += f", Naive: {naive_baseline_perf:.1f}"
            print(output_str)
        
        transfer_results[source_name] = {
            'source_performance': source_result['improvement'],
            'transfers': task_transfers
        }
    
    return {'transfer_learning': transfer_results}

def run_pressure_tests(test: str = "all") -> Dict:
    """Enhanced main pressure test runner with routing"""
    print("🚨 FF1 GA SCALING LAW PRESSURE TESTS")
    print("="*60)
    print("Testing the 'curve-breaker' hypothesis with scientific rigor")
    print("="*60)
    
    config = PressureTestConfig()
    
    # Run specific test or all tests
    all_results = {}
    
    if test == "all" or test == "noise":
        noise_results = run_noise_test(config)
        all_results.update(noise_results)
    
    if test == "all" or test == "kolmo":
        kolmo_results = run_kolmogorov_test(config)
        all_results.update(kolmo_results)
    
    if test == "all" or test == "transfer":
        transfer_results = run_transfer_test(config)
        all_results.update(transfer_results)
    
    # Overall analysis (same as before but enhanced)
    if test == "all":
        print(f"\n{'='*60}")
        print("🔬 PRESSURE TEST VERDICT")
        print("="*60)
        
        # Enhanced analysis with baseline comparisons
        tests_passed = 0
        
        # Analyze noise resistance
        if 'noise_resistance' in all_results:
            baseline_improvement = all_results['noise_resistance'][0.0]['mean_improvement']
            max_noise_tested = max([k for k in all_results['noise_resistance'].keys() if k > 0])
            max_noise_degradation = (baseline_improvement - all_results['noise_resistance'][max_noise_tested]['mean_improvement']) / baseline_improvement if baseline_improvement > 0 else 0
            
            if max_noise_degradation < 0.3:
                print(f"   ✅ NOISE RESISTANCE: PASSED ({max_noise_degradation*100:.1f}% degradation)")
                tests_passed += 1
            else:
                print(f"   ❌ NOISE RESISTANCE: FAILED ({max_noise_degradation*100:.1f}% degradation)")
        
        # Analyze Kolmogorov performance
        if 'kolmogorov_matching' in all_results:
            best_kolmogorov_ratios = [stats['mean_optimality_ratio'] for stats in all_results['kolmogorov_matching'].values() if stats['mean_optimality_ratio'] > 0]
            avg_kolmogorov_ratio = statistics.mean(best_kolmogorov_ratios) if best_kolmogorov_ratios else 0
            
            if avg_kolmogorov_ratio > 0.6:
                print(f"   ✅ KOLMOGOROV MATCHING: PASSED ({avg_kolmogorov_ratio:.2f} ratio)")
                tests_passed += 1
            else:
                print(f"   ❌ KOLMOGOROV MATCHING: FAILED ({avg_kolmogorov_ratio:.2f} ratio)")
        
        # Analyze transfer learning
        if 'transfer_learning' in all_results:
            all_transfer_benefits = []
            for source_data in all_results['transfer_learning'].values():
                for transfer_data in source_data['transfers'].values():
                    all_transfer_benefits.append(transfer_data['transfer_benefit'])
            
            avg_transfer_benefit = statistics.mean(all_transfer_benefits) if all_transfer_benefits else 0
            
            if avg_transfer_benefit > 0.05:
                print(f"   ✅ TRANSFER LEARNING: PASSED ({avg_transfer_benefit*100:+.1f}% benefit)")
                tests_passed += 1
            else:
                print(f"   ❌ TRANSFER LEARNING: FAILED ({avg_transfer_benefit*100:+.1f}% benefit)")
        
        # Final verdict
        print(f"\n🎯 FINAL VERDICT:")
        
        if tests_passed == 3:
            print("🚨 SCALING LAW BREAKTHROUGH CONFIRMED!")
            print("   FF1 GA demonstrates fundamental computational structure exploitation")
        elif tests_passed == 2:
            print("⚠️  SCALING LAW CHALLENGE LIKELY")
            print("   FF1 GA shows strong evidence of fundamental pattern exploitation")
        elif tests_passed == 1:
            print("🟡 SCALING LAW CHALLENGE UNCERTAIN")
            print("   FF1 GA shows some evidence but not conclusive")
        else:
            print("❌ SCALING LAW COMPLIANCE")
            print("   FF1 GA does not demonstrate fundamental scaling law violation")
    
    # Save enhanced results
    timestamp = int(time.time())
    output_dir = f"pressure_test_{timestamp}"
    Path(output_dir).mkdir(exist_ok=True)
    
    # Save JSON
    filename = f"{output_dir}/pressure_test_results.json"
    save_data = {
        'methodology': 'FF1_GA_SCALING_LAW_PRESSURE_TESTS_ENHANCED',
        'config': config.__dict__,
        'test_type': test,
        'results': all_results,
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
    
    # Save CSV summaries
    save_csv_summary(all_results, output_dir)
    
    # Generate plots
    plot_results(all_results, output_dir)
    
    print(f"\n📁 Results saved to: {output_dir}/")
    print(f"   📄 JSON: pressure_test_results.json")
    print(f"   📊 CSV: *.csv files")
    if HAS_PLOTTING:
        print(f"   📈 Plots: *.png files")
    
    return save_data

if __name__ == "__main__":
    # NEW: Argument parsing
    parser = argparse.ArgumentParser(description="FF1 GA Scaling Law Pressure Tests")
    parser.add_argument("--test", choices=["noise", "kolmo", "transfer", "all"], 
                       default="all", help="Which test to run")
    parser.add_argument("--verbose", action="store_true", 
                       help="Enable verbose logging")
    parser.add_argument("--trace", action="store_true",
                       help="Enable learning curve tracing")
    parser.add_argument("--crossover", action="store_true",
                       help="Enable crossover testing")
    parser.add_argument("--no-baseline", action="store_true",
                       help="Skip naive baseline comparisons")
    parser.add_argument("--runs", type=int, default=8,
                       help="Number of statistical runs per test")
    
    args = parser.parse_args()
    
    # Configure based on arguments
    config = PressureTestConfig()
    config.VERBOSE_LOGGING = args.verbose
    config.TRACE_LEARNING = args.trace
    config.USE_CROSSOVER = args.crossover
    config.BASELINE_COMPARISON = not args.no_baseline
    config.STATISTICAL_RUNS = args.runs
    
    print(f"🔧 Running pressure test: {args.test}")
    print(f"📊 Statistical runs: {args.runs}")
    print(f"🔍 Verbose logging: {args.verbose}")
    print(f"📈 Learning tracing: {args.trace}")
    print(f"🧬 Crossover enabled: {args.crossover}")
    print(f"📐 Baseline comparison: {not args.no_baseline}")
    
    # Update global config
    PressureTestConfig.__init__ = lambda self: config.__dict__.update(self.__dict__)
    
    results = run_pressure_tests(test=args.test)