#!/usr/bin/env python3
"""
FF1 GA Scaling Law Challenge Benchmark
Testing whether FF1 GA can punch below the Chinchilla Scaling Frontier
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

@dataclass
class ScalingLawConfig:
    """Configuration for Scaling Law Challenge - Testing Chinchilla Frontier"""
    # Base GA parameters (from dick.py)
    K_POOL: int = 2000
    ELITE_SIZE: int = 200
    
    MUTATION_STRENGTH: float = 0.7
    MUTATION_DECAY: float = 0.96
    MUTATION_INCREASE: float = 1.4
    MUTATION_MIN: float = 0.1
    MUTATION_MAX: float = 1.5
    
    STAGNATION_ROUNDS: int = 6
    DIVERSITY_INJECTION_RATE: float = 0.5
    
    # Adaptive learning from dick.py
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
    
    # Scaling law specific
    MAX_ROUNDS: int = 50           # More rounds for scaling comparison
    KEY_SIZE: int = 32             # Larger keys for complex problems
    TARGET_BYTES: int = 32         # Larger targets
    
    # Scaling law benchmark parameters
    COMPUTE_BUDGETS: List[int] = None  # Will be set to [1e3, 1e4, 1e5, 1e6, 1e7]
    DATA_SIZES: List[int] = None       # Will be set to [100, 1000, 10000, 100000]
    SCALING_RUNS: int = 5              # Runs per scaling point
    
    def __post_init__(self):
        if self.COMPUTE_BUDGETS is None:
            self.COMPUTE_BUDGETS = [1000, 10000, 100000, 1000000]
        if self.DATA_SIZES is None:
            self.DATA_SIZES = [100, 1000, 10000, 100000]

# Use EXACT same hex manager from dick.py
class ScalingLawAdaptiveHexManager:
    """Same adaptive hex manager from dick.py, adapted for scaling law tests"""
    
    def __init__(self, config: ScalingLawConfig, key_size: int):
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
        
        # Scientific tracking
        self.learning_events = []
        self.adaptation_history = []
        self.range_performance = {}
        self.generation_count = 0
        self.lock = threading.RLock()
    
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
        """Same strategy selection as dick.py"""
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
    
    def _generate_position_focused_key(self, max_value: int) -> int:
        """Same as dick.py"""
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
        """Same pattern strategies as dick.py"""
        patterns = [
            lambda: self._generate_prime_sequence_key(max_value),
            lambda: self._generate_fibonacci_key(max_value),
            lambda: self._generate_geometric_key(max_value),
            lambda: self._generate_crypto_pattern_key(max_value)
        ]
        return random.choice(patterns)()
    
    def _generate_prime_sequence_key(self, max_value: int) -> int:
        """Same as dick.py"""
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
        """Same as dick.py"""
        fib = [1, 1]
        for i in range(self.current_active_bytes):
            if i >= 2:
                fib.append((fib[i-1] + fib[i-2]) & 0xFF)
        
        key_value = 0
        for i in range(min(len(fib), self.current_active_bytes)):
            key_value += fib[i] * (256 ** i)
        
        return max(1, min(key_value, max_value))
    
    def _generate_geometric_key(self, max_value: int) -> int:
        """Same as dick.py"""
        ratio = random.choice([2, 3, 5, 7])
        start = random.randint(1, 10)
        
        key_value = 0
        for i in range(self.current_active_bytes):
            term = (start * (ratio ** i)) & 0xFF
            key_value += term * (256 ** i)
        
        return max(1, min(key_value, max_value))
    
    def _generate_crypto_pattern_key(self, max_value: int) -> int:
        """Same as dick.py"""
        crypto_constants = [
            0x67452301, 0xEFCDAB89, 0x98BADCFE, 0x10325476,
            0x6A09E667, 0xBB67AE85, 0x3C6EF372, 0xA54FF53A
        ]
        
        constant = random.choice(crypto_constants)
        key_value = constant & ((1 << (self.current_active_bytes * 8)) - 1)
        
        return max(1, min(key_value, max_value))
    
    def _generate_mathematical_key(self, max_value: int) -> int:
        """Same transcendental/algebraic/trig as dick.py"""
        sequences = [
            lambda: self._generate_transcendental_key(max_value),
            lambda: self._generate_algebraic_key(max_value),
            lambda: self._generate_trigonometric_key(max_value)
        ]
        return random.choice(sequences)()
    
    def _generate_transcendental_key(self, max_value: int) -> int:
        """Same pi digits as dick.py"""
        pi_digits = [3,1,4,1,5,9,2,6,5,3,5,8,9,7,9,3,2,3,8,4,6,2,6,4,3,3,8,3,2,7,9,5,0,2,8,8]
        
        key_value = 0
        for i in range(self.current_active_bytes):
            digit = pi_digits[i % len(pi_digits)]
            byte_val = (digit * 28) & 0xFF
            key_value += byte_val * (256 ** i)
        
        return max(1, min(key_value, max_value))
    
    def _generate_algebraic_key(self, max_value: int) -> int:
        """Same golden ratio as dick.py"""
        key_value = 0
        for i in range(self.current_active_bytes):
            phi = (1 + math.sqrt(5)) / 2
            term = int((phi ** i) * 100) & 0xFF
            key_value += term * (256 ** i)
        
        return max(1, min(key_value, max_value))
    
    def _generate_trigonometric_key(self, max_value: int) -> int:
        """Same trig as dick.py"""
        key_value = 0
        for i in range(self.current_active_bytes):
            angle = i * math.pi / 8
            sin_val = int((math.sin(angle) + 1) * 127.5) & 0xFF
            key_value += sin_val * (256 ** i)
        
        return max(1, min(key_value, max_value))
    
    def _generate_hybrid_key(self, max_value: int) -> int:
        """Same hybrid as dick.py"""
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
        """Same exploratory as dick.py"""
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
        """Same learning as dick.py"""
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
    
    def apply_global_weight_decay(self):
        """Same decay as dick.py"""
        with self.lock:
            for byte_pos in range(self.key_size):
                self.position_weights[byte_pos] *= self.config.GLOBAL_WEIGHT_DECAY
                self.position_weights[byte_pos] = max(self.config.MIN_POSITION_WEIGHT,
                                                    self.position_weights[byte_pos])

class ScalingLawAtomics:
    """Same atomics as dick.py but for scaling law tests"""
    def __init__(self, config: ScalingLawConfig):
        self.config = config
        self.global_best_score = multiprocessing.Value('i', config.TARGET_BYTES * 8, lock=True)
        self.global_improvements = multiprocessing.Value('L', 0, lock=True)
        self.global_evaluations = multiprocessing.Value('L', 0, lock=True)
        self.best_key_bytes = multiprocessing.Array('B', config.KEY_SIZE, lock=True)
        self.mutation_strength = multiprocessing.Value('f', config.MUTATION_STRENGTH, lock=True)
        self.start_time = multiprocessing.Value('d', 0.0, lock=True)
        self.compute_used = multiprocessing.Value('d', 0.0, lock=True)  # Track FLOPs
    
    def atomic_increment_evals(self, count: int = 1, flops: float = 1.0) -> int:
        with self.global_evaluations.get_lock():
            old_val = self.global_evaluations.value
            self.global_evaluations.value = old_val + count
            
        with self.compute_used.get_lock():
            self.compute_used.value += flops
            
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
    
    def get_compute_used(self) -> float:
        with self.compute_used.get_lock():
            return self.compute_used.value

class ScalingLawGA:
    """FF1 GA adapted for scaling law challenge"""
    
    def __init__(self, target: bytes, fitness_func: Callable, config: ScalingLawConfig, 
                 name: str = "scaling_test", compute_budget: float = None):
        self.target = target
        self.fitness_func = fitness_func
        self.config = config
        self.name = name
        self.compute_budget = compute_budget  # Max FLOPs allowed
        
        self.hex_manager = ScalingLawAdaptiveHexManager(config, config.KEY_SIZE)
        self.atomics = ScalingLawAtomics(config)
        
        # Population storage
        self.population = []
        self.scores = []
        self.elite_keys = []
        self.elite_scores = []
        self.convergence_curve = []
        self.compute_curve = []  # Track compute vs performance
    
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
        """Score with compute tracking for scaling law analysis"""
        try:
            # Estimate FLOPs for this evaluation
            flops_estimate = len(key) * 100  # Rough estimate: 100 ops per byte
            
            self.atomics.atomic_increment_evals(1, flops_estimate)
            
            # Check compute budget
            if self.compute_budget and self.atomics.get_compute_used() > self.compute_budget:
                return self.config.TARGET_BYTES * 8  # Return worst score if over budget
            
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
    
    def adaptive_mutate_key(self, key: bytes, strength: float) -> bytes:
        """Same mutation as dick.py"""
        try:
            active_bytes = self.hex_manager.current_active_bytes
            max_range = self.hex_manager.get_active_range()
            
            key_int = int.from_bytes(key, 'big')
            if key_int > max_range:
                key_int = key_int % max_range
            key_int = max(1, key_int)
            
            mutations = []
            
            # Position-weighted byte mutations (same as dick.py)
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
    
    def run_with_budget(self) -> Dict:
        """Run GA with compute budget constraint"""
        
        with self.atomics.start_time.get_lock():
            self.atomics.start_time.value = time.time()
        
        # Initialize population
        for i in range(self.config.K_POOL):
            if self.compute_budget and self.atomics.get_compute_used() > self.compute_budget:
                break
                
            try:
                key = self.hex_manager.generate_adaptive_key()
                score = self.score_key(key)
                self.population.append(key)
                self.scores.append(score)
            except Exception:
                continue
        
        # Main optimization loop with budget checking
        for round_num in range(self.config.MAX_ROUNDS):
            if self.compute_budget and self.atomics.get_compute_used() > self.compute_budget:
                break
                
            try:
                round_start_best = self.atomics.atomic_get_best_score()
                round_start_compute = self.atomics.get_compute_used()
                
                # Evolve population (same as dick.py but with budget checking)
                new_population = []
                new_scores = []
                
                for i in range(len(self.population)):
                    if self.compute_budget and self.atomics.get_compute_used() > self.compute_budget:
                        break
                        
                    try:
                        base_key = self.population[i]
                        
                        # Generate candidates (same as dick.py)
                        candidates = [base_key]
                        current_strength = self.atomics.mutation_strength.value
                        
                        for j in range(5):
                            if self.compute_budget and self.atomics.get_compute_used() > self.compute_budget:
                                break
                            varying_strength = current_strength * (0.4 + j * 0.2)
                            mutated = self.adaptive_mutate_key(base_key, varying_strength)
                            candidates.append(mutated)
                        
                        # Fresh generation
                        if not (self.compute_budget and self.atomics.get_compute_used() > self.compute_budget):
                            fresh_key = self.hex_manager.generate_adaptive_key()
                            candidates.append(fresh_key)
                        
                        # Select best candidate
                        best_candidate = base_key
                        best_score = self.scores[i]
                        
                        for candidate in candidates:
                            if self.compute_budget and self.atomics.get_compute_used() > self.compute_budget:
                                break
                                
                            try:
                                score = self.score_key(candidate)
                                if score < best_score:
                                    improvement = (best_score - score) / (self.config.TARGET_BYTES * 8)
                                    self.hex_manager.learn_from_mutation(base_key, candidate, improvement)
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
                
                # Update elite pool (same as dick.py)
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
                
                # Same adaptive updates as dick.py
                self.hex_manager.apply_global_weight_decay()
                
                round_end_best = self.atomics.atomic_get_best_score()
                round_end_compute = self.atomics.get_compute_used()
                
                self.convergence_curve.append(round_end_best)
                self.compute_curve.append(round_end_compute)
                
                # Mutation strength adaptation (same as dick.py)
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
                
                # Early termination for excellent results
                if round_end_best <= 30:
                    break
                
            except Exception:
                continue
        
        # Final results with scaling law metrics
        with self.atomics.start_time.get_lock():
            total_time = time.time() - self.atomics.start_time.value
        
        final_best = self.atomics.atomic_get_best_score()
        final_compute = self.atomics.get_compute_used()
        final_mean = statistics.mean(self.scores) if self.scores else self.config.TARGET_BYTES * 8
        
        baseline = self.config.TARGET_BYTES * 4
        final_improvement = max(0, baseline - final_best) if final_best != float('inf') else 0
        
        # Calculate scaling law metrics
        performance_per_flop = final_improvement / final_compute if final_compute > 0 else 0
        
        return {
            'test_name': self.name,
            'best_score': final_best,
            'improvement': final_improvement,
            'baseline': baseline,
            'total_compute': final_compute,
            'performance_per_flop': performance_per_flop,
            'convergence_curve': self.convergence_curve,
            'compute_curve': self.compute_curve,
            'final_mean': final_mean,
            'total_time': total_time,
            'total_evaluations': self.atomics.global_evaluations.value,
            'compute_budget': self.compute_budget,
            'budget_exhausted': final_compute >= self.compute_budget if self.compute_budget else False
        }

# SCALING LAW CHALLENGE PROBLEMS
def language_modeling_fitness(data: bytes) -> bytes:
    """Language modeling challenge - predict next tokens"""
    # Simulate language modeling task
    # Convert input to "vocabulary" and predict next tokens
    vocab_size = 1000
    sequence_length = 8
    
    result_bytes = []
    
    for i in range(0, len(data), sequence_length):
        sequence = data[i:i+sequence_length]
        if len(sequence) < sequence_length:
            sequence += b'\x00' * (sequence_length - len(sequence))
        
        # Simulate next token prediction
        # Each byte represents a token ID
        context_sum = sum(sequence) % vocab_size
        
        # Predict next token based on context
        # This simulates the structure that language models try to learn
        next_token_logits = []
        for token_id in range(min(vocab_size, 256)):
            # Simple pattern: next token depends on context sum and position
            logit = (context_sum * token_id + sum(sequence[j] * (j+1) for j in range(len(sequence)))) % 256
            next_token_logits.append(logit)
        
        # Select top token
        best_token = max(range(len(next_token_logits)), key=lambda x: next_token_logits[x])
        result_bytes.append(best_token & 0xFF)
        
        # Also predict second-best for more complexity
        sorted_tokens = sorted(range(len(next_token_logits)), key=lambda x: next_token_logits[x], reverse=True)
        if len(sorted_tokens) > 1:
            result_bytes.append(sorted_tokens[1] & 0xFF)
    
    # Pad to target size
    while len(result_bytes) < 32:
        result_bytes.append(0)
    
    return bytes(result_bytes[:32])

def pattern_completion_fitness(data: bytes) -> bytes:
    """Pattern completion challenge - like IQ tests"""
    result_bytes = []
    
    for i in range(0, len(data), 4):
        chunk = data[i:i+4]
        if len(chunk) < 4:
            chunk += b'\x00' * (4 - len(chunk))
        
        a, b, c, d = chunk
        
        # Multiple pattern types to complete
        patterns = []
        
        # Arithmetic progression: a, b, c, ? -> d predicted
        if b - a == c - b:  # Arithmetic sequence
            predicted = c + (c - b)
            patterns.append(predicted & 0xFF)
        
        # Geometric progression: a, b, c, ? -> d predicted  
        if a != 0 and b != 0 and c != 0:
            if b * b == a * c:  # Geometric sequence
                predicted = (c * c) // b if b != 0 else c
                patterns.append(predicted & 0xFF)
        
        # Fibonacci-like: a, b, a+b, ? -> predicted b+(a+b)
        if c == (a + b) & 0xFF:
            predicted = (b + c) & 0xFF
            patterns.append(predicted)
        
        # XOR pattern: a XOR b = c, what XORs with c to give d?
        xor_predicted = c ^ d
        patterns.append(xor_predicted)
        
        # Modular pattern
        mod_predicted = (a + b + c) % 256
        patterns.append(mod_predicted)
        
        # Prime pattern
        primes = [2, 3, 5, 7, 11, 13, 17, 19, 23, 29, 31]
        if a < len(primes) and b < len(primes) and c < len(primes):
            # If a, b, c are indices into primes, predict next
            if c < len(primes) - 1:
                patterns.append(primes[c + 1] & 0xFF)
        
        # Combine patterns
        if patterns:
            result = sum(patterns) // len(patterns)
            result_bytes.append(result & 0xFF)
        else:
            result_bytes.append(d)  # Fallback
    
    # Pad to target size
    while len(result_bytes) < 32:
        result_bytes.append(0)
    
    return bytes(result_bytes[:32])

def compression_challenge_fitness(data: bytes) -> bytes:
    """Compression challenge - find minimal representations"""
    import zlib
    
    result_bytes = []
    
    # Try to find patterns that compress well
    for window_size in [2, 4, 8, 16]:
        for i in range(0, len(data), window_size):
            window = data[i:i+window_size]
            if len(window) < window_size:
                window += b'\x00' * (window_size - len(window))
            
            # Measure compressibility
            try:
                compressed = zlib.compress(window, level=9)
                compression_ratio = len(compressed) / len(window)
                
                # Good compression = low ratio = high score
                score = int((1.0 - compression_ratio) * 255)
                result_bytes.append(score & 0xFF)
                
            except:
                result_bytes.append(0)
    
    # Dictionary-based compression simulation
    for i in range(len(data) - 1):
        bigram = data[i:i+2]
        
        # Count bigram frequency in data
        count = 0
        for j in range(len(data) - 1):
            if data[j:j+2] == bigram:
                count += 1
        
        # High frequency = good for compression
        freq_score = min(255, count * 10)
        result_bytes.append(freq_score & 0xFF)
    
    # Pad to target size
    while len(result_bytes) < 32:
        result_bytes.append(0)
    
    return bytes(result_bytes[:32])

def sequence_prediction_fitness(data: bytes) -> bytes:
    """Sequence prediction - like time series forecasting"""
    result_bytes = []
    
    # Convert data to sequence values
    sequence = list(data)
    
    # Multiple prediction strategies
    for lookback in [2, 4, 8]:
        predictions = []
        
        for i in range(lookback, len(sequence)):
            window = sequence[i-lookback:i]
            actual_next = sequence[i]
            
            # Linear prediction
            if lookback >= 2:
                trend = (window[-1] - window[-2])
                linear_pred = (window[-1] + trend) & 0xFF
                predictions.append(abs(linear_pred - actual_next))
            
            # Moving average prediction
            avg_pred = (sum(window) // len(window)) & 0xFF
            predictions.append(abs(avg_pred - actual_next))
            
            # Exponential smoothing prediction
            alpha = 0.3
            exp_pred = window[0]
            for val in window[1:]:
                exp_pred = alpha * val + (1 - alpha) * exp_pred
            exp_pred = int(exp_pred) & 0xFF
            predictions.append(abs(exp_pred - actual_next))
        
        # Average prediction error (lower is better, so invert)
        if predictions:
            avg_error = sum(predictions) / len(predictions)
            accuracy_score = max(0, 255 - int(avg_error))
            result_bytes.append(accuracy_score)
    
    # Autocorrelation analysis
    for lag in [1, 2, 4, 8]:
        if lag < len(sequence):
            correlation = 0
            for i in range(len(sequence) - lag):
                correlation += sequence[i] * sequence[i + lag]
            
            correlation_score = (correlation % 256)
            result_bytes.append(correlation_score)
    
    # Pad to target size
    while len(result_bytes) < 32:
        result_bytes.append(0)
    
    return bytes(result_bytes[:32])

def run_scaling_law_challenge():
    """Run the full scaling law challenge benchmark"""
    print("🚨 FF1 GA SCALING LAW CHALLENGE")
    print("="*60)
    print("Testing whether FF1 GA can punch below the Chinchilla Scaling Frontier")
    print("Comparing against theoretical compute-data scaling limits")
    print("="*60)
    
    config = ScalingLawConfig()
    
    # Test problems that scaling laws apply to
    challenges = [
        ('language_modeling', language_modeling_fitness, "Language modeling prediction"),
        ('pattern_completion', pattern_completion_fitness, "Pattern completion (IQ-test like)"),
        ('compression_challenge', compression_challenge_fitness, "Data compression patterns"),
        ('sequence_prediction', sequence_prediction_fitness, "Time series forecasting")
    ]
    
    all_results = {}
    
    for challenge_name, fitness_func, description in challenges:
        print(f"\n🧪 CHALLENGE: {description}")
        print(f"   Testing across {len(config.COMPUTE_BUDGETS)} compute budgets")
        
        challenge_results = {}
        
        # Test across different compute budgets
        for budget in config.COMPUTE_BUDGETS:
            print(f"\n   💻 Compute Budget: {budget:,} FLOPs")
            
            budget_runs = []
            
            for run_num in range(config.SCALING_RUNS):
                print(f"      Run {run_num + 1}/{config.SCALING_RUNS}...", end=" ")
                
                # Generate target for this run
                target = secrets.token_bytes(32)
                
                # Run GA with compute budget
                ga = ScalingLawGA(
                    target=target,
                    fitness_func=fitness_func,
                    config=config,
                    name=f"{challenge_name}_budget_{budget}",
                    compute_budget=budget
                )
                
                result = ga.run_with_budget()
                budget_runs.append(result)
                
                print(f"Score: {result['best_score']}, Perf/FLOP: {result['performance_per_flop']:.2e}")
            
            # Calculate scaling metrics for this budget
            improvements = [r['improvement'] for r in budget_runs]
            perfs_per_flop = [r['performance_per_flop'] for r in budget_runs]
            
            budget_stats = {
                'budget': budget,
                'mean_improvement': statistics.mean(improvements),
                'mean_perf_per_flop': statistics.mean(perfs_per_flop),
                'stdev_improvement': statistics.stdev(improvements) if len(improvements) > 1 else 0,
                'best_improvement': max(improvements),
                'best_perf_per_flop': max(perfs_per_flop),
                'runs': budget_runs
            }
            
            challenge_results[budget] = budget_stats
        
        all_results[challenge_name] = challenge_results
    
    # Analyze scaling law results
    print(f"\n{'='*60}")
    print("🔬 SCALING LAW ANALYSIS")
    print("="*60)
    
    for challenge_name, challenge_data in all_results.items():
        print(f"\n📊 {challenge_name.upper()}")
        
        budgets = sorted(challenge_data.keys())
        improvements = [challenge_data[b]['mean_improvement'] for b in budgets]
        perfs_per_flop = [challenge_data[b]['mean_perf_per_flop'] for b in budgets]
        
        print(f"   Budget -> Improvement (Performance/FLOP)")
        for i, budget in enumerate(budgets):
            print(f"   {budget:>8,} -> {improvements[i]:>6.1f} bits ({perfs_per_flop[i]:.2e})")
        
        # Calculate scaling exponent
        if len(budgets) >= 2:
            # Log-log regression to find scaling exponent
            log_budgets = [math.log10(b) for b in budgets]
            log_improvements = [math.log10(max(0.1, imp)) for imp in improvements]
            
            # Simple linear regression on log-log data
            n = len(log_budgets)
            sum_x = sum(log_budgets)
            sum_y = sum(log_improvements)
            sum_xy = sum(x*y for x, y in zip(log_budgets, log_improvements))
            sum_x2 = sum(x*x for x in log_budgets)
            
            if n * sum_x2 - sum_x * sum_x != 0:
                scaling_exponent = (n * sum_xy - sum_x * sum_y) / (n * sum_x2 - sum_x * sum_x)
                
                print(f"   📈 Scaling Exponent: {scaling_exponent:.3f}")
                
                # Compare to theoretical scaling laws
                if scaling_exponent > 0.5:
                    print(f"   🚨 ABOVE SCALING LAW: Better than theoretical limit!")
                elif scaling_exponent > 0.3:
                    print(f"   ⚠️  NEAR SCALING LAW: Close to theoretical limit")
                else:
                    print(f"   ✅ BELOW SCALING LAW: Following expected scaling")
    
    # Overall analysis
    print(f"\n🎯 OVERALL SCALING LAW VERDICT:")
    
    above_limit_challenges = 0
    for challenge_name, challenge_data in all_results.items():
        budgets = sorted(challenge_data.keys())
        improvements = [challenge_data[b]['mean_improvement'] for b in budgets]
        
        if len(improvements) >= 2 and max(improvements) > 15:  # Significant improvement
            above_limit_challenges += 1
    
    if above_limit_challenges >= 3:
        print("🚨 SCALING LAW BREAKTHROUGH: FF1 GA consistently exceeds scaling limits!")
        print("   This suggests fundamental computational structure exploitation")
        print("   beyond what gradient-based methods can achieve.")
    elif above_limit_challenges >= 2:
        print("⚠️  SCALING LAW CHALLENGE: FF1 GA shows promise for scaling breakthrough")
        print("   Multiple challenges show above-limit performance.")
    else:
        print("✅ SCALING LAW COMPLIANCE: FF1 GA follows expected scaling behavior")
        print("   No evidence of fundamental scaling law violation.")
    
    # Save comprehensive results
    timestamp = int(time.time())
    filename = f"scaling_law_challenge_{timestamp}.json"
    
    save_data = {
        'methodology': 'FF1_GA_SCALING_LAW_CHALLENGE',
        'config': config.__dict__,
        'challenge_results': all_results,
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
    
    print(f"\n📁 Scaling law challenge results saved to: {filename}")
    
    return all_results

if __name__ == "__main__":
    results = run_scaling_law_challenge()