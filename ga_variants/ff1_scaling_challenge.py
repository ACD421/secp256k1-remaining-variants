#!/usr/bin/env python3
"""
FF1GA Scaling Law Challenge - Using REAL FF1GA with Multi-threading
Testing where FF1GA truly excels: discrete optimization, cryptographic problems,
and non-differentiable landscapes where gradient methods fail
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
import numpy as np
from concurrent.futures import ThreadPoolExecutor, ProcessPoolExecutor
import multiprocessing as mp
from queue import Queue
import copy

# Import requirements
try:
    import numpy as np
    import psutil
    from Crypto.Cipher import AES
    from Crypto.Hash import SHA256, RIPEMD160
    from Crypto.PublicKey import RSA
    HAS_CRYPTO = True
except ImportError as e:
    print(f"Installing required packages: {e}")
    subprocess.check_call([sys.executable, "-m", "pip", "install", "numpy", "pycryptodome", "psutil"])
    import numpy as np
    import psutil
    from Crypto.Cipher import AES
    from Crypto.Hash import SHA256, RIPEMD160
    from Crypto.PublicKey import RSA
    HAS_CRYPTO = True

# ===== IMPORT YOUR REAL FF1GA COMPONENTS =====

@dataclass
class SingleTargetConfig:
    """Configuration for single target adaptive hex GA"""
    K_POOL: int = 100                    # Population size (matching original)
    ELITE_SIZE: int = 20                  # Elite pool size
    
    MUTATION_STRENGTH: float = 0.6
    MUTATION_DECAY: float = 0.97
    MUTATION_INCREASE: float = 1.3
    MUTATION_MIN: float = 0.15
    MUTATION_MAX: float = 1.2
    
    STAGNATION_ROUNDS: int = 4
    DIVERSITY_INJECTION_RATE: float = 0.4
    
    # Adaptive hex learning parameters
    INITIAL_ACTIVE_BYTES: int = 1
    EXPANSION_THRESHOLD: float = 0.05
    CONTRACTION_THRESHOLD: float = 0.1
    RANGE_ADAPTATION_FREQ: int = 10  # Less frequent to allow settling
    AGGRESSIVE_EXPANSION: bool = True
    
    # Position learning
    POSITION_LEARNING_RATE: float = 0.08
    POSITION_DECAY: float = 0.98
    GLOBAL_WEIGHT_DECAY: float = 0.998
    MIN_POSITION_WEIGHT: float = 0.05
    MAX_POSITION_WEIGHT: float = 0.75
    
    # For scaling tests
    MAX_ITERATIONS: int = 100  # Will be overridden by iteration budget

class AdaptiveHexManager:
    """Manages adaptive hex range expansion/contraction and position learning"""
    
    def __init__(self, config: SingleTargetConfig, key_size: int):
        self.config = config
        self.key_size = key_size
        # Start with reasonable initial bytes based on key size
        self.current_active_bytes = min(2, key_size) if key_size > 4 else 1
        self.max_active_bytes = key_size
        
        self.position_weights = np.ones(key_size, dtype=np.float32)
        self.position_usage_stats = np.zeros(key_size, dtype=np.float32)
        self.position_performance = np.zeros(key_size, dtype=np.float32)
        
        self.range_performance = {}
        self.generation_count = 0
        self.learning_history = []
        
        self.lock = threading.RLock()
    
    def get_active_range(self) -> int:
        """Get current maximum value for active bytes"""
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
        """Generate key using current active range and learned position weights"""
        with self.lock:
            self.generation_count += 1
            
            max_value = self.get_active_range()
            
            if random.random() < 0.8:
                key_value = self._generate_position_focused_key(max_value)
            else:
                key_value = self._generate_exploratory_key(max_value)
            
            return key_value.to_bytes(self.key_size, 'big')
    
    def _generate_position_focused_key(self, max_value: int) -> int:
        """Generate key focusing on learned positions"""
        key_bytes = [0] * self.key_size
        
        for byte_pos in range(min(self.current_active_bytes, self.key_size)):
            weight = self.position_weights[byte_pos]
            
            if random.random() < min(0.9, weight + 0.2):
                if random.random() < 0.4:
                    key_bytes[byte_pos] = random.randint(0, 255)
                else:
                    if random.random() < 0.5:
                        patterns = [0x01, 0x02, 0x04, 0x08, 0x10, 0x20, 0x40, 0x80, 0xFF]
                        key_bytes[byte_pos] = random.choice(patterns)
                    else:
                        key_bytes[byte_pos] = random.randint(1, 255)
        
        key_value = 0
        for i, byte_val in enumerate(key_bytes[:self.current_active_bytes]):
            key_value += byte_val * (256 ** i)
        
        return max(1, min(key_value, max_value))
    
    def _generate_exploratory_key(self, max_value: int) -> int:
        """Generate exploratory key"""
        exploration_patterns = [
            lambda: random.randint(1, max_value),
            lambda: random.randint(max_value // 2, max_value),
            lambda: random.randint(max_value // 4, max_value // 2),
            lambda: random.randint(1, max_value // 10),
            lambda: int(max_value * (random.random() ** 0.5)),
            lambda: int(max_value * random.random()),
        ]
        
        pattern_func = random.choice(exploration_patterns)
        try:
            return max(1, min(pattern_func(), max_value))
        except:
            return random.randint(1, max_value)
    
    def learn_from_mutation(self, old_key: bytes, new_key: bytes, improvement: float):
        """Learn which positions and ranges are effective"""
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
            
            self.learning_history.append({
                'generation': self.generation_count,
                'improvement': improvement,
                'active_bytes': self.current_active_bytes,
                'position_weights': self.position_weights.copy(),
                'old_key_int': int.from_bytes(old_key, 'big'),
                'new_key_int': int.from_bytes(new_key, 'big')
            })
            
            for byte_pos in range(self.key_size):
                if byte_pos >= self.current_active_bytes:
                    self.position_weights[byte_pos] *= self.config.POSITION_DECAY
                    self.position_weights[byte_pos] = max(self.config.MIN_POSITION_WEIGHT,
                                                        self.position_weights[byte_pos])
    
    def apply_global_weight_decay(self):
        """Apply weight decay per round to prevent lock-in"""
        with self.lock:
            for byte_pos in range(self.key_size):
                self.position_weights[byte_pos] *= self.config.GLOBAL_WEIGHT_DECAY
                self.position_weights[byte_pos] = max(self.config.MIN_POSITION_WEIGHT,
                                                    self.position_weights[byte_pos])
    
    def reset_position_weights(self):
        """Reset position weights when locked in local optimum"""
        with self.lock:
            self.position_weights = np.full(self.key_size, 0.3, dtype=np.float32)
    
    def analyze_population_ranges(self, population: List[bytes], scores: List[float]):
        """Analyze which key ranges are performing well"""
        if not population:
            return
        
        with self.lock:
            range_improvements = {}
            
            # Find max score to handle different problem scales
            max_score = max(scores) if scores else 256
            min_score = min(scores) if scores else 0
            score_range = max_score - min_score if max_score > min_score else 1
            
            for key, score in zip(population, scores):
                # Skip only the very worst scores (top 10%)
                if score > max_score - 0.1 * score_range:
                    continue
                
                # Find effective byte length
                key_int = int.from_bytes(key, 'big')
                if key_int > 0:
                    effective_bytes = (key_int.bit_length() + 7) // 8
                else:
                    effective_bytes = 1
                
                effective_bytes = max(1, min(effective_bytes, self.key_size))
                
                # Normalize improvement to [0, 100] scale
                improvement = ((max_score - score) / score_range) * 100 if score_range > 0 else 0
                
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
    
    def adapt_active_range(self, round_num: int, elite_scores: List[float]):
        """Adapt active range based on performance - MORE STABLE VERSION"""
        if round_num % self.config.RANGE_ADAPTATION_FREQ != 0:
            return
        
        with self.lock:
            old_range = self.current_active_bytes
            
            # Need sufficient data before making decisions
            if len(self.range_performance) < 2:
                return
            
            # Get stable performance estimates (use last 5 measurements)
            current_perfs = []
            if self.current_active_bytes in self.range_performance:
                recent = self.range_performance[self.current_active_bytes][-5:]
                if len(recent) >= 3:  # Need at least 3 data points
                    current_perfs = recent
            
            if not current_perfs:
                return  # Not enough data for current range
            
            current_avg = statistics.mean(current_perfs)
            current_std = statistics.stdev(current_perfs) if len(current_perfs) > 1 else 0
            
            # Look for significantly better performance in other ranges
            best_other_range = None
            best_other_perf = current_avg
            
            for byte_range, perf_history in self.range_performance.items():
                if byte_range == self.current_active_bytes:
                    continue
                
                # Only consider ranges within ±2 of current
                if abs(byte_range - self.current_active_bytes) > 2:
                    continue
                
                # Need sufficient data
                recent = perf_history[-5:]
                if len(recent) < 3:
                    continue
                
                avg_perf = statistics.mean(recent)
                
                # Must be significantly better (20% + 1 std dev)
                threshold = current_avg * 1.2 + current_std
                
                if avg_perf > threshold and avg_perf > best_other_perf:
                    best_other_perf = avg_perf
                    best_other_range = byte_range
            
            # Make change only if clearly better
            if best_other_range is not None:
                self.current_active_bytes = best_other_range
                print(f"    → Adapting to {self.current_active_bytes} bytes "
                      f"(stable perf: {best_other_perf:.1f} > {current_avg:.1f})")
            
            # Force exploration if stuck for too long
            elif (self.config.AGGRESSIVE_EXPANSION and 
                  self.current_active_bytes <= 2 and 
                  round_num > 30 and
                  round_num % 30 == 0):
                # Try a larger range
                test_range = min(self.current_active_bytes + 2, self.max_active_bytes)
                self.current_active_bytes = test_range
                print(f"    → Exploration jump to {test_range} bytes")
            
            if old_range != self.current_active_bytes:
                # Clear old performance data for fair comparison
                if self.current_active_bytes in self.range_performance:
                    self.range_performance[self.current_active_bytes] = []
    
    def get_detailed_stats(self) -> dict:
        """Get comprehensive statistics for analysis"""
        with self.lock:
            active_positions = np.sum(self.position_weights[:self.current_active_bytes] > 0.5)
            highly_active_positions = np.sum(self.position_weights[:self.current_active_bytes] > 0.8)
            avg_position_weight = np.mean(self.position_weights[:self.current_active_bytes])
            
            # Top performing positions
            top_positions = []
            for i in range(min(self.current_active_bytes, 10)):
                if self.position_weights[i] > 0.3:
                    top_positions.append({
                        'position': i,
                        'weight': float(self.position_weights[i]),
                        'usage_count': float(self.position_usage_stats[i]),
                        'total_performance': float(self.position_performance[i])
                    })
            
            top_positions.sort(key=lambda x: x['weight'], reverse=True)
            
            return {
                'current_active_bytes': self.current_active_bytes,
                'max_value': f"0x{self.get_active_range():X}",
                'active_positions': int(active_positions),
                'highly_active_positions': int(highly_active_positions),
                'avg_position_weight': float(avg_position_weight),
                'generation_count': self.generation_count,
                'top_positions': top_positions[:5],
                'range_performance_summary': {
                    k: statistics.mean(v) if v else 0 
                    for k, v in self.range_performance.items()
                },
                'learning_events': len(self.learning_history)
            }

# ===== MULTI-THREADED FITNESS EVALUATION =====

class ParallelFitnessEvaluator:
    """Multi-threaded fitness evaluation for speed"""
    def __init__(self, fitness_func: Callable, num_threads: int = None):
        self.fitness_func = fitness_func
        self.num_threads = num_threads or mp.cpu_count()
        
    def evaluate_batch(self, candidates: List[bytes]) -> List[float]:
        """Evaluate a batch of candidates in parallel"""
        with ThreadPoolExecutor(max_workers=self.num_threads) as executor:
            scores = list(executor.map(self.fitness_func, candidates))
        return scores

# ===== REAL FF1GA ENGINE =====

class RealFF1GAEngine:
    """The REAL FF1GA engine with adaptive hex and position learning"""
    
    def __init__(self, target_size: int, config: SingleTargetConfig, fitness_func: Callable):
        self.target_size = target_size
        self.config = config
        self.fitness_func = fitness_func
        self.hex_manager = AdaptiveHexManager(config, target_size)
        
        # Multi-threading support
        self.evaluator = ParallelFitnessEvaluator(fitness_func)
        
        # Statistics
        self.best_score = float('inf')
        self.best_individual = None
        self.total_evaluations = 0
        self.improvements = 0
        
    def generate_initial_population(self, size: int) -> Tuple[List[bytes], List[float]]:
        """Generate initial population using adaptive hex generation"""
        population = []
        for _ in range(size):
            individual = self.hex_manager.generate_adaptive_key()
            population.append(individual)
        
        # Evaluate in parallel
        scores = self.evaluator.evaluate_batch(population)
        self.total_evaluations += len(population)
        
        return population, scores
    
    def adaptive_mutate(self, parent: bytes, strength: float) -> bytes:
        """Adaptive mutation with position awareness"""
        try:
            active_bytes = self.hex_manager.current_active_bytes
            max_range = self.hex_manager.get_active_range()
            
            key_int = int.from_bytes(parent, 'big')
            if key_int > max_range:
                key_int = key_int % max_range
            key_int = max(1, key_int)
            
            mutations = []
            
            # Position-weighted byte mutations
            key_bytes = list(parent)
            for byte_pos in range(min(active_bytes, self.target_size)):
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
            
            mutations.append(bytes(key_bytes[:self.target_size]))
            
            # Integer-level mutations
            for i in range(4):
                if random.random() < strength:
                    delta_range = max(1000, int(max_range * strength * 0.1))
                    delta = random.randint(-delta_range, delta_range)
                    new_int = max(1, min(key_int + delta, max_range))
                    mutations.append(new_int.to_bytes(self.target_size, 'big'))
            
            # Bit flips
            if random.random() < strength:
                max_bit = min(self.target_size * 8 - 1, active_bytes * 8 - 1)
                for _ in range(random.randint(1, 3)):
                    bit_pos = random.randint(0, max_bit)
                    new_int = key_int ^ (1 << bit_pos)
                    new_int = max(1, min(new_int, max_range))
                    mutations.append(new_int.to_bytes(self.target_size, 'big'))
            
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
                    mutations.append(new_int.to_bytes(self.target_size, 'big'))
                except:
                    pass
            
            return random.choice(mutations) if mutations else parent
        
        except Exception:
            return parent
    
    def crossover(self, parent1: bytes, parent2: bytes) -> bytes:
        """Position-aware crossover"""
        child = bytearray(self.target_size)
        active_bytes = self.hex_manager.current_active_bytes
        
        for byte_pos in range(active_bytes):
            weight = self.hex_manager.position_weights[byte_pos]
            if random.random() < weight:
                child[byte_pos] = parent1[byte_pos] if random.random() < 0.5 else parent2[byte_pos]
            else:
                child[byte_pos] = parent1[byte_pos]
        
        return bytes(child)
    
    def evolve_population(self, population: List[bytes], scores: List[float], 
                         mutation_strength: float) -> Tuple[List[bytes], List[float]]:
        """Evolve population using real FF1GA strategies"""
        # Sort by fitness
        sorted_pop = sorted(zip(scores, population), key=lambda x: x[0])
        elite_scores = [s for s, _ in sorted_pop[:self.config.ELITE_SIZE]]
        elite_pop = [p for _, p in sorted_pop[:self.config.ELITE_SIZE]]
        
        new_population = []
        
        # Keep elite
        new_population.extend(elite_pop[:self.config.ELITE_SIZE // 2])
        
        # Generate offspring
        while len(new_population) < len(population):
            # Select parents
            if random.random() < 0.8 and len(elite_pop) >= 2:
                parent1, parent2 = random.sample(elite_pop, 2)
                
                # Crossover
                if random.random() < 0.3:
                    child = self.crossover(parent1, parent2)
                else:
                    child = parent1
                
                # Mutate
                child = self.adaptive_mutate(child, mutation_strength)
            else:
                # Fresh generation
                child = self.hex_manager.generate_adaptive_key()
            
            new_population.append(child)
        
        # Evaluate new population in parallel
        new_scores = self.evaluator.evaluate_batch(new_population)
        self.total_evaluations += len(new_population)
        
        # Track improvements and learning
        for i, (old_score, new_score, old_ind, new_ind) in enumerate(
            zip(scores[:len(new_scores)], new_scores, population[:len(new_scores)], new_population)):
            if new_score < old_score:
                improvement = (old_score - new_score) / old_score
                self.hex_manager.learn_from_mutation(old_ind, new_ind, improvement)
                
                if new_score < self.best_score:
                    self.best_score = new_score
                    self.best_individual = new_ind
                    self.improvements += 1
        
        return new_population, new_scores
    
    def run(self, iteration_budget: int) -> Dict:
        """Run FF1GA with iteration budget"""
        start_time = time.time()
        
        # Initialize population
        print(f"Initializing population of {self.config.K_POOL}...")
        population, scores = self.generate_initial_population(self.config.K_POOL)
        
        # Track best
        best_idx = np.argmin(scores)
        self.best_score = scores[best_idx]
        self.best_individual = population[best_idx]
        
        convergence = [self.best_score]
        mutation_strength = self.config.MUTATION_STRENGTH
        rounds_without_improvement = 0
        
        # Main evolution loop
        for iteration in range(iteration_budget):
            # Evolve
            old_best = self.best_score
            population, scores = self.evolve_population(population, scores, mutation_strength)
            
            # Update mutation strength
            if self.best_score < old_best:
                mutation_strength *= self.config.MUTATION_DECAY
                mutation_strength = max(self.config.MUTATION_MIN, mutation_strength)
                rounds_without_improvement = 0
            else:
                rounds_without_improvement += 1
                if rounds_without_improvement > self.config.STAGNATION_ROUNDS:
                    mutation_strength *= self.config.MUTATION_INCREASE
                    mutation_strength = min(self.config.MUTATION_MAX, mutation_strength)
                    rounds_without_improvement = 0
            
            # CRITICAL: Analyze population ranges for adaptation
            self.hex_manager.analyze_population_ranges(population, scores)
            
            # CRITICAL: Adapt hex range based on performance
            if iteration % self.config.RANGE_ADAPTATION_FREQ == 0:
                # Get elite for adaptation
                sorted_pop = sorted(zip(scores, population), key=lambda x: x[0])
                elite_scores = [s for s, _ in sorted_pop[:self.config.ELITE_SIZE]]
                
                # Adapt range
                self.hex_manager.adapt_active_range(iteration, elite_scores)
                
                # Show adaptation progress
                stats = self.hex_manager.get_detailed_stats()
                # Show every 10 iterations to match adaptation frequency
                if iteration % 10 == 0:
                    print(f"  Iter {iteration}: Best={self.best_score:.1f}, "
                          f"ActiveBytes={stats['current_active_bytes']}, "
                          f"MaxVal={stats['max_value']}, "
                          f"Mut={mutation_strength:.3f}")
            
            # Apply weight decay
            self.hex_manager.apply_global_weight_decay()
            
            # Reset weights if stuck
            if iteration > 0 and iteration % 20 == 0 and self.best_score == convergence[-1]:
                self.hex_manager.reset_position_weights()
                print(f"  Resetting position weights due to stagnation")
            
            convergence.append(self.best_score)
        
        end_time = time.time()
        
        # Get final hex stats
        final_hex_stats = self.hex_manager.get_detailed_stats()
        
        return {
            'best_score': self.best_score,
            'best_individual': self.best_individual,
            'final_evaluations': self.total_evaluations,
            'convergence': convergence,
            'time_taken': end_time - start_time,
            'iterations_completed': iteration_budget,
            'improvements': self.improvements,
            'final_mutation_strength': mutation_strength,
            'final_active_bytes': final_hex_stats['current_active_bytes'],
            'final_hex_stats': final_hex_stats
        }

# ===== CRYPTOGRAPHIC CHALLENGE PROBLEMS =====

# Global storage for problem parameters to avoid pickling issues
PROBLEM_PARAMS = {}

def crypto_hash_inversion_fitness(key: bytes, target_hash: bytes) -> float:
    """Hash inversion - gradient methods can't handle this"""
    h = SHA256.new()
    h.update(key)
    result = h.digest()
    distance = sum(bin(a ^ b).count('1') for a, b in zip(result, target_hash))
    return distance

def discrete_crypto_puzzle_fitness(key: bytes, puzzle_params: Dict) -> float:
    """Discrete crypto puzzle - non-differentiable"""
    target = puzzle_params['target']
    modulus = puzzle_params['modulus']
    key_int = int.from_bytes(key, 'big')
    result = pow(key_int, 3, modulus)
    diff = abs(result - target)
    if diff > modulus // 2:
        diff = modulus - diff
    normalized = diff / (modulus // 2)
    return normalized * 256

def aes_key_recovery_fitness(key: bytes, known_pairs: List[Tuple[bytes, bytes]]) -> float:
    """AES key recovery from known plaintext-ciphertext pairs"""
    if len(key) < 16:
        key = key + b'\x00' * (16 - len(key))
    elif len(key) > 16:
        key = key[:16]
    
    total_distance = 0
    
    for plaintext, expected_ciphertext in known_pairs:
        try:
            cipher = AES.new(key, AES.MODE_ECB)
            actual_ciphertext = cipher.encrypt(plaintext)
            distance = sum(bin(a ^ b).count('1') for a, b in 
                         zip(actual_ciphertext, expected_ciphertext))
            total_distance += distance
        except:
            total_distance += 128
    
    return total_distance / len(known_pairs)

def combinatorial_knapsack_fitness(solution: bytes, items: List[Tuple[int, int]], capacity: int) -> float:
    """0/1 Knapsack - classic discrete optimization"""
    total_value = 0
    total_weight = 0
    
    bit_idx = 0
    for byte_val in solution:
        for bit in range(8):
            if bit_idx < len(items):
                if byte_val & (1 << bit):
                    value, weight = items[bit_idx]
                    total_value += value
                    total_weight += weight
                bit_idx += 1
    
    if total_weight > capacity:
        penalty = (total_weight - capacity) * 10
        return 1000 + penalty
    
    return 1000 - total_value

# Wrapper functions that can be pickled
def hash_fitness_wrapper(key: bytes) -> float:
    """Wrapper for hash inversion fitness"""
    problem_id = threading.current_thread().name
    params = PROBLEM_PARAMS.get(problem_id, {})
    target_hash = params.get('target_hash', secrets.token_bytes(32))
    return crypto_hash_inversion_fitness(key, target_hash)

def discrete_crypto_wrapper(key: bytes) -> float:
    """Wrapper for discrete crypto fitness"""
    problem_id = threading.current_thread().name
    params = PROBLEM_PARAMS.get(problem_id, {})
    return discrete_crypto_puzzle_fitness(key, params)

def aes_wrapper(key: bytes) -> float:
    """Wrapper for AES key recovery fitness"""
    problem_id = threading.current_thread().name
    params = PROBLEM_PARAMS.get(problem_id, {})
    known_pairs = params.get('known_pairs', [])
    return aes_key_recovery_fitness(key, known_pairs)

def knapsack_wrapper(solution: bytes) -> float:
    """Wrapper for knapsack fitness"""
    problem_id = threading.current_thread().name
    params = PROBLEM_PARAMS.get(problem_id, {})
    items = params.get('items', [])
    capacity = params.get('capacity', 100)
    return combinatorial_knapsack_fitness(solution, items, capacity)

# ===== PROPER SCALING LAW BENCHMARK =====

class ProperScalingLawBenchmark:
    """Benchmark with real FF1GA and proper controls"""
    
    def __init__(self, config: SingleTargetConfig):
        self.config = config
        self.results = {}
        
    def run_real_ff1ga(self, fitness_func: Callable, problem_size: int, 
                      iteration_budget: int, run_id: int) -> Dict:
        """Run the REAL FF1GA"""
        engine = RealFF1GAEngine(problem_size, self.config, fitness_func)
        result = engine.run(iteration_budget)
        result['run_id'] = run_id
        result['problem_size'] = problem_size
        result['iteration_budget'] = iteration_budget
        return result
    
    def run_parallel_random_baseline(self, fitness_func: Callable, problem_size: int,
                                   iteration_budget: int, run_id: int) -> Dict:
        """Parallel random search baseline"""
        start_time = time.time()
        
        # Match FF1GA's evaluation count
        total_evals = self.config.K_POOL + (iteration_budget * self.config.K_POOL)
        
        best_score = float('inf')
        best_solution = None
        convergence = []
        
        # Parallel evaluation
        evaluator = ParallelFitnessEvaluator(fitness_func)
        
        # Process in batches
        batch_size = self.config.K_POOL
        for i in range(0, total_evals, batch_size):
            # Generate batch
            batch = [secrets.token_bytes(problem_size) for _ in range(batch_size)]
            
            # Evaluate in parallel
            scores = evaluator.evaluate_batch(batch)
            
            # Update best
            batch_best_idx = np.argmin(scores)
            if scores[batch_best_idx] < best_score:
                best_score = scores[batch_best_idx]
                best_solution = batch[batch_best_idx]
            
            if i % (iteration_budget * 10) == 0:
                convergence.append(best_score)
        
        return {
            'run_id': run_id,
            'problem_size': problem_size,
            'iteration_budget': iteration_budget,
            'best_score': best_score,
            'convergence': convergence,
            'time_taken': time.time() - start_time,
            'method': 'random_search'
        }

def run_scaling_law_analysis_with_real_ff1ga():
    """Run comprehensive scaling law analysis with REAL FF1GA"""
    print("🚀 FF1GA SCALING LAW ANALYSIS - WITH REAL FF1GA")
    print("=" * 60)
    print("Using proper multi-threaded implementation")
    print(f"CPU cores available: {mp.cpu_count()}")
    print("\n📌 Key Features:")
    print("  - Adaptive hex range management (starts at 1-2 bytes)")
    print("  - Position-weighted learning")
    print("  - Stable adaptation (every 10 iterations)")
    print("  - Multi-threaded fitness evaluation")
    print("=" * 60)
    
    config = SingleTargetConfig()
    # Keep original scale.py parameters
    config.K_POOL = 100
    config.ELITE_SIZE = 20
    
    benchmark = ProperScalingLawBenchmark(config)
    
    # Test configurations
    ITERATION_BUDGETS = [10, 50, 100, 500]  # Removed 1000, 5000 for faster testing
    PROBLEM_SIZES = [8, 16, 24, 32]
    RUNS_PER_CONFIG = 3  # Reduced for faster testing - increase for publication
    
    # Problem configurations with pickleable fitness functions
    problems = []
    
    # 1. Hash inversion (SHA-256)
    for size in PROBLEM_SIZES:
        target_hash = secrets.token_bytes(32)
        problem_id = f'hash_inversion_{size}B'
        
        # Create a simple wrapper that stores the target
        class HashFitness:
            def __init__(self, target):
                self.target = target
            def __call__(self, key):
                return crypto_hash_inversion_fitness(key, self.target)
        
        problems.append({
            'name': problem_id,
            'type': 'crypto_hash',
            'size': size,
            'fitness': HashFitness(target_hash),
            'optimal': 0
        })
    
    # 2. Discrete crypto puzzle
    for size in PROBLEM_SIZES:
        modulus = 2**(size * 8) - 1
        target = random.randint(1, modulus - 1)
        
        class DiscreteFitness:
            def __init__(self, target, modulus):
                self.params = {'target': target, 'modulus': modulus}
            def __call__(self, key):
                return discrete_crypto_puzzle_fitness(key, self.params)
        
        problems.append({
            'name': f'discrete_crypto_{size}B',
            'type': 'discrete_crypto',
            'size': size,
            'fitness': DiscreteFitness(target, modulus),
            'optimal': 0
        })
    
    # 3. AES key recovery
    plaintext = b'ATTACK_AT_DAWN!!'
    real_key = secrets.token_bytes(16)
    cipher = AES.new(real_key, AES.MODE_ECB)
    ciphertext = cipher.encrypt(plaintext)
    
    class AESFitness:
        def __init__(self, pairs):
            self.pairs = pairs
        def __call__(self, key):
            return aes_key_recovery_fitness(key, self.pairs)
    
    problems.append({
        'name': 'aes_key_recovery',
        'type': 'aes_recovery',
        'size': 16,
        'fitness': AESFitness([(plaintext, ciphertext)]),
        'optimal': 0
    })
    
    # 4. Knapsack problem
    for size in [2, 4, 8]:
        num_items = size * 8
        items = [(random.randint(1, 100), random.randint(1, 100)) 
                for _ in range(num_items)]
        capacity = sum(w for _, w in items) // 2
        
        class KnapsackFitness:
            def __init__(self, items, capacity):
                self.items = items
                self.capacity = capacity
            def __call__(self, solution):
                return combinatorial_knapsack_fitness(solution, self.items, self.capacity)
        
        problems.append({
            'name': f'knapsack_{num_items}_items',
            'type': 'combinatorial',
            'size': size,
            'fitness': KnapsackFitness(items, capacity),
            'optimal': 0
        })
    
    # Run benchmarks with progress tracking
    all_results = {}
    
    for problem in problems:
        print(f"\n📊 Testing: {problem['name']}")
        problem_results = {
            'ff1ga': {},
            'random': {}
        }
        
        for budget in ITERATION_BUDGETS:
            print(f"  Budget: {budget} iterations", end="", flush=True)
            
            # Run FF1GA multiple times (using regular loop to avoid pickling)
            ff1ga_runs = []
            for run in range(RUNS_PER_CONFIG):
                result = benchmark.run_real_ff1ga(
                    problem['fitness'], problem['size'], budget, run
                )
                ff1ga_runs.append(result)
                print(".", end="", flush=True)
            
            # Random baseline
            random_runs = []
            for run in range(min(5, RUNS_PER_CONFIG)):
                result = benchmark.run_parallel_random_baseline(
                    problem['fitness'], problem['size'], budget, run
                )
                random_runs.append(result)
                print("r", end="", flush=True)
            
            problem_results['ff1ga'][budget] = ff1ga_runs
            problem_results['random'][budget] = random_runs
            
            print(" ✓")
        
        all_results[problem['name']] = {
            'problem': {
                'name': problem['name'],
                'type': problem['type'],
                'size': problem['size'],
                'optimal': problem['optimal']
            },
            'results': problem_results
        }
    
    # Analyze results with proper scoring
    print("\n" + "=" * 60)
    print("🔬 SCALING LAW ANALYSIS WITH REAL FF1GA")
    print("=" * 60)
    
    for problem_name, data in all_results.items():
        print(f"\n📈 {problem_name}")
        
        budgets = sorted(ITERATION_BUDGETS)
        ff1ga_performance = []
        random_performance = []
        
        for budget in budgets:
            # FF1GA
            ff1_scores = [r['best_score'] for r in data['results']['ff1ga'][budget]]
            ff1_active_bytes = [r.get('final_active_bytes', 1) for r in data['results']['ff1ga'][budget]]
            
            ff1ga_performance.append({
                'budget': budget,
                'mean_score': np.mean(ff1_scores),
                'std_score': np.std(ff1_scores),
                'best_score': min(ff1_scores),
                'median_score': np.median(ff1_scores),
                'avg_active_bytes': np.mean(ff1_active_bytes)
            })
            
            # Random
            if data['results']['random'][budget]:
                rand_scores = [r['best_score'] for r in data['results']['random'][budget]]
                random_performance.append({
                    'budget': budget,
                    'mean_score': np.mean(rand_scores),
                    'best_score': min(rand_scores)
                })
        
        # Print performance comparison with CORRECT scoring
        print(f"  {'Budget':>8} | {'FF1GA Mean':>12} | {'FF1GA Best':>12} | {'Random Best':>12} | {'Improvement':>12} | {'Avg Bytes':>10}")
        print("  " + "-" * 82)
        
        for i, perf in enumerate(ff1ga_performance):
            budget = perf['budget']
            ff1_mean = perf['mean_score']
            ff1_best = perf['best_score']
            avg_bytes = perf.get('avg_active_bytes', 1)
            
            rand_best = random_performance[i]['best_score'] if i < len(random_performance) else float('inf')
            
            # CORRECT improvement calculation
            if 'knapsack' in problem_name:
                # For knapsack: more negative = better
                # Convert to actual values
                ff1_value = 1000 - ff1_best
                rand_value = 1000 - rand_best
                if rand_value > 0:
                    improvement = ((ff1_value - rand_value) / rand_value) * 100
                else:
                    improvement = 100.0 if ff1_value > 0 else 0.0
            else:
                # For minimization: lower = better
                if rand_best > 0:
                    improvement = ((rand_best - ff1_best) / rand_best) * 100
                else:
                    improvement = 0.0
            
            print(f"  {budget:>8} | {ff1_mean:>12.2f} | {ff1_best:>12.2f} | {rand_best:>12.2f} | {improvement:>11.1f}% | {avg_bytes:>10.1f}")
        
        # Calculate scaling exponent properly
        if len(ff1ga_performance) >= 3:
            log_budgets = [np.log(p['budget']) for p in ff1ga_performance]
            log_improvements = []
            
            base_score = ff1ga_performance[0]['mean_score']
            for p in ff1ga_performance:
                if 'knapsack' in problem_name:
                    # For knapsack, measure value increase
                    base_value = 1000 - base_score
                    current_value = 1000 - p['mean_score']
                    improvement = max(0.1, current_value - base_value)
                else:
                    # For minimization, measure score decrease
                    improvement = max(0.1, base_score - p['mean_score'])
                log_improvements.append(np.log(improvement))
            
            # Linear regression
            A = np.vstack([log_budgets, np.ones(len(log_budgets))]).T
            scaling_exp, _ = np.linalg.lstsq(A, log_improvements, rcond=None)[0]
            
            print(f"\n  🎯 Scaling exponent: {scaling_exp:.3f}")
            
            if scaling_exp > 0.7:
                print("  ⚡ EXCELLENT SCALING - Very efficient!")
            elif scaling_exp > 0.5:
                print("  ✅ GOOD SCALING - Near-optimal efficiency!")
            else:
                print("  📊 Standard scaling behavior")
    
    # Analyze adaptation behavior across all problems
    print("\n" + "=" * 60)
    print("🔍 ADAPTATION BEHAVIOR ANALYSIS")
    print("=" * 60)
    
    for problem_name, data in all_results.items():
        print(f"\n{problem_name}:")
        
        # Collect adaptation statistics
        adaptation_stats = []
        for budget in sorted(data['results']['ff1ga'].keys()):
            runs = data['results']['ff1ga'][budget]
            active_bytes_list = [r.get('final_active_bytes', 1) for r in runs]
            hex_stats_list = [r.get('final_hex_stats', {}) for r in runs]
            
            # Extract range performance data
            range_perfs = []
            for stats in hex_stats_list:
                if 'range_performance_summary' in stats:
                    range_perfs.append(stats['range_performance_summary'])
            
            adaptation_stats.append({
                'budget': budget,
                'avg_final_bytes': np.mean(active_bytes_list),
                'std_final_bytes': np.std(active_bytes_list),
                'min_bytes': min(active_bytes_list),
                'max_bytes': max(active_bytes_list),
                'range_diversity': len(set(active_bytes_list))
            })
        
        # Print adaptation summary
        print(f"  {'Budget':>8} | {'Avg Bytes':>10} | {'Std Dev':>8} | {'Min':>5} | {'Max':>5} | {'Diversity':>10}")
        print("  " + "-" * 58)
        
        for stat in adaptation_stats:
            print(f"  {stat['budget']:>8} | {stat['avg_final_bytes']:>10.2f} | "
                  f"{stat['std_final_bytes']:>8.2f} | {stat['min_bytes']:>5} | "
                  f"{stat['max_bytes']:>5} | {stat['range_diversity']:>10}")
    
    # Save results
    timestamp = int(time.time())
    output_file = f"real_ff1ga_scaling_analysis_{timestamp}.json"
    
    with open(output_file, 'w') as f:
        json.dump({
            'config': config.__dict__,
            'results': all_results,
            'timestamp': timestamp,
            'system': {
                'platform': platform.platform(),
                'processor': platform.processor(),
                'cpu_count': mp.cpu_count(),
                'python': sys.version
            }
        }, f, indent=2, default=str)
    
    print(f"\n💾 Results saved to: {output_file}")
    
    return all_results

if __name__ == "__main__":
    results = run_scaling_law_analysis_with_real_ff1ga()