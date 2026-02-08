#!/usr/bin/env python3
"""
Enhanced Single Target Adaptive Hex-Aware GA with Full Feedback System
Includes byte-to-byte covariance, population feedback, and multi-scale mutations
"""

import time
import random
import math
import hashlib
import struct
from typing import List, Tuple, Callable, Optional, Dict
from dataclasses import dataclass
from concurrent.futures import ThreadPoolExecutor
import threading
from collections import deque
import copy
import statistics

# Your existing imports
try:
    import numpy as np
    try:
        import coincurve
        CRYPTO_ENGINE = 'coincurve'
    except ImportError:
        from ecdsa import SECP256k1, SigningKey
        CRYPTO_ENGINE = 'ecdsa'

    from Crypto.Hash import RIPEMD160
    import multiprocessing as mp
    from multiprocessing import Value, Array
    from queue import SimpleQueue, Empty
    import os

except ImportError:
    print("Installing required packages...")
    import subprocess
    import sys
    subprocess.check_call([sys.executable, "-m", "pip", "install", "numpy", "ecdsa", "pycryptodome"])

    import numpy as np
    from ecdsa import SECP256k1, SigningKey
    from Crypto.Hash import RIPEMD160
    import multiprocessing as mp
    from multiprocessing import Value, Array
    from queue import SimpleQueue, Empty
    import os
    CRYPTO_ENGINE = 'ecdsa'

print(f"✅ Loaded with {CRYPTO_ENGINE} crypto engine")

# PUT YOUR TARGET HASH160 HERE (40 hex characters)
TARGET_HASH160 = "a24922852051a9002ebf4c864a55acb75bb4cf75"  # ← CHANGE THIS TO YOUR TARGET

@dataclass
class SingleTargetConfig:
    """Configuration for single target adaptive hex GA with FULL NEURAL feedback"""
    K_POOL: int = 8000                    # Population size
    ELITE_SIZE: int = 400                 # Elite pool size
    MIN_ELITE_DIVERSITY: float = 8.0
    DIVERSITY_THRESHOLD: float = 12.0

    MUTATION_STRENGTH: float = 0.6
    MUTATION_DECAY: float = 0.97
    MUTATION_INCREASE: float = 1.3
    MUTATION_MIN: float = 0.15
    MUTATION_MAX: float = 1.2

    STAGNATION_ROUNDS: int = 4
    DIVERSITY_INJECTION_RATE: float = 0.4

    # Adaptive hex learning parameters - UNCONSTRAINED
    INITIAL_ACTIVE_BYTES: int = 1         # Start with 1 active byte
    MAX_ACTIVE_BYTES: int = 32            # Full 32 bytes - NO LIMITS
    EXPANSION_THRESHOLD: float = 0.05     # Expand on ANY improvement (5%)
    CONTRACTION_THRESHOLD: float = 0.1    # Very conservative contraction
    RANGE_ADAPTATION_FREQ: int = 2        # Check every 2 rounds - faster adaptation
    AGGRESSIVE_EXPANSION: bool = True     # Force exploration of larger ranges

    # Position learning - UNBIASED
    POSITION_LEARNING_RATE: float = 0.08  # Slower learning to avoid lock-in
    POSITION_DECAY: float = 0.98          # Lighter decay
    GLOBAL_WEIGHT_DECAY: float = 0.998    # Lighter global decay
    MIN_POSITION_WEIGHT: float = 0.05     # Higher minimum
    MAX_POSITION_WEIGHT: float = 0.75     # Lower maximum

    # Single target specific
    MAX_ROUNDS: int = 1000                # More rounds for single target
    DETAILED_LOGGING: bool = True         # Show detailed learning progress
    
    # ENHANCED NEURAL FEEDBACK PARAMETERS
    ENABLE_FEEDBACK_SYSTEM: bool = True
    FEEDBACK_LEARNING_RATE: float = 0.02      # Increased for faster learning
    COVARIANCE_LEARNING_RATE: float = 0.01    # Increased for better correlation capture
    POPULATION_FEEDBACK_WEIGHT: float = 0.4    # Higher weight on population insights
    
    # Neural tracking parameters
    TRACK_EVERY_EVAL: bool = True              # Store EVERY evaluation result
    JACOBIAN_UPDATE_FREQ: int = 50             # Update Jacobian every N evals
    PATTERN_MEMORY_SIZE: int = 5000            # Remember more patterns
    COVARIANCE_MOMENTUM: float = 0.9           # Smooth covariance updates
    
    # Multi-scale learning rates
    BIT_LEARNING_RATE: float = 0.001          # Fine-grained bit correlations
    BYTE_LEARNING_RATE: float = 0.01          # Byte-level patterns
    WORD_LEARNING_RATE: float = 0.05          # Larger structure learning
    
    # Temperature control
    INITIAL_TEMPERATURE: float = 1.0
    MAX_TEMPERATURE: float = 10.0             # Allow very large jumps when stuck
    TEMPERATURE_INCREASE_RATE: float = 1.2    # Faster heating
    TEMPERATURE_DECREASE_RATE: float = 0.9    # Slower cooling

class AdaptiveHexManager:
    """Manages adaptive hex range expansion/contraction and position learning"""

    def __init__(self, config: SingleTargetConfig):
        self.config = config
        self.current_active_bytes = config.INITIAL_ACTIVE_BYTES
        self.max_tested_bytes = config.INITIAL_ACTIVE_BYTES

        # Position importance weights (learned adaptively)
        self.position_weights = np.ones(32, dtype=np.float32)
        self.position_usage_stats = np.zeros(32, dtype=np.float32)
        self.position_performance = np.zeros(32, dtype=np.float32)

        # Range performance tracking
        self.range_performance = {}  # byte_range -> [improvements]
        self.generation_count = 0

        # Learning history for analysis
        self.learning_history = []

        self.lock = threading.RLock()

        print(f"🧠 Adaptive Hex Manager initialized")
        print(f"🧠 Starting with {self.current_active_bytes} active bytes")
        print(f"🧠 Position learning rate: {config.POSITION_LEARNING_RATE}")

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
            return min((2 ** (self.current_active_bytes * 8)) - 1, 2**256 - 1)

    def generate_adaptive_key(self) -> bytes:
        """Generate key using current active range and learned position weights"""
        with self.lock:
            self.generation_count += 1

            max_value = self.get_active_range()

            # Choose generation strategy based on learned patterns
            if random.random() < 0.8:  # 80% focused on learned patterns
                key_value = self._generate_position_focused_key(max_value)
            else:  # 20% exploration
                key_value = self._generate_exploratory_key(max_value)

            return key_value.to_bytes(32, 'big')

    def _generate_position_focused_key(self, max_value: int) -> int:
        """Generate key focusing on learned positions - UNBIASED WITHIN RANGE"""
        key_bytes = [0] * 32

        # Fill bytes based on position weights - BUT USE FULL RANGE
        for byte_pos in range(min(self.current_active_bytes, 32)):
            weight = self.position_weights[byte_pos]

            # Higher weight = more likely to use this position, but FULL VALUE RANGE
            if random.random() < min(0.9, weight + 0.2):
                if random.random() < 0.4:  # REDUCED bias toward patterns
                    # Use random values across full byte range
                    key_bytes[byte_pos] = random.randint(0, 255)
                else:
                    # Still some pattern usage but less dominant
                    if random.random() < 0.5:
                        patterns = [0x01, 0x02, 0x04, 0x08, 0x10, 0x20, 0x40, 0x80, 0xFF]
                        key_bytes[byte_pos] = random.choice(patterns)
                    else:
                        key_bytes[byte_pos] = random.randint(1, 255)

        # Convert to int (little endian for natural progression)
        key_value = 0
        for i, byte_val in enumerate(key_bytes[:self.current_active_bytes]):
            key_value += byte_val * (256 ** i)

        return max(1, min(key_value, max_value))

    def _generate_exploratory_key(self, max_value: int) -> int:
        """Generate exploratory key - FULL RANGE EXPLORATION"""
        # REMOVE BIAS - explore the full range more aggressively
        exploration_patterns = [
            lambda: random.randint(1, max_value),  # Pure random in full range
            lambda: random.randint(max_value // 2, max_value),  # Upper half
            lambda: random.randint(max_value // 4, max_value // 2),  # Middle ranges
            lambda: random.randint(1, max_value // 10),  # Small values (reduced weight)
            lambda: int(max_value * (random.random() ** 0.5)),  # Square root distribution
            lambda: int(max_value * random.random()),  # Linear distribution
        ]

        # Give equal weight to all patterns - NO BIAS toward small values
        pattern_func = random.choice(exploration_patterns)
        try:
            return max(1, min(pattern_func(), max_value))
        except:
            return random.randint(1, max_value)  # Fallback to full range

    def learn_from_mutation(self, old_key: bytes, new_key: bytes, improvement: float):
        """Learn which positions and ranges are effective"""
        if improvement <= 0:
            return

        with self.lock:
            # Learn position importance
            for byte_pos in range(min(self.current_active_bytes, 32)):
                if byte_pos < len(old_key) and byte_pos < len(new_key):
                    old_byte = old_key[byte_pos]
                    new_byte = new_key[byte_pos]

                    if old_byte != new_byte:
                        # This position contributed to improvement
                        learning_factor = improvement * self.config.POSITION_LEARNING_RATE
                        old_weight = self.position_weights[byte_pos]
                        new_weight = min(self.config.MAX_POSITION_WEIGHT, old_weight + learning_factor)
                        self.position_weights[byte_pos] = new_weight
                        self.position_performance[byte_pos] += improvement
                        self.position_usage_stats[byte_pos] += 1

                        if self.config.DETAILED_LOGGING and learning_factor > 0.01:
                            print(f"        🧠 Learned: position {byte_pos} weight "
                                  f"{old_weight:.3f} → {self.position_weights[byte_pos]:.3f} "
                                  f"(improvement: {improvement:.3f})")

            # Record learning event
            self.learning_history.append({
                'generation': self.generation_count,
                'improvement': improvement,
                'active_bytes': self.current_active_bytes,
                'position_weights': self.position_weights.copy(),
                'old_key_int': int.from_bytes(old_key, 'big'),
                'new_key_int': int.from_bytes(new_key, 'big')
            })

            # Decay unused positions gradually
            for byte_pos in range(32):
                if byte_pos >= self.current_active_bytes:
                    self.position_weights[byte_pos] *= self.config.POSITION_DECAY
                    self.position_weights[byte_pos] = max(self.config.MIN_POSITION_WEIGHT,
                                                        self.position_weights[byte_pos])

    def apply_global_weight_decay(self):
        """Apply heavy weight decay per round to prevent lock-in"""
        with self.lock:
            for byte_pos in range(32):
                # Apply global decay to all positions
                self.position_weights[byte_pos] *= self.config.GLOBAL_WEIGHT_DECAY
                # Ensure minimum weight
                self.position_weights[byte_pos] = max(self.config.MIN_POSITION_WEIGHT,
                                                    self.position_weights[byte_pos])

            if self.config.DETAILED_LOGGING and self.generation_count % 5000 == 0:
                avg_weight = np.mean(self.position_weights[:self.current_active_bytes])
                print(f"        🔄 Global weight decay applied, avg weight: {avg_weight:.3f}")

    def reset_position_weights(self):
        """Reset position weights when locked in local optimum"""
        with self.lock:
            # Reset to moderate values instead of 1.0 to encourage exploration
            self.position_weights = np.full(32, 0.3, dtype=np.float32)
            print(f"        🔄 Position weights reset to 0.3 for exploration")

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

                effective_bytes = max(1, min(effective_bytes, 32))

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
                    self.current_active_bytes < self.config.MAX_ACTIVE_BYTES):
                    self.current_active_bytes = min(self.current_active_bytes + 1,
                                                  self.config.MAX_ACTIVE_BYTES)
                    print(f"    🔧 EXPANDING hex range: {old_range} → {self.current_active_bytes} bytes "
                          f"(better performance: {best_larger_perf:.1f} vs current: {current_avg_perf:.1f})")

                elif (best_smaller_perf > current_avg_perf and
                      best_smaller_perf > best_larger_perf and
                      self.current_active_bytes > 1):
                    self.current_active_bytes = max(1, self.current_active_bytes - 1)
                    print(f"    🔧 CONTRACTING hex range: {old_range} → {self.current_active_bytes} bytes "
                          f"(better performance: {best_smaller_perf:.1f} vs current: {current_avg_perf:.1f})")

            # NO FORCED EXPANSION - let performance guide everything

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

    def adaptive_mutate_key(self, key: bytes, strength: float) -> bytes:
        """UNBIASED position-aware mutation across full active range"""
        try:
            active_bytes = self.current_active_bytes
            max_range = self.get_active_range()

            # Convert to working integer
            key_int = int.from_bytes(key, 'big')
            if key_int > max_range:
                key_int = key_int % max_range
            key_int = max(1, key_int)

            mutations = []

            # Position-weighted byte mutations - BUT UNBIASED VALUE DISTRIBUTION
            key_bytes = list(key)
            for byte_pos in range(min(active_bytes, 32)):
                position_weight = self.position_weights[byte_pos]
                mutation_prob = strength * position_weight * 0.6  # Reduced dominance

                if random.random() < mutation_prob:
                    old_byte = key_bytes[byte_pos]
                    if random.random() < 0.5:  # Equal chance for different mutation types
                        # Full range random byte
                        key_bytes[byte_pos] = random.randint(0, 255)
                    elif random.random() < 0.5:
                        # Small adjustments
                        delta = random.randint(-50, 50)  # Larger deltas
                        key_bytes[byte_pos] = max(0, min(255, old_byte + delta))
                    else:
                        # Pattern-based (reduced weight)
                        patterns = [0x01, 0x02, 0x04, 0x08, 0x10, 0x20, 0x40, 0x80, 0xFF,
                                  0x7F, 0x3F, 0x1F, 0x0F]  # More patterns
                        key_bytes[byte_pos] = random.choice(patterns)

            mutations.append(bytes(key_bytes))

            # Integer-level mutations in FULL active range
            for i in range(4):  # More mutations
                if random.random() < strength:
                    # Scale delta by current range - MUCH LARGER DELTAS
                    delta_range = max(1000, int(max_range * strength * 0.1))  # 10% of range
                    delta = random.randint(-delta_range, delta_range)
                    new_int = max(1, min(key_int + delta, max_range))
                    mutations.append(new_int.to_bytes(32, 'big'))

            # Bit flips across FULL active range
            if random.random() < strength:
                max_bit = min(255, active_bytes * 8 - 1)
                # Try multiple bit flips
                for _ in range(random.randint(1, 3)):
                    bit_pos = random.randint(0, max_bit)
                    new_int = key_int ^ (1 << bit_pos)
                    new_int = max(1, min(new_int, max_range))
                    mutations.append(new_int.to_bytes(32, 'big'))

            # Mathematical operations with LARGER factors
            if random.random() < strength * 0.8:  # Increased probability
                operations = [
                    lambda x: min(x * random.randint(2, 10), max_range),  # Larger multipliers
                    lambda x: max(1, x // random.randint(2, 10)),       # Larger divisors
                    lambda x: max(1, min(x + random.randint(1000, 100000), max_range)),  # Large additions
                    lambda x: max(1, x - random.randint(1000, 100000)),  # Large subtractions
                    lambda x: max(1, min(x ^ random.randint(1, max_range // 100), max_range)),  # XOR
                ]
                op = random.choice(operations)
                try:
                    new_int = op(key_int)
                    mutations.append(new_int.to_bytes(32, 'big'))
                except:
                    pass

            return random.choice(mutations) if mutations else key

        except Exception:
            return key

class SingleTargetAtomics:
    """Atomics for single target testing"""
    def __init__(self, config: SingleTargetConfig):
        self.config = config
        self.global_best_score = Value('i', 160, lock=True)
        self.global_improvements = Value('L', 0, lock=True)
        self.global_evaluations = Value('L', 0, lock=True)
        self.best_key_bytes = Array('B', 32, lock=True)
        self.mutation_strength = Value('f', config.MUTATION_STRENGTH, lock=True)
        self.last_improvement_round = Value('i', 0, lock=True)
        self.start_time = Value('d', 0.0, lock=True)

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
                    for i, byte_val in enumerate(new_key[:32]):
                        self.best_key_bytes[i] = byte_val
                return True
        return False

    def get_best_key(self) -> bytes:
        with self.best_key_bytes.get_lock():
            return bytes(self.best_key_bytes[:32])

    def atomic_get_all_stats(self) -> dict:
        with self.global_best_score.get_lock():
            best_score = self.global_best_score.value
        with self.global_improvements.get_lock():
            improvements = self.global_improvements.value
        with self.global_evaluations.get_lock():
            evaluations = self.global_evaluations.value
        with self.mutation_strength.get_lock():
            mutation_strength = self.mutation_strength.value

        return {
            'best_score': best_score,
            'improvements': improvements,
            'evaluations': evaluations,
            'mutation_strength': mutation_strength
        }

    def atomic_update_mutation_strength(self, multiplier: float) -> float:
        with self.mutation_strength.get_lock():
            old_value = self.mutation_strength.value
            new_value = old_value * multiplier
            new_value = max(self.config.MUTATION_MIN, min(self.config.MUTATION_MAX, new_value))
            self.mutation_strength.value = new_value
            return new_value

class CryptoOps:
    """Crypto operations"""
    def __init__(self):
        self.engine = CRYPTO_ENGINE

    def scalar_mult_secp256k1(self, private_key: bytes) -> bytes:
        if len(private_key) != 32:
            raise ValueError("Private key must be 32 bytes")

        try:
            if self.engine == 'coincurve':
                privkey = coincurve.PrivateKey(private_key)
                return privkey.public_key.format(compressed=True)
            else:
                priv_int = int.from_bytes(private_key, 'big')
                if priv_int == 0 or priv_int >= SECP256k1.order:
                    priv_int = priv_int % (SECP256k1.order - 1) + 1
                    private_key = priv_int.to_bytes(32, 'big')

                sk = SigningKey.from_string(private_key, curve=SECP256k1)
                vk = sk.verifying_key
                point = vk.pubkey.point

                x = point.x()
                y = point.y()
                prefix = 0x02 if (y % 2 == 0) else 0x03
                x_bytes = x.to_bytes(32, 'big')
                return bytes([prefix]) + x_bytes
        except Exception:
            return b'\x02' + b'\x00' * 32

    def hash160(self, data: bytes) -> bytes:
        sha256_hash = hashlib.sha256(data).digest()
        h = RIPEMD160.new()
        h.update(sha256_hash)
        return h.digest()

    def private_key_to_hash160(self, private_key: bytes) -> bytes:
        pubkey = self.scalar_mult_secp256k1(private_key)
        return self.hash160(pubkey)

def hamming_distance_160(h1: bytes, h2: bytes) -> int:
    if len(h1) != 20 or len(h2) != 20:
        return 160
    distance = 0
    for i in range(20):
        xor_byte = h1[i] ^ h2[i]
        distance += bin(xor_byte).count('1')
    return distance

def calculate_key_diversity_bits(key1: bytes, key2: bytes) -> float:
    if len(key1) != 32 or len(key2) != 32:
        return 0.0
    return float(sum(a != b for a, b in zip(key1, key2)))

def enhanced_fitness(hash160: bytes, target_hash: bytes) -> float:
    """Enhanced fitness with hex match weighting"""
    hd = hamming_distance_160(hash160, target_hash)
    hex_matches = sum(a == b for a, b in zip(hash160.hex(), target_hash.hex()))
    return hd - (hex_matches * 0.1)

class NeuralCoherenceManager:
    """Ensures FULL coherence and communication between all GA components"""
    
    def __init__(self):
        self.component_states = {
            'hex_manager': {},
            'feedback_system': {},
            'population': {},
            'elite': {},
            'atomics': {}
        }
        
        # Communication channels
        self.message_bus = deque(maxlen=1000)
        self.coherence_matrix = np.eye(5)  # 5 major components
        self.sync_counter = 0
        
        # THREAD SAFETY: Add lock for all shared state
        self.lock = threading.RLock()
        
    def broadcast_state_change(self, component: str, state_type: str, data: dict):
        """Broadcast state changes to all components - THREAD SAFE"""
        with self.lock:
            message = {
                'from': component,
                'type': state_type,
                'data': data.copy(),  # Copy to avoid mutation
                'timestamp': time.time(),
                'sync_id': self.sync_counter
            }
            self.message_bus.append(message)
            self.sync_counter += 1
            
            # Update coherence matrix
            self._update_coherence(component, state_type)
        
    def _update_coherence(self, component: str, state_type: str):
        """Track coherence between components - MUST BE CALLED WITH LOCK"""
        try:
            comp_idx = ['hex_manager', 'feedback_system', 'population', 'elite', 'atomics'].index(component)
            
            # Increase coherence with other components
            for i in range(5):
                if i != comp_idx:
                    self.coherence_matrix[comp_idx, i] += 0.01
                    self.coherence_matrix[i, comp_idx] += 0.01
            
            # Normalize
            self.coherence_matrix = np.clip(self.coherence_matrix, 0, 1)
        except ValueError:
            pass  # Invalid component name
    
    def get_coherent_action(self, component: str) -> dict:
        """Get coherent action based on all component states - THREAD SAFE"""
        with self.lock:
            recent_messages = list(self.message_bus)[-50:]
            
            # Aggregate insights from all components
            insights = {
                'should_expand_range': 0,
                'should_increase_temperature': 0,
                'focus_bytes': np.zeros(32),
                'suggested_patterns': [],
                'global_direction': np.zeros(32)
            }
            
            for msg in recent_messages:
                if msg['type'] == 'stagnation_detected':
                    insights['should_increase_temperature'] += 0.2
                elif msg['type'] == 'improvement_found':
                    insights['should_expand_range'] += msg['data'].get('improvement', 0) * 0.1
                elif msg['type'] == 'byte_importance_update':
                    insights['focus_bytes'] += msg['data'].get('importance', np.zeros(32))
                elif msg['type'] == 'pattern_discovered':
                    insights['suggested_patterns'].append(msg['data'].copy())
                elif msg['type'] == 'direction_update':
                    insights['global_direction'] += msg['data'].get('direction', np.zeros(32))
            
            # Normalize
            if np.sum(insights['focus_bytes']) > 0:
                insights['focus_bytes'] /= np.sum(insights['focus_bytes'])
            
            return insights

class FullFeedbackSystem:
    """Complete feedback system with FULL NEURAL tracking and COHERENT communication"""
    
    def __init__(self, config: SingleTargetConfig):
        # ... (previous init code) ...
        self.config = config
        
        # Byte-to-byte influence matrix (32x32)
        self.byte_covariance = np.eye(32) * 0.1
        
        # Byte-to-hash Jacobian (32 key bytes -> 20 hash bytes)
        self.byte_to_hash_jacobian = np.zeros((32, 20))
        
        # Hash-to-byte feedback (learned inverse mapping)
        self.hash_to_byte_feedback = np.zeros((20, 32))
        
        # BIT-LEVEL tracking (256 bits -> 160 bits)
        self.bit_jacobian = np.zeros((256, 160)) if config.TRACK_EVERY_EVAL else None
        
        # Second-order byte interactions
        self.byte_pair_effects = {}  # (byte_i, byte_j) -> effect_vector
        
        # COMPLETE evaluation history
        self.evaluation_history = deque(maxlen=config.PATTERN_MEMORY_SIZE)
        self.evaluation_count = 0
        
        # Population statistics
        self.population_feedback = {
            'byte_importance': np.ones(32),
            'byte_volatility': np.zeros(32),
            'interaction_strength': np.zeros((32, 32)),
            'successful_patterns': deque(maxlen=config.PATTERN_MEMORY_SIZE),
            'global_direction': np.zeros(32),
            'bit_importance': np.ones(256),  # NEW: bit-level importance
            'hash_byte_sensitivity': np.zeros((20, 32))  # NEW: which hash bytes are sensitive to which key bytes
        }
        
        # Multi-scale covariances with momentum
        self.scales = {
            'bit': np.eye(256) * 0.01,     # NEW: Full bit-level covariance
            'nibble': np.eye(64) * 0.05,   # 4-bit chunks
            'byte': np.eye(32) * 0.1,      # 8-bit chunks
            'word': np.eye(8) * 0.5,       # 32-bit chunks
            'jump': np.eye(32) * 2.0       # Large jumps
        }
        
        # Covariance momentum trackers
        self.covariance_momentum = {
            'byte': np.zeros((32, 32)),
            'bit': np.zeros((256, 256)) if config.TRACK_EVERY_EVAL else None
        }
        
        # Learning history
        self.learning_history = deque(maxlen=config.PATTERN_MEMORY_SIZE)
        self.temperature = config.INITIAL_TEMPERATURE
        self.stagnation_counter = 0
        
        # Neural network-like gradient accumulator
        self.gradient_accumulator = {
            'key_to_hash': np.zeros((32, 20)),
            'hash_to_key': np.zeros((20, 32)),
            'update_count': 0
        }
        
        # NEW: Coherence tracking
        self.coherence_manager = None  # Will be linked from hex_manager
        self.last_broadcast_time = 0
        
        # THREAD SAFETY: Add comprehensive locking
        self.lock = threading.RLock()  # Reentrant lock for nested calls
        self.jacobian_lock = threading.Lock()  # Separate lock for jacobian updates
        self.pattern_lock = threading.Lock()  # Separate lock for pattern storage
        
        print(f"🧠 FULL Neural Feedback System initialized")
        print(f"   Tracking EVERY evaluation: {config.TRACK_EVERY_EVAL}")
        print(f"   Pattern memory: {config.PATTERN_MEMORY_SIZE}")
        print(f"   Bit-level tracking: {'ENABLED' if config.TRACK_EVERY_EVAL else 'DISABLED'}")
        print(f"   Thread safety: ENABLED with multiple locks")
        
    def set_coherence_manager(self, coherence_manager):
        """Link to coherence manager for cross-component communication"""
        self.coherence_manager = coherence_manager
        
    def broadcast_insights(self):
        """Broadcast learned insights to all components"""
        if not self.coherence_manager or time.time() - self.last_broadcast_time < 1.0:
            return
            
        # Broadcast byte importance
        self.coherence_manager.broadcast_state_change(
            'feedback_system',
            'byte_importance_update',
            {'importance': self.population_feedback['byte_importance'].copy()}
        )
        
        # Broadcast temperature state
        if self.temperature > 2.0:
            self.coherence_manager.broadcast_state_change(
                'feedback_system',
                'high_temperature_warning',
                {'temperature': self.temperature, 'stagnation_count': self.stagnation_counter}
            )
        
        # Broadcast successful patterns
        if len(self.population_feedback['successful_patterns']) > 0:
            recent_pattern = list(self.population_feedback['successful_patterns'])[-1]
            self.coherence_manager.broadcast_state_change(
                'feedback_system',
                'pattern_discovered',
                recent_pattern
            )
        
        # Broadcast global direction
        if np.any(self.population_feedback['global_direction']):
            self.coherence_manager.broadcast_state_change(
                'feedback_system',
                'direction_update',
                {'direction': self.population_feedback['global_direction'].copy()}
            )
        
        self.last_broadcast_time = time.time()
    
    def coherent_process_generation(self, population: List[bytes], 
                                   scores: List[int], 
                                   hashes: List[bytes]) -> dict:
        """Process generation with FULL coherent communication"""
        # Standard processing
        feedback = self.process_generation_feedback(population, scores, hashes)
        
        # Broadcast insights to all components
        self.broadcast_insights()
        
        # Get coherent actions from all components
        if self.coherence_manager:
            coherent_insights = self.coherence_manager.get_coherent_action('feedback_system')
            feedback['coherent_insights'] = coherent_insights
        
        return feedback
    
    def track_evaluation(self, key: bytes, hash160: bytes, score: int, improved: bool):
        """Track EVERY SINGLE evaluation for learning - THREAD SAFE"""
        with self.lock:
            self.evaluation_count += 1
            
            # Store in history
            eval_data = {
                'key': key,
                'hash': hash160,
                'score': score,
                'improved': improved,
                'timestamp': time.time(),
                'temperature': self.temperature
            }
            self.evaluation_history.append(eval_data)
        
        # Update bit-level Jacobian if enabled (separate lock to avoid blocking)
        if self.config.TRACK_EVERY_EVAL and self.bit_jacobian is not None:
            with self.jacobian_lock:
                self._update_bit_jacobian(key, hash160)
        
        # Update byte-level statistics
        with self.lock:
            self._update_byte_statistics(key, hash160, score)
        
        # Learn from improvements
        if improved and len(self.evaluation_history) > 1:
            with self.lock:
                # Find what changed to cause improvement
                prev_eval = self.evaluation_history[-2]
                self._learn_from_improvement(prev_eval, eval_data)
        
        # Periodic Jacobian update
        if self.evaluation_count % self.config.JACOBIAN_UPDATE_FREQ == 0:
            # Use separate thread to avoid blocking
            threading.Thread(target=self._batch_update_jacobians, daemon=True).start()
    
    def _update_bit_jacobian(self, key: bytes, hash160: bytes):
        """Update bit-level input-output relationships"""
        # Convert to bit arrays
        key_bits = np.unpackbits(np.frombuffer(key, dtype=np.uint8))
        hash_bits = np.unpackbits(np.frombuffer(hash160, dtype=np.uint8))
        
        # Use recent history to estimate local gradient
        if len(self.evaluation_history) >= 10:
            recent_keys = [np.unpackbits(np.frombuffer(e['key'], dtype=np.uint8)) 
                          for e in list(self.evaluation_history)[-10:]]
            recent_hashes = [np.unpackbits(np.frombuffer(e['hash'], dtype=np.uint8)) 
                           for e in list(self.evaluation_history)[-10:]]
            
            # Calculate local sensitivity
            for i in range(len(recent_keys)):
                key_diff = key_bits - recent_keys[i]
                hash_diff = hash_bits - recent_hashes[i]
                
                if np.any(key_diff) and np.any(hash_diff):
                    # Update bit Jacobian
                    update = np.outer(key_diff, hash_diff) * self.config.BIT_LEARNING_RATE
                    self.bit_jacobian += update
                    
                    # Update bit importance
                    changed_bits = np.where(key_diff != 0)[0]
                    hash_changed_bits = np.where(hash_diff != 0)[0]
                    
                    impact = len(hash_changed_bits) / 160.0
                    for bit_idx in changed_bits:
                        self.population_feedback['bit_importance'][bit_idx] += impact * 0.01
    
    def _update_byte_statistics(self, key: bytes, hash160: bytes, score: int):
        """Update byte-level statistics from evaluation"""
        key_bytes = np.frombuffer(key, dtype=np.uint8)
        hash_bytes = np.frombuffer(hash160, dtype=np.uint8)
        
        # Update hash byte sensitivity
        for i in range(20):
            for j in range(32):
                # Estimate sensitivity using recent evaluations
                sensitivity = 0.0
                for eval_data in list(self.evaluation_history)[-20:]:
                    other_key = np.frombuffer(eval_data['key'], dtype=np.uint8)
                    other_hash = np.frombuffer(eval_data['hash'], dtype=np.uint8)
                    
                    if key_bytes[j] != other_key[j]:
                        # Convert to int to avoid overflow
                        hash_diff = abs(int(hash_bytes[i]) - int(other_hash[i]))
                        key_diff = abs(int(key_bytes[j]) - int(other_key[j]))
                        if key_diff > 0:
                            sensitivity += hash_diff / key_diff
                
                self.population_feedback['hash_byte_sensitivity'][i, j] += (
                    sensitivity * 0.001
                )
    
    def _learn_from_improvement(self, prev_eval: dict, curr_eval: dict):
        """Learn what caused an improvement - MUST BE CALLED WITH LOCK"""
        prev_key = np.frombuffer(prev_eval['key'], dtype=np.uint8)
        curr_key = np.frombuffer(curr_eval['key'], dtype=np.uint8)
        score_improvement = prev_eval['score'] - curr_eval['score']
        
        if score_improvement > 0:
            # Find what changed
            changed_positions = np.where(prev_key != curr_key)[0]
            
            # Store successful pattern with pattern lock
            if len(changed_positions) <= 10:
                pattern = {
                    'positions': changed_positions.tolist(),
                    'changes': (curr_key[changed_positions].astype(int) - prev_key[changed_positions].astype(int)).tolist(),
                    'improvement': score_improvement,
                    'from_score': prev_eval['score'],
                    'to_score': curr_eval['score']
                }
                with self.pattern_lock:
                    self.population_feedback['successful_patterns'].append(pattern)
            
            # Update byte importance
            for pos in changed_positions:
                self.population_feedback['byte_importance'][pos] += (
                    score_improvement * 0.01
                )
            
            # Update interaction matrix
            if len(changed_positions) >= 2:
                for i in range(len(changed_positions)):
                    for j in range(i+1, len(changed_positions)):
                        pos1, pos2 = changed_positions[i], changed_positions[j]
                        self.population_feedback['interaction_strength'][pos1, pos2] += (
                            score_improvement * 0.001
                        )
                        self.population_feedback['interaction_strength'][pos2, pos1] += (
                            score_improvement * 0.001
                        )
    
    def _batch_update_jacobians(self):
        """Batch update Jacobians using accumulated gradients - THREAD SAFE"""
        with self.lock:
            if len(self.evaluation_history) < 100:
                return
            
            # Copy data to work with (to minimize lock time)
            recent_evals = list(self.evaluation_history)[-500:]
        
        # Process data outside of lock
        keys_matrix = np.array([np.frombuffer(e['key'], dtype=np.uint8) 
                               for e in recent_evals])
        hashes_matrix = np.array([np.frombuffer(e['hash'], dtype=np.uint8) 
                                 for e in recent_evals])
        scores = np.array([e['score'] for e in recent_evals])
        
        # Weight by inverse score (better solutions get more weight)
        weights = 1.0 / (scores + 1.0)
        weights /= np.sum(weights)
        
        # Calculate weighted covariance
        key_mean = np.average(keys_matrix, axis=0, weights=weights)
        hash_mean = np.average(hashes_matrix, axis=0, weights=weights)
        
        # Prepare update
        gradient_update = np.zeros((32, 20))
        for i in range(len(recent_evals)):
            key_dev = keys_matrix[i] - key_mean
            hash_dev = hashes_matrix[i] - hash_mean
            
            update = weights[i] * np.outer(key_dev, hash_dev)
            gradient_update += update
        
        # Apply update with jacobian lock
        with self.jacobian_lock:
            self.gradient_accumulator['key_to_hash'] += gradient_update
            
            # Apply accumulated gradients with momentum
            self.byte_to_hash_jacobian = (
                0.9 * self.byte_to_hash_jacobian + 
                0.1 * self.gradient_accumulator['key_to_hash']
            )
            
            # Reset accumulator
            self.gradient_accumulator['key_to_hash'] *= 0.5  # Keep some momentum
            self.gradient_accumulator['update_count'] += 1
    
    def process_generation_feedback(self, population: List[bytes], 
                                  scores: List[int], 
                                  hashes: List[bytes]) -> dict:
        """Process entire generation to extract patterns and update all matrices - THREAD SAFE"""
        
        with self.lock:
            feedback_insights = {
                'byte_gradients': np.zeros(32),
                'suggested_mutations': [],
                'covariance_update': np.zeros((32, 32)),
                'temperature': self.temperature
            }
            
            # Sort by performance
            sorted_data = sorted(zip(scores, population, hashes), key=lambda x: x[0])
            elite_size = max(10, len(population) // 10)
            elite_data = sorted_data[:elite_size]
        
        # Process updates (can be done outside main lock)
        # 1. Learn byte importance from elite
        self._update_byte_importance(elite_data)
        
        # 2. Learn byte interactions from elite pairs
        self._learn_byte_interactions(elite_data)
        
        # 3. Update Jacobian matrices
        self._update_jacobians(sorted_data)
        
        # 4. Update covariance matrices
        self._update_covariances(elite_data)
        
        with self.lock:
            # 5. Generate mutation suggestions
            feedback_insights['suggested_mutations'] = self._generate_mutation_suggestions(elite_data)
            
            # 6. Calculate global search direction
            feedback_insights['global_direction'] = self._calculate_global_gradient(
                elite_data, sorted_data[-elite_size:]
            )
            
            # Update temperature based on progress
            self._update_temperature(sorted_data)
            feedback_insights['temperature'] = self.temperature
        
        return feedback_insights
    
    def _update_byte_importance(self, elite_data: List[Tuple]):
        """Learn which bytes are most important from elite"""
        byte_stats = np.zeros((32, 256))
        
        for score, key, _ in elite_data:
            key_bytes = np.frombuffer(key, dtype=np.uint8)
            for i, byte_val in enumerate(key_bytes):
                byte_stats[i, byte_val] += 1 / (score + 1)
        
        # Calculate entropy for each byte position
        for byte_pos in range(32):
            if np.sum(byte_stats[byte_pos]) > 0:
                probs = byte_stats[byte_pos] / np.sum(byte_stats[byte_pos])
                entropy = -np.sum(probs * np.log(probs + 1e-10))
                # Low entropy = high importance
                importance = 1.0 / (entropy + 0.1)
                self.population_feedback['byte_importance'][byte_pos] = (
                    0.9 * self.population_feedback['byte_importance'][byte_pos] + 
                    0.1 * importance
                )
    
    def _learn_byte_interactions(self, elite_data: List[Tuple]):
        """Learn which bytes work together"""
        for i in range(len(elite_data) - 1):
            key1 = np.frombuffer(elite_data[i][1], dtype=np.uint8)
            key2 = np.frombuffer(elite_data[i+1][1], dtype=np.uint8)
            score_diff = elite_data[i][0] - elite_data[i+1][0]
            
            if score_diff > 0:  # key2 is better
                changed_bytes = np.where(key1 != key2)[0]
                if len(changed_bytes) >= 2:
                    # Update interaction strength
                    for b1 in changed_bytes:
                        for b2 in changed_bytes:
                            if b1 != b2:
                                self.population_feedback['interaction_strength'][b1, b2] += (
                                    score_diff * 0.001
                                )
                    
                    # Store successful pattern
                    if len(changed_bytes) <= 8:
                        pattern = {
                            'positions': changed_bytes.tolist(),
                            'changes': (key2[changed_bytes].astype(int) - key1[changed_bytes].astype(int)).tolist(),
                            'improvement': score_diff
                        }
                        self.population_feedback['successful_patterns'].append(pattern)
    
    def _update_jacobians(self, sorted_data: List[Tuple]):
        """Update byte->hash and hash->byte mappings"""
        sample_pairs = min(100, len(sorted_data) // 2)
        
        for _ in range(sample_pairs):
            idx1, idx2 = random.sample(range(len(sorted_data)), 2)
            score1, key1, hash1 = sorted_data[idx1]
            score2, key2, hash2 = sorted_data[idx2]
            
            key_diff = np.frombuffer(key2, dtype=np.uint8).astype(float) - \
                      np.frombuffer(key1, dtype=np.uint8).astype(float)
            hash_diff = np.frombuffer(hash2, dtype=np.uint8).astype(float) - \
                       np.frombuffer(hash1, dtype=np.uint8).astype(float)
            
            if np.linalg.norm(key_diff) > 0 and np.linalg.norm(hash_diff) > 0:
                # Normalize
                key_diff /= np.linalg.norm(key_diff)
                hash_diff /= np.linalg.norm(hash_diff)
                
                # Update Jacobian
                self.byte_to_hash_jacobian += (
                    self.config.FEEDBACK_LEARNING_RATE * np.outer(key_diff, hash_diff)
                )
                
                # Update feedback matrix (only from improvements)
                if score2 < score1:
                    self.hash_to_byte_feedback += (
                        self.config.FEEDBACK_LEARNING_RATE * np.outer(hash_diff, key_diff)
                    )
    
    def _update_covariances(self, elite_data: List[Tuple]):
        """Update multi-scale covariance matrices"""
        if len(elite_data) < 2:
            return
            
        # Extract elite keys
        elite_keys = [np.frombuffer(data[1], dtype=np.uint8) for data in elite_data]
        
        # Calculate empirical covariance
        elite_matrix = np.array(elite_keys)
        if len(elite_matrix) > 1:
            empirical_cov = np.cov(elite_matrix.T)
            
            # Update byte covariance with momentum
            self.byte_covariance = (
                0.95 * self.byte_covariance + 
                0.05 * empirical_cov * self.config.COVARIANCE_LEARNING_RATE
            )
            
            # Ensure positive definiteness
            eigenvalues, eigenvectors = np.linalg.eigh(self.byte_covariance)
            eigenvalues = np.maximum(eigenvalues, 1e-6)
            self.byte_covariance = eigenvectors @ np.diag(eigenvalues) @ eigenvectors.T
    
    def _generate_mutation_suggestions(self, elite_data: List[Tuple]) -> List[dict]:
        """Generate specific mutation strategies"""
        suggestions = []
        
        # Find high-variance byte positions
        elite_keys = np.array([np.frombuffer(d[1], dtype=np.uint8) for d in elite_data])
        byte_variance = np.var(elite_keys, axis=0)
        high_var_positions = np.where(byte_variance > np.median(byte_variance))[0]
        
        suggestions.append({
            'type': 'focus_positions',
            'positions': high_var_positions.tolist(),
            'reason': 'high_variance_in_elite'
        })
        
        # Suggest correlated changes
        strong_interactions = np.where(
            self.population_feedback['interaction_strength'] > 
            np.percentile(self.population_feedback['interaction_strength'], 90)
        )
        if len(strong_interactions[0]) > 0:
            suggestions.append({
                'type': 'correlated_changes',
                'byte_pairs': list(zip(strong_interactions[0][:10], 
                                     strong_interactions[1][:10])),
                'reason': 'learned_interactions'
            })
        
        # Suggest pattern-based mutations
        if self.population_feedback['successful_patterns']:
            recent_patterns = list(self.population_feedback['successful_patterns'])[-10:]
            suggestions.append({
                'type': 'pattern_replay',
                'patterns': recent_patterns,
                'reason': 'historically_successful'
            })
        
        return suggestions
    
    def _calculate_global_gradient(self, elite_data: List[Tuple], 
                                  worst_data: List[Tuple]) -> np.ndarray:
        """Calculate direction from worst to best"""
        if not elite_data or not worst_data:
            return np.zeros(32)
            
        elite_center = np.mean([np.frombuffer(d[1], dtype=np.uint8) 
                               for d in elite_data], axis=0)
        worst_center = np.mean([np.frombuffer(d[1], dtype=np.uint8) 
                               for d in worst_data], axis=0)
        
        direction = elite_center - worst_center
        if np.linalg.norm(direction) > 0:
            direction /= np.linalg.norm(direction)
            
        return direction
    
    def _update_temperature(self, sorted_data: List[Tuple]):
        """Adjust temperature based on progress"""
        if len(sorted_data) < 10:
            return
            
        # Check if we're making progress
        best_scores = [d[0] for d in sorted_data[:10]]
        score_variance = np.var(best_scores)
        
        if score_variance < 0.1:  # Stagnating
            self.stagnation_counter += 1
            self.temperature = min(5.0, self.temperature * 1.1)
        else:
            self.stagnation_counter = 0
            self.temperature = max(0.5, self.temperature * 0.95)
    
    def adaptive_mutation_with_feedback(self, key: bytes, target_hash: bytes,
                                      feedback: dict, crypto_ops) -> bytes:
        """Advanced mutation using all feedback mechanisms - THREAD SAFE"""
        key_bytes = np.frombuffer(key, dtype=np.uint8).astype(float)
        
        # Get current hash and error
        current_hash = crypto_ops.private_key_to_hash160(key)
        hash_bytes = np.frombuffer(current_hash, dtype=np.uint8).astype(float)
        target_bytes = np.frombuffer(target_hash, dtype=np.uint8).astype(float)
        hash_error = target_bytes - hash_bytes
        
        # Choose mutation strategy based on temperature (thread-safe read)
        with self.lock:
            current_temp = self.temperature
        
        if current_temp > 2.0:
            return self._large_jump_mutation(key_bytes)
        elif current_temp > 1.0:
            return self._covariance_guided_mutation(key_bytes, hash_error)
        else:
            return self._precision_mutation(key_bytes, hash_error, feedback)
    
    def _large_jump_mutation(self, key_bytes: np.ndarray) -> bytes:
        """Large coordinated jump for escaping local optima"""
        # Use jump covariance
        jump_direction = np.random.multivariate_normal(
            mean=np.zeros(32),
            cov=self.scales['jump'] * self.temperature
        )
        
        # Apply large changes
        new_bytes = np.clip(
            key_bytes + jump_direction * 50,
            0, 255
        ).astype(np.uint8)
        
        # Ensure significant change
        num_changes = max(8, int(32 * self.temperature / 5))
        change_positions = np.random.choice(32, size=num_changes, replace=False)
        for pos in change_positions:
            new_bytes[pos] = np.random.randint(0, 256)
            
        return new_bytes.tobytes()
    
    def _covariance_guided_mutation(self, key_bytes: np.ndarray, 
                                   hash_error: np.ndarray) -> bytes:
        """Medium-scale mutation using learned covariance"""
        # Use feedback to estimate required change
        suggested_change = self.hash_to_byte_feedback.T @ hash_error
        
        # Apply byte importance weighting
        suggested_change *= self.population_feedback['byte_importance']
        
        # Add correlated noise
        correlated_noise = np.random.multivariate_normal(
            mean=np.zeros(32),
            cov=self.byte_covariance * self.temperature
        )
        
        # Combine signals
        total_change = 0.6 * suggested_change + 0.4 * correlated_noise
        
        # Apply changes
        new_bytes = np.clip(
            key_bytes + total_change * 10,
            0, 255
        ).astype(np.uint8)
        
        return new_bytes.tobytes()
    
    def _precision_mutation(self, key_bytes: np.ndarray, hash_error: np.ndarray,
                           feedback: dict) -> bytes:
        """ULTRA-PRECISE mutation using ALL neural feedback information"""
        # Use ALL available neural information
        suggested_change = self.hash_to_byte_feedback.T @ hash_error
        byte_importance = self.population_feedback['byte_importance']
        bit_importance = self.population_feedback['bit_importance']
        
        # Apply interaction matrix
        interaction_effect = self.population_feedback['interaction_strength'] @ suggested_change
        
        # Use hash byte sensitivity for targeted changes
        sensitivity_guidance = np.zeros(32)
        for i in range(20):
            if abs(hash_error[i]) > 5:  # Focus on bytes with large errors
                sensitivity_guidance += (
                    self.population_feedback['hash_byte_sensitivity'][i] * hash_error[i]
                )
        
        # Global direction from population
        global_dir = feedback.get('global_direction', np.zeros(32))
        
        # BIT-LEVEL precision if available
        if self.bit_jacobian is not None and self.config.TRACK_EVERY_EVAL:
            # Convert to bit space
            key_bits = np.unpackbits(key_bytes.astype(np.uint8))
            hash_error_bits = np.unpackbits(hash_error.astype(np.uint8)[:20])
            
            # Use bit Jacobian for ultra-precise guidance
            bit_changes = self.bit_jacobian.T @ hash_error_bits
            bit_changes *= bit_importance
            
            # Apply bit changes with threshold
            bit_flips = np.abs(bit_changes) > np.percentile(np.abs(bit_changes), 70)
            key_bits[bit_flips] = 1 - key_bits[bit_flips]
            
            # Convert back to bytes
            new_bytes = np.packbits(key_bits)
        else:
            # Byte-level precision
            total_change = (
                0.4 * suggested_change * byte_importance +
                0.2 * interaction_effect +
                0.2 * sensitivity_guidance +
                0.1 * global_dir +
                0.1 * np.random.randn(32) * 0.1
            )
            
            # Apply small, precise changes
            new_bytes = np.clip(
                key_bytes + total_change * 2,
                0, 255
            ).astype(np.uint8)
        
        # Apply learned patterns with high probability
        if random.random() < 0.5 and self.population_feedback['successful_patterns']:
            # Get patterns that worked at similar scores
            current_score = feedback.get('current_score', 160)
            relevant_patterns = [
                p for p in self.population_feedback['successful_patterns']
                if abs(p.get('from_score', 160) - current_score) < 5
            ]
            
            if relevant_patterns:
                pattern = random.choice(relevant_patterns[-20:])
                for i, pos in enumerate(pattern['positions']):
                    if pos < 32 and i < len(pattern['changes']):
                        new_bytes[pos] = np.clip(
                            new_bytes[pos] + pattern['changes'][i],
                            0, 255
                        )
        
        return new_bytes.tobytes()

class EnhancedAdaptiveHexManager(AdaptiveHexManager):
    """Enhanced hex manager with FULL coherence integration"""
    
    def __init__(self, config: SingleTargetConfig):
        super().__init__(config)
        self.feedback_system = FullFeedbackSystem(config) if config.ENABLE_FEEDBACK_SYSTEM else None
        self.generation_history = deque(maxlen=10)
        self.mutation_strategies = {
            'standard': 0,
            'feedback': 0,
            'covariance': 0,
            'pattern': 0
        }
        
        # NEW: Coherence manager
        self.coherence_manager = NeuralCoherenceManager()
        
        # Component state for coherence
        self.component_state = {
            'active_bytes': self.current_active_bytes,
            'position_weights': self.position_weights.copy(),
            'temperature': 1.0,
            'stagnation_level': 0
        }
        
        # THREAD SAFETY: Add lock for mutation strategy counters
        self.strategy_lock = threading.Lock()
    
    def update_and_broadcast_state(self, state_type: str, data: dict):
        """Update internal state and broadcast to all components"""
        # Update local state
        self.component_state.update(data)
        
        # Broadcast to coherence manager
        self.coherence_manager.broadcast_state_change(
            'hex_manager', state_type, data
        )
        
        # Get coherent action based on all components
        coherent_action = self.coherence_manager.get_coherent_action('hex_manager')
        
        # Apply coherent adjustments
        if coherent_action['should_expand_range'] > 0.5 and self.current_active_bytes < 32:
            self.current_active_bytes += 1
            print(f"    🔄 COHERENT: Expanding range to {self.current_active_bytes} bytes")
        
        if coherent_action['should_increase_temperature'] > 0.5:
            if self.feedback_system:
                self.feedback_system.temperature *= 1.1
                print(f"    🔄 COHERENT: Increasing temperature to {self.feedback_system.temperature:.2f}")
    
    def coherent_mutation(self, key: bytes, strength: float) -> bytes:
        """Mutation that considers ALL component states coherently"""
        # Get coherent insights
        insights = self.coherence_manager.get_coherent_action('hex_manager')
        
        # Combine all mutation strategies coherently
        mutations = []
        
        # 1. Position-weighted mutation (from hex manager)
        pos_mutation = self._position_weighted_mutation(key, strength, insights['focus_bytes'])
        mutations.append(('position', pos_mutation))
        
        # 2. Covariance mutation (from feedback system)
        if self.feedback_system:
            cov_mutation = self._covariance_mutation(key, strength)
            mutations.append(('covariance', cov_mutation))
        
        # 3. Pattern mutation (from successful patterns)
        if insights['suggested_patterns']:
            pattern_mutation = self._apply_pattern(key, insights['suggested_patterns'][-1])
            mutations.append(('pattern', pattern_mutation))
        
        # 4. Direction mutation (from population gradient)
        if np.any(insights['global_direction']):
            dir_mutation = self._directional_mutation(key, insights['global_direction'], strength)
            mutations.append(('direction', dir_mutation))
        
        # Choose mutation based on coherence matrix
        if self.coherence_manager.coherence_matrix.max() > 0.8:
            # High coherence - combine multiple strategies
            combined = bytearray(key)
            for strategy, mutant in mutations:
                mutant_bytes = np.frombuffer(mutant, dtype=np.uint8)
                combined_bytes = np.frombuffer(combined, dtype=np.uint8)
                # Weighted average based on coherence
                weight = 1.0 / len(mutations)
                combined = np.clip(
                    combined_bytes * (1 - weight) + mutant_bytes * weight,
                    0, 255
                ).astype(np.uint8).tobytes()
            return combined
        else:
            # Low coherence - choose best single strategy
            return random.choice(mutations)[1] if mutations else key
    
    def _position_weighted_mutation(self, key: bytes, strength: float, 
                                   focus_bytes: np.ndarray) -> bytes:
        """Position-weighted mutation with coherent focus"""
        key_bytes = bytearray(key)
        
        # Combine position weights with coherent focus
        combined_weights = self.position_weights * 0.6 + focus_bytes * 0.4
        
        for byte_pos in range(min(self.current_active_bytes, 32)):
            if random.random() < strength * combined_weights[byte_pos]:
                key_bytes[byte_pos] = random.randint(0, 255)
        
        return bytes(key_bytes)
    
    def _directional_mutation(self, key: bytes, direction: np.ndarray, 
                            strength: float) -> bytes:
        """Mutation following global direction"""
        key_bytes = np.frombuffer(key, dtype=np.uint8).astype(float)
        
        # Apply direction with noise
        change = direction * strength * 10 + np.random.randn(32) * strength
        
        new_bytes = np.clip(key_bytes + change, 0, 255).astype(np.uint8)
        return new_bytes.tobytes()
    
    def _apply_pattern(self, key: bytes, pattern: dict) -> bytes:
        """Apply a successful pattern"""
        key_bytes = bytearray(key)
        
        for i, pos in enumerate(pattern.get('positions', [])):
            if pos < 32 and i < len(pattern.get('changes', [])):
                key_bytes[pos] = np.clip(
                    key_bytes[pos] + pattern['changes'][i],
                    0, 255
                )
        
        return bytes(key_bytes)
    
    def adaptive_mutate_key_with_feedback(self, key: bytes, strength: float, 
                                        population_data: dict = None) -> bytes:
        """Enhanced mutation using feedback system with FULL coherence - THREAD SAFE"""
        if not self.feedback_system or not population_data:
            return self.adaptive_mutate_key(key, strength)
        
        # Update coherence state (thread-safe)
        self.update_and_broadcast_state(
            'mutation_request',
            {'strength': strength, 'current_bytes': self.current_active_bytes}
        )
        
        # Choose mutation strategy COHERENTLY
        strategy_roll = random.random()
        
        # Adjust strategy probabilities based on coherence
        coherence_level = self.coherence_manager.coherence_matrix.mean()
        
        # Thread-safe strategy counter updates
        if coherence_level > 0.7:
            # High coherence - use advanced strategies more
            if strategy_roll < 0.15:
                with self.strategy_lock:
                    self.mutation_strategies['standard'] += 1
                return self.adaptive_mutate_key(key, strength)
            elif strategy_roll < 0.35:
                with self.strategy_lock:
                    self.mutation_strategies['feedback'] += 1
                return self.feedback_system.adaptive_mutation_with_feedback(
                    key, population_data['target_hash'],
                    population_data['feedback'], population_data['crypto_ops']
                )
            elif strategy_roll < 0.60:
                with self.strategy_lock:
                    self.mutation_strategies['covariance'] += 1
                return self._covariance_mutation(key, strength)
            elif strategy_roll < 0.85:
                with self.strategy_lock:
                    self.mutation_strategies['pattern'] += 1
                return self._pattern_mutation(key, strength)
            else:
                # NEW: Coherent mutation
                return self.coherent_mutation(key, strength)
        else:
            # Low coherence - use standard strategies
            if strategy_roll < 0.4:
                with self.strategy_lock:
                    self.mutation_strategies['standard'] += 1
                return self.adaptive_mutate_key(key, strength)
            elif strategy_roll < 0.7:
                with self.strategy_lock:
                    self.mutation_strategies['feedback'] += 1
                return self.feedback_system.adaptive_mutation_with_feedback(
                    key, population_data['target_hash'],
                    population_data['feedback'], population_data['crypto_ops']
                )
            else:
                with self.strategy_lock:
                    self.mutation_strategies['covariance'] += 1
                return self._covariance_mutation(key, strength)
    
    def _covariance_mutation(self, key: bytes, strength: float) -> bytes:
        """Mutation using learned covariance"""
        if not self.feedback_system:
            return self.adaptive_mutate_key(key, strength)
            
        key_bytes = np.frombuffer(key, dtype=np.uint8)
        
        # Sample from learned covariance
        noise = np.random.multivariate_normal(
            mean=np.zeros(32),
            cov=self.feedback_system.byte_covariance * strength
        )
        
        # Apply changes
        new_bytes = np.clip(
            key_bytes + noise * 10,
            0, 255
        ).astype(np.uint8)
        
        return new_bytes.tobytes()
    
    def _pattern_mutation(self, key: bytes, strength: float) -> bytes:
        """Apply successful patterns"""
        if not self.feedback_system or \
           not self.feedback_system.population_feedback['successful_patterns']:
            return self.adaptive_mutate_key(key, strength)
        
        key_bytes = bytearray(key)
        
        # Apply recent successful pattern
        pattern = random.choice(
            list(self.feedback_system.population_feedback['successful_patterns'])[-20:]
        )
        
        for i, pos in enumerate(pattern['positions']):
            if pos < 32 and i < len(pattern['changes']):
                if random.random() < strength:
                    key_bytes[pos] = np.clip(
                        key_bytes[pos] + pattern['changes'][i],
                        0, 255
                    )
        
        return bytes(key_bytes)
    
    def process_generation_feedback(self, population: List[bytes], 
                                  scores: List[int], 
                                  hashes: List[bytes]) -> dict:
        """Process generation and update all learning systems"""
        if not self.feedback_system:
            return {}
            
        # Let feedback system process the generation
        feedback = self.feedback_system.process_generation_feedback(
            population, scores, hashes
        )
        
        # Update our position weights based on feedback
        if 'global_direction' in feedback:
            direction = feedback['global_direction'][:32]
            self.position_weights *= (1 + direction * 0.05)
            self.position_weights = np.clip(
                self.position_weights,
                self.config.MIN_POSITION_WEIGHT,
                self.config.MAX_POSITION_WEIGHT
            )
        
        # Store generation for history
        self.generation_history.append({
            'best_score': min(scores) if scores else 160,
            'mean_score': np.mean(scores) if scores else 160,
            'timestamp': time.time()
        })
        
        return feedback

class SingleTargetEngine:
    """Single target adaptive hex-aware GA engine"""

    def __init__(self, config: SingleTargetConfig):
        self.config = config
        self.crypto = CryptoOps()
        self.hex_manager = AdaptiveHexManager(config)
        self.atomics = SingleTargetAtomics(config)

        # Population storage
        self.population = []
        self.scores = []
        self.elite_keys = []
        self.elite_scores = []

        self.target_hash = None

        print(f"🚀 Single Target Adaptive Hex Engine initialized")
        print(f"🚀 Population: {self.config.K_POOL}, Elite: {self.config.ELITE_SIZE}")
        print(f"🧠 Max rounds: {self.config.MAX_ROUNDS}")

    def score_key(self, private_key: bytes) -> int:
        try:
            self.atomics.atomic_increment_evals(1)
            hash160 = self.crypto.private_key_to_hash160(private_key)
            distance = enhanced_fitness(hash160, self.target_hash)
            distance_int = int(round(distance))
            improved = self.atomics.try_update_global_best(distance_int, private_key)

            if improved:
                key_int = int.from_bytes(private_key, 'big')
                print(f"      🎯 NEW GLOBAL BEST: {distance_int} bits (key: 0x{key_int:X})")

            return distance_int
        except Exception:
            return 160

    def evolve_individual(self, base_key: bytes) -> List[bytes]:
        """Generate candidates using adaptive hex approach"""
        candidates = []
        current_strength = self.atomics.atomic_get_all_stats()['mutation_strength']

        # Multiple adaptive mutations with varying strength
        for i in range(5):
            try:
                varying_strength = current_strength * (0.4 + i * 0.2)
                mutated = self.hex_manager.adaptive_mutate_key(base_key, varying_strength)
                candidates.append(mutated)
            except Exception:
                continue

        # Elite crossover with position awareness
        if len(self.elite_keys) >= 2:
            try:
                parent1, parent2 = random.sample(self.elite_keys, 2)
                child = bytearray(32)
                active_bytes = self.hex_manager.current_active_bytes

                for byte_pos in range(active_bytes):
                    weight = self.hex_manager.position_weights[byte_pos]
                    # Higher weight positions more likely to be inherited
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
        """Update elite pool - no diversity constraints but reject duplicate keys"""
        if not self.population:
            return

        # Get all individuals with valid scores
        scored_individuals = list(zip(self.scores, self.population))
        scored_individuals.sort(key=lambda x: x[0])

        selected_elite = []
        used_keys = set()  # Track used keys to prevent duplicates

        for score, key in scored_individuals:
            if score >= 160:
                continue

            # Reject duplicate keys but allow same scores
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
        """Inject fresh adaptive diversity"""
        if not self.population:
            return

        num_to_replace = max(1, int(len(self.population) * self.config.DIVERSITY_INJECTION_RATE))

        # Replace worst performers with fresh adaptive keys
        scored_individuals = list(zip(self.scores, range(len(self.population))))
        scored_individuals.sort(key=lambda x: x[0], reverse=True)  # Worst first

        fresh_count = 0
        for score, idx in scored_individuals[:num_to_replace]:
            try:
                fresh_key = self.hex_manager.generate_adaptive_key()
                fresh_score = self.score_key(fresh_key)

                self.population[idx] = fresh_key
                self.scores[idx] = fresh_score
                fresh_count += 1
            except Exception:
                continue

        if self.config.DETAILED_LOGGING:
            print(f"    💉 Injected {fresh_count} fresh adaptive keys")

    def run_optimization(self, target_hash_hex: str) -> dict:
        """Run adaptive hex GA optimization against target"""

        # Parse target
        try:
            self.target_hash = bytes.fromhex(target_hash_hex.replace('0x', ''))
            if len(self.target_hash) != 20:
                raise ValueError(f"Target hash must be 40 hex characters (20 bytes)")
        except Exception as e:
            return {'error': f"Invalid target hash: {e}"}

        print(f"\n🎯 TARGET: {target_hash_hex}")
        print(f"🚀 Starting adaptive hex optimization...")

        with self.atomics.start_time.get_lock():
            self.atomics.start_time.value = time.time()

        # Initialize population with adaptive hex generation
        print(f"🧬 Initializing population of {self.config.K_POOL}...")
        for i in range(self.config.K_POOL):
            try:
                key = self.hex_manager.generate_adaptive_key()
                score = self.score_key(key)
                self.population.append(key)
                self.scores.append(score)

                # Show first few keys
                if i < 5:
                    key_int = int.from_bytes(key, 'big')
                    print(f"  Key {i}: 0x{key_int:X} → score={score}")

            except Exception:
                continue

        # Show initial hex manager stats
        hex_stats = self.hex_manager.get_detailed_stats()
        print(f"🧠 Initial adaptive state:")
        print(f"   Active bytes: {hex_stats['current_active_bytes']}")
        print(f"   Max value: {hex_stats['max_value']}")
        print(f"   Active positions: {hex_stats['active_positions']}")

        self.update_elite_pool()
        initial_stats = self.atomics.atomic_get_all_stats()
        print(f"🎯 Initial best: {initial_stats['best_score']} bits")
        print(f"📊 Initial elite mean: {statistics.mean(self.elite_scores) if self.elite_scores else 160:.1f} bits")

        # Main optimization loop
        for round_num in range(self.config.MAX_ROUNDS):
            try:
                round_start_stats = self.atomics.atomic_get_all_stats()
                round_start_time = time.time()

                print(f"\n🔄 Round {round_num + 1}/{self.config.MAX_ROUNDS}")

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
                                    improvement = (best_score - score) / 160.0
                                    # Learn from successful mutations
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

                # Update elite pool and analyze ranges
                self.update_elite_pool()
                self.hex_manager.analyze_population_ranges(self.population, self.scores)

                # Adaptive range adjustment
                self.hex_manager.adapt_active_range(round_num, self.elite_scores)

                # Apply global weight decay every round to prevent lock-in
                self.hex_manager.apply_global_weight_decay()

                # Round statistics
                round_end_stats = self.atomics.atomic_get_all_stats()
                round_time = time.time() - round_start_time

                improved = round_end_stats['best_score'] < round_start_stats['best_score']
                if improved:
                    self.atomics.atomic_update_mutation_strength(self.config.MUTATION_DECAY)
                elif round_num % 5 == 0:
                    self.atomics.atomic_update_mutation_strength(self.config.MUTATION_INCREASE)

                # Show round results
                elite_mean = statistics.mean(self.elite_scores) if self.elite_scores else 160
                print(f"   Best: {round_end_stats['best_score']} bits (global)")
                print(f"   Elite: {elite_mean:.1f} bits avg ({len(self.elite_scores)} individuals)")
                print(f"   Learning events: {learning_events}")
                print(f"   Round time: {round_time:.1f}s")

                # Show adaptive hex stats every few rounds
                if round_num % 5 == 0 or improved:
                    hex_stats = self.hex_manager.get_detailed_stats()
                    print(f"   🧠 Adaptive state: {hex_stats['current_active_bytes']} bytes, "
                          f"{hex_stats['active_positions']} active positions")

                    if hex_stats['top_positions']:
                        print("   🧠 Top positions:", end="")
                        for pos_info in hex_stats['top_positions'][:3]:
                            print(f" pos{pos_info['position']}({pos_info['weight']:.2f})", end="")
                        print()

                # Show elite analysis every 10 rounds
                if round_num % 10 == 0:
                    print(f"\n🔬 ELITE ANALYSIS - Round {round_num}")
                    if self.elite_keys:
                        elite_data = []
                        for i, key in enumerate(self.elite_keys[:20]):
                            key_int = int.from_bytes(key, 'big')
                            try:
                                hash160 = self.crypto.private_key_to_hash160(key)
                                hamming_dist = hamming_distance_160(hash160, self.target_hash)
                                elite_data.append((i+1, key_int, hamming_dist))
                            except:
                                elite_data.append((i+1, key_int, 160))

                        print(f"   Top 20 Elite Keys:")
                        for rank, key_int, hamming_dist in elite_data[:10]:  # Show top 10
                            print(f"     #{rank}: 0x{key_int:X} (hamming: {hamming_dist} bits)")

                        key_sizes = [key_int.bit_length() for _, key_int, _ in elite_data]
                        hamming_scores = [hamming_dist for _, _, hamming_dist in elite_data]
                        print(f"   Key sizes (bits): min={min(key_sizes)}, max={max(key_sizes)}, avg={statistics.mean(key_sizes):.1f}")
                        print(f"   Hamming scores: min={min(hamming_scores)}, max={max(hamming_scores)}, avg={statistics.mean(hamming_scores):.1f}")

                # Diversity injection on stagnation
                if round_num % 8 == 0:
                    self.inject_diversity()

                # Heavy weight reset if locked in (no improvements for many rounds)
                if round_num % 20 == 0 and round_end_stats['best_score'] == round_start_stats['best_score']:
                    print(f"    🔄 Weight reset - no improvement for 20 rounds")
                    self.hex_manager.reset_position_weights()

                # Early termination for excellent results
                if round_end_stats['best_score'] <= 30:
                    print(f"\n🎉 EXCELLENT RESULT! Terminating early at round {round_num + 1}")
                    break

            except Exception as e:
                print(f"   ❌ Round {round_num + 1} error: {e}")
                continue

        # Collect final results
        try:
            with self.atomics.start_time.get_lock():
                total_time = time.time() - self.atomics.start_time.value

            final_stats = self.atomics.atomic_get_all_stats()
            final_hex_stats = self.hex_manager.get_detailed_stats()
            best_key = self.atomics.get_best_key()
            best_key_int = int.from_bytes(best_key, 'big')

            return {
                'target_hash': target_hash_hex,
                'best_score': final_stats['best_score'],
                'best_key_hex': best_key.hex(),
                'best_key_int': f"0x{best_key_int:X}",
                'total_evaluations': final_stats['evaluations'],
                'improvements': final_stats['improvements'],
                'total_time': total_time,
                'elite_mean': statistics.mean(self.elite_scores) if self.elite_scores else 160,
                'elite_count': len(self.elite_scores),
                'final_hex_stats': final_hex_stats,
                'rounds_completed': min(round_num + 1, self.config.MAX_ROUNDS),
                'evals_per_second': final_stats['evaluations'] / total_time if total_time > 0 else 0
            }
        except Exception as e:
            return {'error': str(e)}

class EnhancedSingleTargetEngine(SingleTargetEngine):
    """Enhanced engine with FULL feedback and coherence integration"""
    
    def __init__(self, config: SingleTargetConfig):
        super().__init__(config)
        # Replace hex manager with enhanced version
        self.hex_manager = EnhancedAdaptiveHexManager(config)
        self.population_data = {
            'target_hash': None,
            'feedback': {},
            'crypto_ops': self.crypto
        }
        
        # Link coherence managers
        if self.hex_manager.feedback_system:
            self.hex_manager.feedback_system.set_coherence_manager(
                self.hex_manager.coherence_manager
            )
        
        # Component communication tracking
        self.communication_stats = {
            'coherence_updates': 0,
            'broadcasts_sent': 0,
            'coherent_mutations': 0
        }
    
    def score_key(self, private_key: bytes) -> int:
        """Score key and track EVERYTHING for neural feedback"""
        try:
            self.atomics.atomic_increment_evals(1)
            hash160 = self.crypto.private_key_to_hash160(private_key)
            distance = enhanced_fitness(hash160, self.target_hash)
            distance_int = int(round(distance))
            improved = self.atomics.try_update_global_best(distance_int, private_key)

            if improved:
                key_int = int.from_bytes(private_key, 'big')
                print(f"      🎯 NEW GLOBAL BEST: {distance_int} bits (key: 0x{key_int:X})")

            # NEURAL FEEDBACK: Track EVERY evaluation
            if self.hex_manager.feedback_system and self.config.TRACK_EVERY_EVAL:
                self.hex_manager.feedback_system.track_evaluation(
                    private_key, hash160, distance_int, improved
                )

            return distance_int
        except Exception:
            return 160
    
    def evolve_individual(self, base_key: bytes) -> List[bytes]:
        """Enhanced evolution with feedback-guided mutations"""
        candidates = []
        current_strength = self.atomics.atomic_get_all_stats()['mutation_strength']
        
        # Update population data for mutations
        self.population_data['target_hash'] = self.target_hash
        
        # Standard mutations (reduced from 5 to 3)
        for i in range(3):
            try:
                varying_strength = current_strength * (0.4 + i * 0.3)
                mutated = self.hex_manager.adaptive_mutate_key_with_feedback(
                    base_key, varying_strength, self.population_data
                )
                candidates.append(mutated)
            except Exception:
                continue
        
        # Feedback-guided mutations (new)
        if self.hex_manager.feedback_system and len(self.population) > 100:
            for _ in range(2):
                try:
                    feedback_mutant = self.hex_manager.feedback_system.adaptive_mutation_with_feedback(
                        base_key,
                        self.target_hash,
                        self.population_data['feedback'],
                        self.crypto
                    )
                    candidates.append(feedback_mutant)
                except Exception:
                    continue
        
        # Elite crossover with feedback awareness
        if len(self.elite_keys) >= 2:
            try:
                parent1, parent2 = random.sample(self.elite_keys, 2)
                child = self._feedback_aware_crossover(parent1, parent2, base_key)
                candidates.append(child)
            except Exception:
                pass
        
        # Fresh adaptive generation
        try:
            fresh_key = self.hex_manager.generate_adaptive_key()
            candidates.append(fresh_key)
        except Exception:
            pass
        
        return candidates if candidates else [base_key]
    
    def _feedback_aware_crossover(self, parent1: bytes, parent2: bytes, 
                                 base_key: bytes) -> bytes:
        """Crossover that uses learned byte interactions"""
        child = bytearray(32)
        active_bytes = self.hex_manager.current_active_bytes
        
        if self.hex_manager.feedback_system:
            interaction_matrix = self.hex_manager.feedback_system.population_feedback['interaction_strength']
            byte_importance = self.hex_manager.feedback_system.population_feedback['byte_importance']
        else:
            interaction_matrix = None
            byte_importance = None
        
        for byte_pos in range(active_bytes):
            # Use importance and interaction information
            if byte_importance is not None:
                importance = byte_importance[byte_pos]
            else:
                importance = self.hex_manager.position_weights[byte_pos]
            
            # Higher importance = more likely to inherit from better parent
            if random.random() < importance:
                # Check interactions
                if interaction_matrix is not None and byte_pos > 0:
                    # If strongly interacts with previous byte, inherit from same parent
                    prev_parent = 1 if child[byte_pos-1] == parent1[byte_pos-1] else 2
                    interaction_strength = interaction_matrix[byte_pos-1, byte_pos]
                    
                    if random.random() < interaction_strength:
                        child[byte_pos] = parent1[byte_pos] if prev_parent == 1 else parent2[byte_pos]
                    else:
                        child[byte_pos] = parent1[byte_pos] if random.random() < 0.5 else parent2[byte_pos]
                else:
                    child[byte_pos] = parent1[byte_pos] if random.random() < 0.5 else parent2[byte_pos]
            else:
                child[byte_pos] = base_key[byte_pos]
        
        return bytes(child)
    
    def _process_round_feedback(self, round_num: int):
        """Process feedback after each round with FULL COHERENCE"""
        if not self.hex_manager.feedback_system or len(self.population) == 0:
            return
        
        # Collect hashes for current population
        hashes = []
        for key in self.population:
            try:
                hash160 = self.crypto.private_key_to_hash160(key)
                hashes.append(hash160)
            except:
                hashes.append(b'\x00' * 20)
        
        # Process generation feedback WITH COHERENCE
        if hasattr(self.hex_manager.feedback_system, 'coherent_process_generation'):
            feedback = self.hex_manager.feedback_system.coherent_process_generation(
                self.population, self.scores, hashes
            )
        else:
            feedback = self.hex_manager.process_generation_feedback(
                self.population, self.scores, hashes
            )
        
        # Update population data
        self.population_data['feedback'] = feedback
        
        # Broadcast round completion to all components
        self.hex_manager.coherence_manager.broadcast_state_change(
            'engine',
            'round_complete',
            {
                'round': round_num,
                'best_score': min(self.scores) if self.scores else 160,
                'mean_score': np.mean(self.scores) if self.scores else 160,
                'improvements': self.atomics.atomic_get_all_stats()['improvements']
            }
        )
        
        # Update communication stats
        self.communication_stats['coherence_updates'] += 1
        self.communication_stats['broadcasts_sent'] += len(
            self.hex_manager.coherence_manager.message_bus
        )
        
        # Log coherent feedback insights
        if self.config.DETAILED_LOGGING and round_num % 5 == 0:
            print(f"   🔄 Coherent feedback insights:")
            print(f"      Temperature: {feedback.get('temperature', 0):.2f}")
            print(f"      Suggested mutations: {len(feedback.get('suggested_mutations', []))}")
            
            # Show coherence level
            coherence_level = self.hex_manager.coherence_manager.coherence_matrix.mean()
            print(f"      System coherence: {coherence_level:.2%}")
            print(f"      Messages exchanged: {self.communication_stats['broadcasts_sent']}")
            
            # Show component synchronization
            if hasattr(feedback, 'coherent_insights'):
                insights = feedback.get('coherent_insights', {})
                if insights.get('should_expand_range', 0) > 0.5:
                    print(f"      📡 COHERENT: System suggests range expansion")
                if insights.get('should_increase_temperature', 0) > 0.5:
                    print(f"      📡 COHERENT: System suggests temperature increase")
            
            # Show top important bytes from ALL components
            if self.hex_manager.feedback_system:
                importance = self.hex_manager.feedback_system.population_feedback['byte_importance']
                top_bytes = np.argsort(importance)[-5:][::-1]
                print(f"      Most important bytes (coherent): {top_bytes.tolist()}")
    
    def run_optimization(self, target_hash_hex: str) -> dict:
        """Enhanced optimization with feedback system"""
        # Initialize target
        try:
            self.target_hash = bytes.fromhex(target_hash_hex.replace('0x', ''))
            if len(self.target_hash) != 20:
                raise ValueError(f"Target hash must be 40 hex characters (20 bytes)")
        except Exception as e:
            return {'error': f"Invalid target hash: {e}"}

        print(f"\n🎯 TARGET: {target_hash_hex}")
        print(f"🚀 Starting enhanced adaptive hex optimization with FULL feedback...")
        print(f"🧠 Neural tracking: {'ENABLED' if self.config.TRACK_EVERY_EVAL else 'DISABLED'}")
        print(f"🔄 Coherence system: ACTIVE")

        with self.atomics.start_time.get_lock():
            self.atomics.start_time.value = time.time()

        # Initialize population
        print(f"🧬 Initializing population of {self.config.K_POOL}...")
        for i in range(self.config.K_POOL):
            try:
                key = self.hex_manager.generate_adaptive_key()
                score = self.score_key(key)
                self.population.append(key)
                self.scores.append(score)

                if i < 5:
                    key_int = int.from_bytes(key, 'big')
                    print(f"  Key {i}: 0x{key_int:X} → score={score}")

            except Exception:
                continue

        # Initial stats
        hex_stats = self.hex_manager.get_detailed_stats()
        print(f"🧠 Initial adaptive state:")
        print(f"   Active bytes: {hex_stats['current_active_bytes']}")
        print(f"   Max value: {hex_stats['max_value']}")
        print(f"   Active positions: {hex_stats['active_positions']}")

        self.update_elite_pool()
        initial_stats = self.atomics.atomic_get_all_stats()
        print(f"🎯 Initial best: {initial_stats['best_score']} bits")
        print(f"📊 Initial elite mean: {statistics.mean(self.elite_scores) if self.elite_scores else 160:.1f} bits")

        # Main optimization loop
        for round_num in range(self.config.MAX_ROUNDS):
            try:
                round_start_stats = self.atomics.atomic_get_all_stats()
                round_start_time = time.time()

                print(f"\n🔄 Round {round_num + 1}/{self.config.MAX_ROUNDS}")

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
                                    improvement = (best_score - score) / 160.0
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

                # Update elite pool and analyze
                self.update_elite_pool()
                self.hex_manager.analyze_population_ranges(self.population, self.scores)

                # Adaptive range adjustment
                self.hex_manager.adapt_active_range(round_num, self.elite_scores)

                # Apply global weight decay
                self.hex_manager.apply_global_weight_decay()

                # Round statistics
                round_end_stats = self.atomics.atomic_get_all_stats()
                round_time = time.time() - round_start_time

                improved = round_end_stats['best_score'] < round_start_stats['best_score']
                if improved:
                    self.atomics.atomic_update_mutation_strength(self.config.MUTATION_DECAY)
                elif round_num % 5 == 0:
                    self.atomics.atomic_update_mutation_strength(self.config.MUTATION_INCREASE)

                # Show round results with NEURAL feedback stats
                elite_mean = statistics.mean(self.elite_scores) if self.elite_scores else 160
                print(f"   Best: {round_end_stats['best_score']} bits (global)")
                print(f"   Elite: {elite_mean:.1f} bits avg ({len(self.elite_scores)} individuals)")
                print(f"   Learning events: {learning_events}")
                print(f"   Round time: {round_time:.1f}s")
                
                # Process neural feedback for this round
                self._process_round_feedback(round_num)

                # Show adaptive hex stats every few rounds
                if round_num % 5 == 0 or improved:
                    hex_stats = self.hex_manager.get_detailed_stats()
                    print(f"   🧠 Adaptive state: {hex_stats['current_active_bytes']} bytes, "
                          f"{hex_stats['active_positions']} active positions")

                    if hex_stats['top_positions']:
                        print("   🧠 Top positions:", end="")
                        for pos_info in hex_stats['top_positions'][:3]:
                            print(f" pos{pos_info['position']}({pos_info['weight']:.2f})", end="")
                        print()
                    
                    # Show neural feedback stats
                    if self.hex_manager.feedback_system:
                        fs = self.hex_manager.feedback_system
                        print(f"   🔄 Neural feedback:")
                        print(f"      Evaluations tracked: {fs.evaluation_count}")
                        print(f"      Temperature: {fs.temperature:.2f}")
                        print(f"      Patterns learned: {len(fs.population_feedback['successful_patterns'])}")
                        
                        # Show top important bytes from neural learning
                        byte_imp = fs.population_feedback['byte_importance']
                        top_neural_bytes = np.argsort(byte_imp)[-3:][::-1]
                        print(f"      Top neural bytes: {top_neural_bytes.tolist()} "
                              f"(importance: {[f'{byte_imp[i]:.2f}' for i in top_neural_bytes]})")
                        
                        # Show mutation strategy distribution
                        total_mutations = sum(self.hex_manager.mutation_strategies.values())
                        if total_mutations > 0:
                            print(f"      Mutation strategies: ", end="")
                            for strategy, count in self.hex_manager.mutation_strategies.items():
                                pct = (count / total_mutations) * 100
                                print(f"{strategy}={pct:.0f}% ", end="")
                            print()

                # Elite analysis
                if round_num % 10 == 0:
                    self._show_elite_analysis(round_num)

                # Diversity injection
                if round_num % 8 == 0:
                    self.inject_diversity()

                # Weight reset if stuck
                if round_num % 20 == 0 and round_end_stats['best_score'] == round_start_stats['best_score']:
                    print(f"    🔄 Weight reset - no improvement for 20 rounds")
                    self.hex_manager.reset_position_weights()

                # Early termination
                if round_end_stats['best_score'] <= 30:
                    print(f"\n🎉 EXCELLENT RESULT! Terminating early at round {round_num + 1}")
                    break

            except Exception as e:
                print(f"   ❌ Round {round_num + 1} error: {e}")
                continue

        # Final results
        return self._collect_final_results(target_hash_hex, round_num)
    
    def _show_elite_analysis(self, round_num: int):
        """Show detailed elite analysis"""
        print(f"\n🔬 ELITE ANALYSIS - Round {round_num}")
        if self.elite_keys:
            elite_data = []
            for i, key in enumerate(self.elite_keys[:20]):
                key_int = int.from_bytes(key, 'big')
                try:
                    hash160 = self.crypto.private_key_to_hash160(key)
                    hamming_dist = hamming_distance_160(hash160, self.target_hash)
                    elite_data.append((i+1, key_int, hamming_dist))
                except:
                    elite_data.append((i+1, key_int, 160))

            print(f"   Top 20 Elite Keys:")
            for rank, key_int, hamming_dist in elite_data[:10]:
                print(f"     #{rank}: 0x{key_int:X} (hamming: {hamming_dist} bits)")

            key_sizes = [key_int.bit_length() for _, key_int, _ in elite_data]
            hamming_scores = [hamming_dist for _, _, hamming_dist in elite_data]
            print(f"   Key sizes (bits): min={min(key_sizes)}, max={max(key_sizes)}, "
                  f"avg={statistics.mean(key_sizes):.1f}")
            print(f"   Hamming scores: min={min(hamming_scores)}, max={max(hamming_scores)}, "
                  f"avg={statistics.mean(hamming_scores):.1f}")
    
    def _collect_final_results(self, target_hash_hex: str, round_num: int) -> dict:
        """Collect and return final results with feedback stats"""
        try:
            with self.atomics.start_time.get_lock():
                total_time = time.time() - self.atomics.start_time.value

            final_stats = self.atomics.atomic_get_all_stats()
            final_hex_stats = self.hex_manager.get_detailed_stats()
            best_key = self.atomics.get_best_key()
            best_key_int = int.from_bytes(best_key, 'big')

            result = {
                'target_hash': target_hash_hex,
                'best_score': final_stats['best_score'],
                'best_key_hex': best_key.hex(),
                'best_key_int': f"0x{best_key_int:X}",
                'total_evaluations': final_stats['evaluations'],
                'improvements': final_stats['improvements'],
                'total_time': total_time,
                'elite_mean': statistics.mean(self.elite_scores) if self.elite_scores else 160,
                'elite_count': len(self.elite_scores),
                'final_hex_stats': final_hex_stats,
                'rounds_completed': min(round_num + 1, self.config.MAX_ROUNDS),
                'evals_per_second': final_stats['evaluations'] / total_time if total_time > 0 else 0
            }
            
            # Add feedback system statistics
            if self.hex_manager.feedback_system:
                feedback_stats = {
                    'mutation_strategies': self.hex_manager.mutation_strategies,
                    'temperature_final': self.hex_manager.feedback_system.temperature,
                    'stagnation_events': self.hex_manager.feedback_system.stagnation_counter,
                    'learned_patterns': len(self.hex_manager.feedback_system.population_feedback['successful_patterns']),
                    'byte_importance': self.hex_manager.feedback_system.population_feedback['byte_importance'].tolist(),
                    'evaluations_tracked': self.hex_manager.feedback_system.evaluation_count,
                    'coherence_level': self.hex_manager.coherence_manager.coherence_matrix.mean(),
                    'messages_exchanged': self.communication_stats['broadcasts_sent']
                }
                result['feedback_stats'] = feedback_stats
            
            return result
            
        except Exception as e:
            return {'error': str(e)}

def print_enhanced_analysis(results: dict):
    """Print analysis including feedback system results"""
    print("\n" + "="*100)
    print("🔬 ENHANCED ADAPTIVE HEX-AWARE GA WITH FULL FEEDBACK ANALYSIS")
    print("="*100)
    
    if 'error' in results:
        print(f"❌ Analysis failed: {results['error']}")
        return
    
    # Standard results
    print(f"🎯 Target:            {results['target_hash']}")
    print(f"🏆 Best Score:        {results['best_score']} bits")
    print(f"🔑 Best Key:          {results['best_key_int']}")
    print(f"⚡ Total Evals:       {results['total_evaluations']:,}")
    print(f"📈 Improvements:      {results['improvements']}")
    print(f"⏱️  Total Time:        {results['total_time']:.1f} seconds")
    print(f"🚀 Speed:             {results['evals_per_second']:,.0f} evals/second")
    print(f"🧬 Elite Mean:        {results['elite_mean']:.1f} bits ({results['elite_count']} individuals)")
    print(f"🔄 Rounds:            {results['rounds_completed']}")
    
    # Hex stats
    if 'final_hex_stats' in results:
        hex_stats = results['final_hex_stats']
        print(f"\n🧠 ADAPTIVE HEX LEARNING RESULTS:")
        print(f"   Final Active Bytes:     {hex_stats['current_active_bytes']}")
        print(f"   Final Max Value:        {hex_stats['max_value']}")
        print(f"   Active Positions:       {hex_stats['active_positions']}")
        print(f"   Highly Active Pos:      {hex_stats['highly_active_positions']}")
        print(f"   Avg Position Weight:    {hex_stats['avg_position_weight']:.3f}")
        print(f"   Total Learning Events:  {hex_stats['learning_events']}")
    
    # Feedback system stats
    if 'feedback_stats' in results:
        feedback_stats = results['feedback_stats']
        print(f"\n🔄 FEEDBACK SYSTEM RESULTS:")
        print(f"   Evaluations Tracked:    {feedback_stats.get('evaluations_tracked', 0):,}")
        print(f"   Final Temperature:      {feedback_stats['temperature_final']:.2f}")
        print(f"   Stagnation Events:      {feedback_stats['stagnation_events']}")
        print(f"   Learned Patterns:       {feedback_stats['learned_patterns']}")
        print(f"   System Coherence:       {feedback_stats.get('coherence_level', 0):.2%}")
        print(f"   Messages Exchanged:     {feedback_stats.get('messages_exchanged', 0):,}")
        print(f"   Mutation Strategies Used:")
        for strategy, count in feedback_stats['mutation_strategies'].items():
            print(f"      {strategy}: {count}")
        
        # Show top 5 most important bytes
        if 'byte_importance' in feedback_stats:
            importance = np.array(feedback_stats['byte_importance'])
            top_5 = np.argsort(importance)[-5:][::-1]
            print(f"   Top 5 Important Bytes:")
            for i, byte_idx in enumerate(top_5):
                print(f"      #{i+1}: Byte {byte_idx} (importance: {importance[byte_idx]:.3f})")
    
    # Performance analysis
    improvement_over_random = 80.0 - results['best_score']
    print(f"\n🔬 PERFORMANCE ANALYSIS:")
    print(f"   vs Random Baseline:     {improvement_over_random:.1f} bits better")
    
    if improvement_over_random > 15:
        print("   🚨 MAJOR PATTERN DETECTED - Significant algorithmic advantage!")
    elif improvement_over_random > 10:
        print("   ⚠️  STRONG PATTERN - Notable improvement over random search")
    elif improvement_over_random > 5:
        print("   📊 MODERATE PATTERN - Some improvement over random")
    else:
        print("   ✅ Results consistent with statistical noise")
    
    print("="*100)

def run_enhanced_single_target_test():
    """Run the enhanced single target test with feedback system"""
    # Validate target
    if not TARGET_HASH160 or len(TARGET_HASH160.replace('0x', '')) != 40:
        print("❌ Please set a valid 40-character hex TARGET_HASH160 at the top of the script")
        return
    
    config = SingleTargetConfig()
    config.ENABLE_FEEDBACK_SYSTEM = True  # Enable the new feedback system
    
    engine = EnhancedSingleTargetEngine(config)
    
    print(f"🔥 ENHANCED SINGLE TARGET ADAPTIVE HEX TEST WITH FULL FEEDBACK")
    print(f"🎯 Target: {TARGET_HASH160}")
    print(f"🔄 Feedback System: ENABLED")
    print(f"🧠 Features: Byte covariance, population learning, multi-scale mutations")
    
    results = engine.run_optimization(TARGET_HASH160)
    print_enhanced_analysis(results)
    
    return results

# Main execution
if __name__ == "__main__":
    print("🔥 ENHANCED SINGLE TARGET ADAPTIVE HEX-AWARE GA WITH FULL FEEDBACK")
    print("="*70)
    print("🧠 Tests one hash160 target with comprehensive feedback learning")
    print("🔄 Includes byte-to-byte covariance and population-wide pattern learning")
    print("📊 Multi-scale mutations adapt to search progress")
    print("🔧 CHANGE TARGET_HASH160 variable at top of script to your target")
    print("="*70)
    
    # Run the enhanced test
    run_enhanced_single_target_test()