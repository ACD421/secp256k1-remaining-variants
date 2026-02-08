#!/usr/bin/env python3
"""
secp256k1 GA Test - Advanced GA with full post-mortem analysis
Tests if GA shows patterns on Bitcoin's elliptic curve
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
    
    # Try to import visualization libraries
    HAS_SKLEARN = False
    HAS_MATPLOTLIB = False
    try:
        from sklearn.decomposition import PCA
        from sklearn.manifold import TSNE
        import matplotlib.pyplot as plt
        HAS_SKLEARN = True
        HAS_MATPLOTLIB = True
        print("✅ Using scikit-learn for dimensionality reduction")
    except ImportError:
        print("scikit-learn not found, dimensionality reduction unavailable")
    
    # Try to import UMAP
    HAS_UMAP = False
    try:
        import umap
        HAS_UMAP = True
        print("✅ Using UMAP for manifold learning")
    except ImportError:
        print("UMAP not found, install with: pip install umap-learn")
    
    # Always try to get coincurve for secp256k1
    HAS_COINCURVE = False
    try:
        import coincurve
        HAS_COINCURVE = True
        print("✅ Using fast coincurve for secp256k1")
    except ImportError:
        print("coincurve not found, will use ecdsa for secp256k1")
    
    # Always need ecdsa as fallback
    from ecdsa import SECP256k1, SigningKey
    from Crypto.Hash import RIPEMD160
    import multiprocessing as mp
    from multiprocessing import Value, Array
    from queue import SimpleQueue, Empty
    import os

except ImportError:
    print("Installing required packages...")
    import subprocess
    import sys
    
    # Try to install visualization packages
    HAS_SKLEARN = False
    HAS_MATPLOTLIB = False
    try:
        subprocess.check_call([sys.executable, "-m", "pip", "install", "scikit-learn", "matplotlib"])
        from sklearn.decomposition import PCA
        from sklearn.manifold import TSNE
        import matplotlib.pyplot as plt
        HAS_SKLEARN = True
        HAS_MATPLOTLIB = True
        print("✅ Installed scikit-learn and matplotlib")
    except:
        print("Could not install scikit-learn and matplotlib")
    
    # Try to install UMAP
    HAS_UMAP = False
    try:
        subprocess.check_call([sys.executable, "-m", "pip", "install", "umap-learn"])
        import umap
        HAS_UMAP = True
        print("✅ Installed UMAP")
    except:
        print("Could not install UMAP")
    
    # Try to install coincurve for speed on secp256k1
    HAS_COINCURVE = False
    try:
        subprocess.check_call([sys.executable, "-m", "pip", "install", "coincurve"])
        import coincurve
        HAS_COINCURVE = True
        print("✅ Installed coincurve for fast secp256k1")
    except:
        print("Could not install coincurve")
    
    # Always install ecdsa as fallback
    subprocess.check_call([sys.executable, "-m", "pip", "install", "numpy", "ecdsa", "pycryptodome"])
    
    import numpy as np
    from ecdsa import SECP256k1, SigningKey
    from Crypto.Hash import RIPEMD160
    import multiprocessing as mp
    from multiprocessing import Value, Array
    from queue import SimpleQueue, Empty
    import os

print(f"✅ Ready to test secp256k1")
print(f"📊 Visualization libraries: sklearn={HAS_SKLEARN}, matplotlib={HAS_MATPLOTLIB}, umap={HAS_UMAP}")

@dataclass
class SingleTargetConfig:
    """Configuration for single target adaptive hex GA - NO DIVERSITY CONSTRAINTS"""
    K_POOL: int = 8000                    # Population size
    ELITE_SIZE: int = 400                 # Elite pool size
    
    MUTATION_STRENGTH: float = 0.6
    MUTATION_DECAY: float = 0.97
    MUTATION_INCREASE: float = 1.3
    MUTATION_MIN: float = 0.15
    MUTATION_MAX: float = 1.2
    
    STAGNATION_ROUNDS: int = 4
    DIVERSITY_INJECTION_RATE: float = 0.4  # For breaking local optima
    
    # Adaptive hex learning parameters - UNCONSTRAINED
    INITIAL_ACTIVE_BYTES: int = 1         # Start with 1 active byte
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
    MAX_ROUNDS: int = 20                  # ONLY 20 rounds
    DETAILED_LOGGING: bool = False        # Less verbose
    
    # Variant feedback parameters
    VARIANT_FEEDBACK: bool = True         # Enable variant feedback loop
    VARIANT_CHECK_FREQ: int = 4           # Check variants every N rounds
    VARIANT_INJECT_RATE: float = 0.2      # Replace 20% with improving variants
    COMPOUND_VARIANTS: bool = True        # Apply variants to variants
    
    # Variant echo and topology tracking
    VARIANT_ECHO: bool = True             # Enable variant echo chains
    ECHO_DEPTH: int = 5                   # Max depth for echo chains
    TOPOLOGY_TRACKING: bool = True        # Track improvement topology
    HOT_ZONE_INJECTION: float = 0.2       # Inject 20% hot zone keys
    IMPROVEMENT_GRADIENT: bool = True     # Follow improvement gradients

class AdaptiveHexManager:
    """Manages adaptive hex range expansion/contraction and position learning"""
    
    def __init__(self, config: SingleTargetConfig, key_size: int = 32):
        self.config = config
        self.key_size = key_size  # 32 bytes for secp256k1
        self.current_active_bytes = config.INITIAL_ACTIVE_BYTES
        self.max_active_bytes = key_size
        
        # Position importance weights (learned adaptively)
        self.position_weights = np.ones(key_size, dtype=np.float32)
        self.position_usage_stats = np.zeros(key_size, dtype=np.float32)
        self.position_performance = np.zeros(key_size, dtype=np.float32)
        
        # Range performance tracking
        self.range_performance = {}  # byte_range -> [improvements]
        self.generation_count = 0
        
        # Learning history for analysis
        self.learning_history = []
        
        self.lock = threading.RLock()
        
        print(f"   🧠 Adaptive Hex Manager initialized for {key_size}-byte keys")
    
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
            # For larger byte ranges, calculate based on curve's max key size
            max_bits = min(self.current_active_bytes * 8, self.key_size * 8)
            return (2 ** max_bits) - 1
    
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
            
            return key_value.to_bytes(self.key_size, 'big')
    
    def _generate_position_focused_key(self, max_value: int) -> int:
        """Generate key focusing on learned positions - UNBIASED WITHIN RANGE"""
        key_bytes = [0] * self.key_size
        
        # Fill bytes based on position weights - BUT USE FULL RANGE
        for byte_pos in range(min(self.current_active_bytes, self.key_size)):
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
            for byte_pos in range(min(self.current_active_bytes, self.key_size)):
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
            for byte_pos in range(self.key_size):
                if byte_pos >= self.current_active_bytes:
                    self.position_weights[byte_pos] *= self.config.POSITION_DECAY
                    self.position_weights[byte_pos] = max(self.config.MIN_POSITION_WEIGHT,
                                                        self.position_weights[byte_pos])
    
    def apply_global_weight_decay(self):
        """Apply heavy weight decay per round to prevent lock-in"""
        with self.lock:
            for byte_pos in range(self.key_size):
                # Apply global decay to all positions
                self.position_weights[byte_pos] *= self.config.GLOBAL_WEIGHT_DECAY
                # Ensure minimum weight
                self.position_weights[byte_pos] = max(self.config.MIN_POSITION_WEIGHT,
                                                    self.position_weights[byte_pos])
    
    def reset_position_weights(self):
        """Reset position weights when locked in local optimum"""
        with self.lock:
            # Reset to moderate values instead of 1.0 to encourage exploration
            self.position_weights = np.full(self.key_size, 0.3, dtype=np.float32)
    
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

class SingleTargetAtomics:
    """Atomics for single target testing"""
    def __init__(self, config: SingleTargetConfig, key_size: int = 32):
        self.config = config
        self.key_size = key_size
        self.global_best_score = Value('i', 160, lock=True)
        self.global_improvements = Value('L', 0, lock=True)
        self.global_evaluations = Value('L', 0, lock=True)
        self.best_key_bytes = Array('B', key_size, lock=True)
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
                    for i, byte_val in enumerate(new_key[:self.key_size]):
                        self.best_key_bytes[i] = byte_val
                return True
        return False
    
    def get_best_key(self) -> bytes:
        with self.best_key_bytes.get_lock():
            return bytes(self.best_key_bytes[:self.key_size])
    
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
    """Crypto operations for secp256k1"""
    def __init__(self):
        self.curve = SECP256k1
        self.key_size = 32
        # Use coincurve for secp256k1 if available
        self.use_coincurve = HAS_COINCURVE
        
    def scalar_mult_curve(self, private_key: bytes) -> bytes:
        if len(private_key) != self.key_size:
            raise ValueError(f"Private key must be {self.key_size} bytes")
        
        try:
            if self.use_coincurve:
                # coincurve is MUCH faster for secp256k1
                privkey = coincurve.PrivateKey(private_key)
                return privkey.public_key.format(compressed=True)
            else:
                # ecdsa fallback
                priv_int = int.from_bytes(private_key, 'big')
                if priv_int == 0 or priv_int >= self.curve.order:
                    priv_int = priv_int % (self.curve.order - 1) + 1
                    private_key = priv_int.to_bytes(self.key_size, 'big')
                
                sk = SigningKey.from_string(private_key, curve=self.curve)
                vk = sk.verifying_key
                point = vk.pubkey.point
                
                x = point.x()
                y = point.y()
                prefix = 0x02 if (y % 2 == 0) else 0x03
                x_bytes = x.to_bytes(32, 'big')
                return bytes([prefix]) + x_bytes
        except Exception as e:
            # Return a valid dummy compressed pubkey
            return b'\x02' + b'\x00' * 32
    
    def hash160(self, data: bytes) -> bytes:
        sha256_hash = hashlib.sha256(data).digest()
        h = RIPEMD160.new()
        h.update(sha256_hash)
        return h.digest()
    
    def private_key_to_hash160(self, private_key: bytes) -> bytes:
        pubkey = self.scalar_mult_curve(private_key)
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
    if len(key1) != len(key2):
        return 0.0
    return float(sum(a != b for a, b in zip(key1, key2)))

def enhanced_fitness(hash160: bytes, target_hash: bytes) -> float:
    """Enhanced fitness with hex match weighting"""
    hd = hamming_distance_160(hash160, target_hash)
    hex_matches = sum(a == b for a, b in zip(hash160.hex(), target_hash.hex()))
    return hd - (hex_matches * 0.1)

def calculate_private_key_distance(found_key: bytes, true_key: bytes) -> Tuple[int, float, int]:
    """Calculate bit distance between found and true private keys, including direction"""
    if len(found_key) != len(true_key):
        return len(true_key) * 8, float('inf'), 0
    
    # Calculate Hamming distance in bits
    distance_bits = 0
    for i in range(len(found_key)):
        xor_byte = found_key[i] ^ true_key[i]
        distance_bits += bin(xor_byte).count('1')
    
    # Calculate direction (positive if found > true, negative if found < true)
    found_int = int.from_bytes(found_key, 'big')
    true_int = int.from_bytes(true_key, 'big')
    direction = 1 if found_int > true_int else -1 if found_int < true_int else 0
    
    # The distance represents how many bits need to be flipped
    # So we need to search 2^distance_bits possibilities to hit the true key
    return distance_bits, distance_bits, direction

def apply_key_variants(private_key: bytes) -> Dict[str, bytes]:
    """Apply various mathematical transformations to test for patterns"""
    key_int = int.from_bytes(private_key, 'big')
    key_size = len(private_key)
    variants = {}
    
    # secp256k1 parameters
    curve_order = 0xFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFEBAAEDCE6AF48A03BBFD25E8CD0364141
    field_prime = 0xFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFEFFFFFC2F
    
    # Original key
    variants['original'] = private_key
    
    # 1. Mirror: (n - k) mod n
    mirrored_int = (curve_order - key_int) % curve_order
    variants['mirror_n-k'] = mirrored_int.to_bytes(key_size, 'big')
    
    # 2. Multiplicative inverse: (1/k) mod n
    try:
        # Extended GCD for modular inverse
        def modinv(a, m):
            g, x, _ = extended_gcd(a, m)
            if g != 1:
                return None
            return x % m
        
        def extended_gcd(a, b):
            if a == 0:
                return b, 0, 1
            gcd, x1, y1 = extended_gcd(b % a, a)
            x = y1 - (b // a) * x1
            y = x1
            return gcd, x, y
        
        inv = modinv(key_int, curve_order)
        if inv:
            variants['inverse_1/k'] = inv.to_bytes(key_size, 'big')
            
            # 2a. Non-unit scalar inverse: (1/(2k)) mod n
            two_k = (2 * key_int) % curve_order
            if two_k != 0:
                inv_2k = modinv(two_k, curve_order)
                if inv_2k:
                    variants['inverse_1/2k'] = inv_2k.to_bytes(key_size, 'big')
            
            # 2b. Try (2/k) mod n for additional harmonic
            two_inv = modinv(key_int, curve_order)
            if two_inv:
                two_over_k = (2 * two_inv) % curve_order
                variants['2/k'] = two_over_k.to_bytes(key_size, 'big')
    except:
        pass
    
    # 3. XOR with common patterns
    patterns = [
        (0xFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFF, 'xor_all_ff'),
        (0x5555555555555555555555555555555555555555555555555555555555555555, 'xor_alternating'),
        (0xAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA, 'xor_alternating2'),
    ]
    
    for pattern_val, pattern_name in patterns:
        # Adjust pattern to key size
        pattern_mask = pattern_val & ((1 << (key_size * 8)) - 1)
        xor_result = key_int ^ pattern_mask
        if xor_result < curve_order:
            variants[pattern_name] = xor_result.to_bytes(key_size, 'big')
    
    # 4. Bit shifts
    if key_int << 1 < curve_order:
        variants['shift_left_1'] = (key_int << 1).to_bytes(key_size, 'big')
    if key_int >> 1 > 0:
        variants['shift_right_1'] = (key_int >> 1).to_bytes(key_size, 'big')
    
    # 5. Byte reversal
    variants['byte_reversed'] = private_key[::-1]
    
    # 6. Endianness swap (for multi-byte chunks)
    # Swap as 4-byte chunks (32-bit endian swap)
    if key_size >= 4:
        swapped = bytearray()
        for i in range(0, key_size, 4):
            chunk = private_key[i:i+4]
            if len(chunk) == 4:
                swapped.extend(chunk[::-1])
            else:
                swapped.extend(chunk)
        if int.from_bytes(bytes(swapped), 'big') < curve_order:
            variants['endian_swap_32'] = bytes(swapped)
    
    # 7. Modulo p folding (if different from n)
    if field_prime != curve_order:
        folded = key_int % field_prime
        if folded < curve_order and folded > 0:
            variants['mod_p_fold'] = folded.to_bytes(key_size, 'big')
    
    # 8. Complement operations
    complement = curve_order - key_int - 1
    if complement > 0:
        variants['complement'] = complement.to_bytes(key_size, 'big')
    
    # 9. Rotation operations
    # Rotate left by 1 byte
    if key_size > 1:
        rotated_left = private_key[1:] + private_key[:1]
        if int.from_bytes(rotated_left, 'big') < curve_order:
            variants['rotate_left_byte'] = rotated_left
    
    # 10. Additive patterns
    additive_patterns = [
        (1, 'add_1'),
        (-1, 'sub_1'),
        (curve_order // 2, 'add_half_n'),
    ]
    
    for delta, name in additive_patterns:
        result = (key_int + delta) % curve_order
        if result > 0 and result < curve_order:
            variants[name] = result.to_bytes(key_size, 'big')
    
    # 11. Additional XOR patterns for more coverage
    additional_xor_patterns = [
        (0x0F0F0F0F0F0F0F0F0F0F0F0F0F0F0F0F0F0F0F0F0F0F0F0F0F0F0F0F0F0F0F0F, 'xor_0f0f'),
        (0xF0F0F0F0F0F0F0F0F0F0F0F0F0F0F0F0F0F0F0F0F0F0F0F0F0F0F0F0F0F0F0F0, 'xor_f0f0'),
        (0x3333333333333333333333333333333333333333333333333333333333333333, 'xor_3333'),
        (0xCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCC, 'xor_cccc'),
    ]
    
    for pattern_val, pattern_name in additional_xor_patterns:
        pattern_mask = pattern_val & ((1 << (key_size * 8)) - 1)
        xor_result = key_int ^ pattern_mask
        if xor_result < curve_order:
            variants[pattern_name] = xor_result.to_bytes(key_size, 'big')
    
    # 12. Gradient edge variants (±1, ±2, ±4 from key)
    gradient_deltas = [1, 2, 4, 8, 16, 32, 64, 128, 256]
    for delta in gradient_deltas:
        # Add delta
        result_add = (key_int + delta) % curve_order
        if result_add > 0:
            variants[f'gradient_add_{delta}'] = result_add.to_bytes(key_size, 'big')
        
        # Subtract delta
        result_sub = (key_int - delta) % curve_order
        if result_sub > 0:
            variants[f'gradient_sub_{delta}'] = result_sub.to_bytes(key_size, 'big')
    
    # 13. Small primes operations
    small_primes = [3, 5, 7, 11, 13]
    for prime in small_primes:
        # Multiply by prime
        mult_result = (key_int * prime) % curve_order
        if mult_result > 0:
            variants[f'mult_{prime}'] = mult_result.to_bytes(key_size, 'big')
        
        # Divide by prime if evenly divisible
        if key_int % prime == 0:
            divided = key_int // prime
            if divided > 0:
                variants[f'div_{prime}'] = divided.to_bytes(key_size, 'big')
    
    return variants

def analyze_curve_results_with_true_key(results: dict, true_private_key: bytes, elite_keys: List[bytes]) -> dict:
    """Analyze how close the GA got to the true private key, including all variants"""
    analysis = {
        'true_key_hex': true_private_key.hex(),
        'true_key_int': int.from_bytes(true_private_key, 'big'),
        'best_found_analysis': {},
        'top_10_analysis': [],
        'variant_analysis': {}
    }
    
    # Analyze best found key
    best_key = bytes.fromhex(results['best_key_hex'])
    best_distance_bits, _, best_direction = calculate_private_key_distance(best_key, true_private_key)
    
    analysis['best_found_analysis'] = {
        'key_hex': results['best_key_hex'],
        'key_int': int.from_bytes(best_key, 'big'),
        'hamming_distance_bits': best_distance_bits,
        'power_to_true_key': f"{'+'if best_direction > 0 else '-' if best_direction < 0 else ''}2^{best_distance_bits}",
        'direction': 'above' if best_direction > 0 else 'below' if best_direction < 0 else 'exact',
        'exact_match': best_distance_bits == 0
    }
    
    # Track the overall closest (including all variants)
    closest_distance = best_distance_bits
    closest_key = best_key
    closest_source = "best_key"
    closest_variant = "original"
    
    # Collect all keys to test (best + elite)
    all_keys_to_test = [('best', best_key)] + [(f'elite_{i+1}', key) for i, key in enumerate(elite_keys[:10])]
    
    # Test all variants for all keys
    variant_stats = {}
    best_variants = {}  # Store best variant for each type
    
    for key_source, test_key in all_keys_to_test:
        # Get all variants of this key
        variants = apply_key_variants(test_key)
        
        for variant_name, variant_key in variants.items():
            distance_bits, _, direction = calculate_private_key_distance(variant_key, true_private_key)
            
            # Track statistics for each variant type
            if variant_name not in variant_stats:
                variant_stats[variant_name] = {
                    'total_tested': 0,
                    'best_distance': float('inf'),
                    'times_best': 0,
                    'average_distance': 0,
                    'distances': []
                }
            
            variant_stats[variant_name]['total_tested'] += 1
            variant_stats[variant_name]['distances'].append(distance_bits)
            
            if distance_bits < variant_stats[variant_name]['best_distance']:
                variant_stats[variant_name]['best_distance'] = distance_bits
                best_variants[variant_name] = variant_key
            
            # Check if this is the closest overall
            if distance_bits < closest_distance:
                closest_distance = distance_bits
                closest_key = variant_key
                closest_source = key_source
                closest_variant = variant_name
                
                # Track which variant types are best
                variant_stats[variant_name]['times_best'] += 1
    
    # Calculate averages and create variant table
    variant_table = []
    for variant_name, stats in variant_stats.items():
        if stats['distances']:
            avg_distance = sum(stats['distances']) / len(stats['distances'])
            stats['average_distance'] = avg_distance
            
            variant_table.append({
                'variant': variant_name,
                'description': get_variant_description(variant_name),
                'best_distance': stats['best_distance'],
                'avg_distance': avg_distance,
                'times_best': stats['times_best']
            })
    
    # Sort variant table by best distance
    variant_table.sort(key=lambda x: x['best_distance'])
    
    # Add analysis results
    analysis['closest_found'] = {
        'key_hex': closest_key.hex(),
        'key_int': int.from_bytes(closest_key, 'big'),
        'hamming_distance_bits': closest_distance,
        'power_to_reach_true_key': f"2^{closest_distance}",
        'source': closest_source,
        'variant_type': closest_variant,
        'key_size_bits': len(true_private_key) * 8,
        'correct_bits': len(true_private_key) * 8 - closest_distance,
        'percentage_correct': ((len(true_private_key) * 8 - closest_distance) / (len(true_private_key) * 8)) * 100
    }
    
    analysis['variant_analysis'] = {
        'variant_table': variant_table,
        'best_variant': closest_variant,
        'total_variants_tested': len(variant_stats),
        'total_keys_tested': len(all_keys_to_test) * len(variant_stats),
        'best_variants': best_variants  # Store for topology analysis
    }
    
    # Add top 10 analysis (simplified)
    for i, elite_key in enumerate(elite_keys[:10]):
        distance_bits, _, direction = calculate_private_key_distance(elite_key, true_private_key)
        
        elite_analysis = {
            'rank': i + 1,
            'key_hex': elite_key.hex(),
            'key_int': int.from_bytes(elite_key, 'big'),
            'hamming_distance_bits': distance_bits,
            'power_to_true_key': f"{'+'if direction > 0 else '-' if direction < 0 else ''}2^{distance_bits}",
            'direction': 'above' if direction > 0 else 'below' if direction < 0 else 'exact',
            'exact_match': distance_bits == 0
        }
        
        analysis['top_10_analysis'].append(elite_analysis)
    
    return analysis

def get_variant_description(variant_name: str) -> str:
    """Get human-readable description of variant"""
    descriptions = {
        'original': 'Original key',
        'mirror_n-k': '(n - k) mod n - Mirror/negation',
        'inverse_1/k': '(1/k) mod n - Multiplicative inverse',
        'inverse_1/2k': '(1/(2k)) mod n - Non-unit scalar inverse',
        '2/k': '(2/k) mod n - Doubled inverse harmonic',
        'xor_all_ff': 'k ⊕ 0xFF...FF - XOR with all 1s',
        'xor_alternating': 'k ⊕ 0x5555... - XOR alternating bits',
        'xor_alternating2': 'k ⊕ 0xAAAA... - XOR alternating bits (inv)',
        'xor_0f0f': 'k ⊕ 0x0F0F... - XOR nibble pattern',
        'xor_f0f0': 'k ⊕ 0xF0F0... - XOR nibble pattern (inv)',
        'xor_3333': 'k ⊕ 0x3333... - XOR double-bit pattern',
        'xor_cccc': 'k ⊕ 0xCCCC... - XOR double-bit pattern (inv)',
        'shift_left_1': 'k << 1 - Left shift by 1 bit',
        'shift_right_1': 'k >> 1 - Right shift by 1 bit',
        'byte_reversed': 'Byte-level reversal',
        'endian_swap_32': '32-bit endianness swap',
        'mod_p_fold': 'k mod p - Field prime folding',
        'complement': 'n - k - 1 - Complement',
        'rotate_left_byte': 'Rotate left by 1 byte',
        'add_1': '(k + 1) mod n',
        'sub_1': '(k - 1) mod n',
        'add_half_n': '(k + n/2) mod n - Add half order',
        # Gradient variants
        'gradient_add_1': '(k + 1) mod n',
        'gradient_sub_1': '(k - 1) mod n',
        'gradient_add_2': '(k + 2) mod n',
        'gradient_sub_2': '(k - 2) mod n',
        'gradient_add_4': '(k + 4) mod n',
        'gradient_sub_4': '(k - 4) mod n',
        'gradient_add_8': '(k + 8) mod n',
        'gradient_sub_8': '(k - 8) mod n',
        'gradient_add_16': '(k + 16) mod n',
        'gradient_sub_16': '(k - 16) mod n',
        'gradient_add_32': '(k + 32) mod n',
        'gradient_sub_32': '(k - 32) mod n',
        'gradient_add_64': '(k + 64) mod n',
        'gradient_sub_64': '(k - 64) mod n',
        'gradient_add_128': '(k + 128) mod n',
        'gradient_sub_128': '(k - 128) mod n',
        'gradient_add_256': '(k + 256) mod n',
        'gradient_sub_256': '(k - 256) mod n',
        # Multiplication/division
        'mult_3': '(k × 3) mod n',
        'mult_5': '(k × 5) mod n',
        'mult_7': '(k × 7) mod n',
        'mult_11': '(k × 11) mod n',
        'mult_13': '(k × 13) mod n',
        'div_3': 'k ÷ 3',
        'div_5': 'k ÷ 5',
        'div_7': 'k ÷ 7',
        'div_11': 'k ÷ 11',
        'div_13': 'k ÷ 13',
    }
    return descriptions.get(variant_name, variant_name)

def analyze_key_topology(elite_keys: List[bytes], best_variants: Dict[str, bytes], true_private_key: bytes) -> dict:
    """Analyze topological structure of elite keys using PCA, t-SNE, and UMAP"""
    print(f"\n   🔍 TOPOLOGY ANALYSIS STARTING for secp256k1")
    print(f"      Elite keys: {len(elite_keys)}, Best variants: {len(best_variants)}")
    print(f"      Including TRUE PRIVATE KEY as reference point")
    
    topology_analysis = {
        'available_methods': [],
        'key_count': 0,
        'structures_found': [],
        'clustering_detected': False,
        'true_key_included': True
    }
    
    if not HAS_SKLEARN:
        topology_analysis['error'] = 'scikit-learn not available for analysis'
        return topology_analysis
    
    # Collect all keys for analysis
    all_keys = []
    key_labels = []
    key_types = []  # Track type for coloring
    
    # Add TRUE PRIVATE KEY FIRST (as reference)
    all_keys.append(true_private_key)
    key_labels.append('TRUE_KEY')
    key_types.append('true')
    
    # Add elite keys
    for i, key in enumerate(elite_keys[:50]):  # Top 50 elite
        all_keys.append(key)
        key_labels.append(f'elite_{i}')
        key_types.append('elite')
    
    # Add best variants
    for variant_name, key in best_variants.items():
        all_keys.append(key)
        key_labels.append(f'variant_{variant_name}')
        key_types.append('variant')
    
    if len(all_keys) < 10:
        topology_analysis['error'] = 'Too few keys for meaningful analysis'
        return topology_analysis
    
    topology_analysis['key_count'] = len(all_keys)
    
    # Convert keys to numpy array (as integers for analysis)
    key_matrix = np.zeros((len(all_keys), 32))
    for i, key in enumerate(all_keys):
        key_matrix[i] = np.frombuffer(key, dtype=np.uint8)
    
    # Normalize the data
    key_matrix_normalized = (key_matrix - np.mean(key_matrix, axis=0)) / (np.std(key_matrix, axis=0) + 1e-8)
    
    results = {}
    
    # 1. PCA Analysis
    try:
        pca = PCA(n_components=min(10, len(all_keys) - 1))
        pca_result = pca.fit_transform(key_matrix_normalized)
        
        # Check explained variance
        explained_var = pca.explained_variance_ratio_
        cumulative_var = np.cumsum(explained_var)
        
        results['pca'] = {
            'first_2_components_variance': float(cumulative_var[1]) if len(cumulative_var) > 1 else float(explained_var[0]),
            'components_for_90_variance': int(np.argmax(cumulative_var >= 0.9) + 1),
            'top_variances': explained_var[:5].tolist()
        }
        
        # Check for linear structure
        if explained_var[0] > 0.5:
            topology_analysis['structures_found'].append('LINEAR: First PCA component explains >50% variance')
        elif cumulative_var[1] > 0.8:
            topology_analysis['structures_found'].append('PLANAR: First 2 PCA components explain >80% variance')
        
        topology_analysis['available_methods'].append('PCA')
        
        # Save coordinates for visualization
        pca_coords = pca_result[:, :2] if pca_result.shape[1] >= 2 else pca_result
        
    except Exception as e:
        results['pca'] = {'error': str(e)}
    
    # 2. t-SNE Analysis
    try:
        if len(all_keys) > 5:
            perplexity = min(30, len(all_keys) - 1)
            tsne = TSNE(n_components=2, perplexity=perplexity, random_state=42)
            tsne_result = tsne.fit_transform(key_matrix_normalized)
            
            # Check for clustering by analyzing distances
            try:
                from scipy.spatial.distance import pdist, squareform
                distances = squareform(pdist(tsne_result))
                
                # Simple clustering detection: look for bimodal distance distribution
                flat_distances = distances[np.triu_indices_from(distances, k=1)]
                distance_std = np.std(flat_distances)
                distance_mean = np.mean(flat_distances)
                
                results['tsne'] = {
                    'distance_mean': float(distance_mean),
                    'distance_std': float(distance_std),
                    'cv': float(distance_std / distance_mean) if distance_mean > 0 else 0
                }
                
                # High CV suggests clustering
                if distance_std / distance_mean > 0.5:
                    topology_analysis['structures_found'].append('CLUSTERS: t-SNE shows separated groups')
                    topology_analysis['clustering_detected'] = True
            except ImportError:
                # If scipy not available, just save the coordinates
                results['tsne'] = {
                    'coordinates_computed': True,
                    'clustering_analysis': 'scipy required for distance analysis'
                }
            
            topology_analysis['available_methods'].append('t-SNE')
            tsne_coords = tsne_result
            
    except Exception as e:
        results['tsne'] = {'error': str(e)}
    
    # 3. UMAP Analysis
    if HAS_UMAP:
        try:
            if len(all_keys) > 15:
                n_neighbors = min(15, len(all_keys) - 1)
                umap_model = umap.UMAP(n_components=2, n_neighbors=n_neighbors, random_state=42)
                umap_result = umap_model.fit_transform(key_matrix_normalized)
                
                # Check for manifold structure
                try:
                    from scipy.spatial import ConvexHull
                    hull = ConvexHull(umap_result)
                    hull_area = hull.volume  # In 2D, volume is area
                    
                    # Calculate density
                    points_area = (np.max(umap_result[:, 0]) - np.min(umap_result[:, 0])) * \
                                  (np.max(umap_result[:, 1]) - np.min(umap_result[:, 1]))
                    density = len(all_keys) / points_area if points_area > 0 else 0
                    
                    results['umap'] = {
                        'hull_area': float(hull_area),
                        'density': float(density),
                        'aspect_ratio': float((np.max(umap_result[:, 0]) - np.min(umap_result[:, 0])) / 
                                             (np.max(umap_result[:, 1]) - np.min(umap_result[:, 1]) + 1e-8))
                    }
                    
                    # Check for manifold structures
                    if results['umap']['aspect_ratio'] > 3 or results['umap']['aspect_ratio'] < 0.33:
                        topology_analysis['structures_found'].append('MANIFOLD: UMAP shows elongated structure')
                except ImportError:
                    # If scipy not available, just basic analysis
                    results['umap'] = {
                        'coordinates_computed': True,
                        'convex_hull_analysis': 'scipy required for hull analysis'
                    }
                
                topology_analysis['available_methods'].append('UMAP')
                umap_coords = umap_result
                
        except Exception as e:
            results['umap'] = {'error': str(e)}
    
    # 4. Create visualizations if matplotlib available
    if HAS_MATPLOTLIB and len(topology_analysis['available_methods']) > 0:
        try:
            fig, axes = plt.subplots(1, len(topology_analysis['available_methods']), 
                                   figsize=(5*len(topology_analysis['available_methods']), 5))
            if len(topology_analysis['available_methods']) == 1:
                axes = [axes]
            
            # Color by type (true key vs elite vs variant)
            colors = []
            for key_type in key_types:
                if key_type == 'true':
                    colors.append('red')  # True key in RED
                elif key_type == 'elite':
                    colors.append('blue')  # Elite keys in BLUE
                else:
                    colors.append('green')  # Variants in GREEN
            
            # Add marker styles
            markers = []
            for key_type in key_types:
                if key_type == 'true':
                    markers.append('*')  # Star for true key
                else:
                    markers.append('o')  # Circle for others
            
            plot_idx = 0
            
            # Plot PCA
            if 'PCA' in topology_analysis['available_methods'] and 'pca' in locals():
                for i, (x, y, c, m, label) in enumerate(zip(pca_coords[:, 0], pca_coords[:, 1], colors, markers, key_labels)):
                    if label == 'TRUE_KEY':
                        axes[plot_idx].scatter(x, y, c=c, marker=m, s=200, edgecolor='black', linewidth=2, label='True Key')
                    else:
                        axes[plot_idx].scatter(x, y, c=c, marker=m, alpha=0.6)
                axes[plot_idx].set_title(f'PCA - secp256k1')
                axes[plot_idx].set_xlabel(f'PC1 ({results["pca"]["top_variances"][0]:.1%})')
                axes[plot_idx].set_ylabel(f'PC2 ({results["pca"]["top_variances"][1]:.1%})')
                axes[plot_idx].legend()
                plot_idx += 1
            
            # Plot t-SNE
            if 't-SNE' in topology_analysis['available_methods'] and 'tsne_coords' in locals():
                for i, (x, y, c, m, label) in enumerate(zip(tsne_coords[:, 0], tsne_coords[:, 1], colors, markers, key_labels)):
                    if label == 'TRUE_KEY':
                        axes[plot_idx].scatter(x, y, c=c, marker=m, s=200, edgecolor='black', linewidth=2, label='True Key')
                    else:
                        axes[plot_idx].scatter(x, y, c=c, marker=m, alpha=0.6)
                axes[plot_idx].set_title(f't-SNE - secp256k1')
                axes[plot_idx].legend()
                plot_idx += 1
            
            # Plot UMAP
            if 'UMAP' in topology_analysis['available_methods'] and 'umap_coords' in locals():
                for i, (x, y, c, m, label) in enumerate(zip(umap_coords[:, 0], umap_coords[:, 1], colors, markers, key_labels)):
                    if label == 'TRUE_KEY':
                        axes[plot_idx].scatter(x, y, c=c, marker=m, s=200, edgecolor='black', linewidth=2, label='True Key')
                    else:
                        axes[plot_idx].scatter(x, y, c=c, marker=m, alpha=0.6)
                axes[plot_idx].set_title(f'UMAP - secp256k1')
                axes[plot_idx].legend()
                plot_idx += 1
            
            plt.tight_layout()
            
            # Save figure
            import os
            os.makedirs('topology_plots', exist_ok=True)
            plot_path = f'topology_plots/secp256k1_topology.png'
            plt.savefig(plot_path, dpi=150)
            plt.close()
            
            topology_analysis['plot_saved'] = plot_path
            
        except Exception as e:
            topology_analysis['plot_error'] = str(e)
    
    topology_analysis['detailed_results'] = results
    
    # Summary interpretation
    if not topology_analysis['structures_found']:
        topology_analysis['interpretation'] = 'NO STRUCTURE: Keys appear randomly distributed around true key'
    elif topology_analysis['clustering_detected']:
        topology_analysis['interpretation'] = 'STRUCTURED: Clear clustering suggests GA following specific paths toward true key'
    else:
        topology_analysis['interpretation'] = 'WEAK STRUCTURE: Some patterns detected but not strongly directed toward true key'
    
    # Check if elite keys are closer to true key in the projections
    if 'detailed_results' in topology_analysis:
        topology_analysis['true_key_analysis'] = {
            'message': 'True private key included as reference point (shown as red star)',
            'interpretation': 'Check if elite keys (blue) cluster near or form paths toward the true key (red star)'
        }
    
    return topology_analysis

class VariantTopologyTracker:
    """Tracks variant success patterns and topology without needing true key"""
    
    def __init__(self):
        self.improvement_map = {}  # projection -> best improvement
        self.variant_success_regions = []  # Regions where variants succeed
        self.echo_chains = []  # Successful echo patterns
        self.hot_zones = []  # High improvement areas
        self.improvement_gradient = None
        
    def track_variant_improvement(self, elite_key: bytes, elite_score: int, 
                                variant_key: bytes, variant_score: int, 
                                variant_type: str, projection_func):
        """Track where and how variants improve"""
        if variant_score < elite_score:  # Improvement!
            improvement = elite_score - variant_score
            
            # Get projection
            v_proj = projection_func(variant_key)
            e_proj = projection_func(elite_key)
            
            # Calculate topology movement
            movement = v_proj - e_proj
            distance = np.linalg.norm(movement)
            
            # Store improvement region
            self.variant_success_regions.append({
                'center': v_proj,
                'improvement': improvement,
                'variant_type': variant_type,
                'movement': movement,
                'distance': distance,
                'score': variant_score
            })
            
            # Update improvement map
            proj_key = tuple(np.round(v_proj, 2))  # Discretize for mapping
            if proj_key not in self.improvement_map or improvement > self.improvement_map[proj_key]['improvement']:
                self.improvement_map[proj_key] = {
                    'improvement': improvement,
                    'score': variant_score,
                    'variant_type': variant_type
                }
    
    def find_hot_zones(self, min_improvements: int = 3):
        """Find regions with multiple improvements"""
        from sklearn.cluster import DBSCAN
        
        if len(self.variant_success_regions) < min_improvements:
            return []
        
        # Cluster successful variant projections
        projections = np.array([r['center'] for r in self.variant_success_regions])
        improvements = np.array([r['improvement'] for r in self.variant_success_regions])
        
        # Weight by improvement
        clustering = DBSCAN(eps=0.5, min_samples=min_improvements)
        clusters = clustering.fit_predict(projections)
        
        hot_zones = []
        for cluster_id in set(clusters):
            if cluster_id != -1:  # Not noise
                mask = clusters == cluster_id
                cluster_projs = projections[mask]
                cluster_improvements = improvements[mask]
                
                # Calculate weighted center
                weights = cluster_improvements / cluster_improvements.sum()
                center = np.average(cluster_projs, weights=weights, axis=0)
                
                hot_zones.append({
                    'center': center,
                    'avg_improvement': cluster_improvements.mean(),
                    'total_improvement': cluster_improvements.sum(),
                    'size': mask.sum()
                })
        
        self.hot_zones = sorted(hot_zones, key=lambda x: x['total_improvement'], reverse=True)
        return self.hot_zones
    
    def compute_improvement_gradient(self):
        """Compute gradient field of improvements"""
        if not self.improvement_map:
            return None
        
        # Create grid of improvements
        points = np.array(list(self.improvement_map.keys()))
        values = np.array([v['improvement'] for v in self.improvement_map.values()])
        
        if len(points) < 3:
            return None
        
        # Simple gradient: direction of maximum improvement
        best_idx = np.argmax(values)
        best_point = points[best_idx]
        
        # Find average direction to best point
        directions = []
        for i, point in enumerate(points):
            if i != best_idx and values[i] < values[best_idx]:
                direction = best_point - point
                norm = np.linalg.norm(direction)
                if norm > 0:
                    directions.append(direction / norm)
        
        if directions:
            self.improvement_gradient = np.mean(directions, axis=0)
            return self.improvement_gradient
        
        return None
    """PCA that learns from its projection errors and finds blind spots"""
    
    def __init__(self, n_components=2):
        self.pca = None
        self.n_components = n_components
        self.projection_errors = {}  # (projection) -> error
        self.blind_spots = []  # Regions where PCA misleads
        self.error_history = []
        self.key_size = 32
        
        # For null space exploration
        self.null_space_bases = None
        self.successful_null_directions = []
        
    def fit_and_analyze(self, keys: List[bytes], scores: List[int]):
        """Fit PCA and analyze projection errors"""
        if len(keys) < 10:
            return
        
        # Prepare key matrix
        key_matrix = np.zeros((len(keys), self.key_size))
        for i, key in enumerate(keys):
            key_matrix[i] = np.frombuffer(key, dtype=np.uint8)
        
        # Normalize
        self.mean = np.mean(key_matrix, axis=0)
        self.std = np.std(key_matrix, axis=0) + 1e-8
        key_matrix_normalized = (key_matrix - self.mean) / self.std
        
        # Fit PCA
        self.pca = PCA(n_components=self.n_components)
        projections = self.pca.fit_transform(key_matrix_normalized)
        
        # Analyze projection errors
        self._analyze_projection_errors(projections, scores)
        
        # Find null space for blind spot exploration
        self._compute_null_space()
        
        return projections
    
    def _analyze_projection_errors(self, projections: np.ndarray, scores: List[int]):
        """Learn where PCA projection doesn't match fitness landscape"""
        
        new_errors = {}
        
        for i, proj in enumerate(projections):
            # Find k nearest neighbors in projection space
            distances = np.sqrt(np.sum((projections - proj)**2, axis=1))
            k = min(10, len(projections) - 1)
            neighbor_indices = np.argsort(distances)[1:k+1]  # Exclude self
            
            # Expected score based on PCA neighbors
            neighbor_scores = [scores[idx] for idx in neighbor_indices]
            expected_score = np.mean(neighbor_scores)
            
            # Actual score
            actual_score = scores[i]
            
            # PCA error - negative means better than expected
            error = actual_score - expected_score
            
            # Store significant errors
            if abs(error) > 5:  # Threshold for significance
                proj_tuple = tuple(proj)
                new_errors[proj_tuple] = error
                
                # Track blind spots (much better than PCA expects)
                if error < -10:  # Significantly better than neighbors
                    self.blind_spots.append({
                        'projection': proj,
                        'error': error,
                        'score': actual_score,
                        'expected': expected_score,
                        'key_index': i
                    })
        
        # Update error history
        self.projection_errors.update(new_errors)
        self.error_history.append({
            'errors': new_errors,
            'blind_spots_found': len([e for e in new_errors.values() if e < -10])
        })
    
    def _compute_null_space(self):
        """Compute PCA null space - directions PCA can't see"""
        if self.pca is None:
            return
        
        # Get PCA components (principal directions)
        components = self.pca.components_  # Shape: (n_components, n_features)
        
        # Find orthogonal complement (null space)
        # Using SVD to find null space basis
        u, s, vt = np.linalg.svd(components.T, full_matrices=True)
        
        # Null space basis vectors are in the last columns of U
        null_rank = self.key_size - self.n_components
        if null_rank > 0:
            self.null_space_bases = u[:, self.n_components:]
        else:
            self.null_space_bases = None
    
    def generate_blind_spot_keys(self, current_population: List[bytes], n_keys: int) -> List[bytes]:
        """Generate keys targeting PCA blind spots"""
        blind_spot_keys = []
        
        if not self.blind_spots:
            return blind_spot_keys
        
        # Sort blind spots by error magnitude (most misleading first)
        sorted_spots = sorted(self.blind_spots, key=lambda x: x['error'])
        
        for _ in range(n_keys):
            # Pick a blind spot
            spot = random.choice(sorted_spots[:min(10, len(sorted_spots))])
            target_projection = spot['projection']
            
            # Try to generate a key that projects to this blind spot
            attempts = 0
            best_key = None
            best_distance = float('inf')
            
            while attempts < 50 and best_key is None:
                # Start with random key or mutate existing
                if random.random() < 0.5 and current_population:
                    base_key = random.choice(current_population)
                    key_array = np.frombuffer(base_key, dtype=np.uint8).astype(np.float64)
                else:
                    key_array = np.random.randint(0, 256, self.key_size).astype(np.float64)
                
                # Add noise in null space (PCA can't see this)
                if self.null_space_bases is not None and random.random() < 0.7:
                    null_direction = self.null_space_bases[:, random.randint(0, self.null_space_bases.shape[1]-1)]
                    noise_strength = random.uniform(10, 50)
                    key_array += noise_strength * null_direction
                
                # Normalize and project
                key_normalized = (key_array - self.mean) / self.std
                projection = self.pca.transform(key_normalized.reshape(1, -1))[0]
                
                # Check distance to target blind spot
                distance = np.sqrt(np.sum((projection - target_projection)**2))
                
                if distance < best_distance:
                    best_distance = distance
                    # Convert back to bytes
                    key_array = np.clip(key_array, 0, 255).astype(np.uint8)
                    best_key = bytes(key_array)
                
                attempts += 1
            
            if best_key is not None:
                blind_spot_keys.append(best_key)
        
        return blind_spot_keys
    
    def generate_null_space_mutations(self, base_keys: List[bytes], n_mutations: int) -> List[bytes]:
        """Generate mutations along PCA null space - invisible to PCA but might matter"""
        if self.null_space_bases is None:
            return []
        
        mutated_keys = []
        
        for _ in range(n_mutations):
            # Pick a base key
            base_key = random.choice(base_keys)
            key_array = np.frombuffer(base_key, dtype=np.uint8).astype(np.float64)
            
            # Pick random null space direction
            null_dim = random.randint(0, self.null_space_bases.shape[1]-1)
            null_direction = self.null_space_bases[:, null_dim]
            
            # Mutate along null space with varying strength
            mutation_strength = random.uniform(5, 30)
            if random.random() < 0.5:
                mutation_strength *= -1  # Both directions
            
            mutated = key_array + mutation_strength * null_direction
            
            # Ensure valid byte range
            mutated = np.clip(mutated, 0, 255).astype(np.uint8)
            mutated_keys.append(bytes(mutated))
        
        return mutated_keys
    
    def get_pca_insights(self) -> dict:
        """Get insights about PCA errors and blind spots"""
        insights = {
            'total_errors_tracked': len(self.projection_errors),
            'significant_blind_spots': len(self.blind_spots),
            'avg_blind_spot_error': 0,
            'null_space_dimensions': 0,
            'error_distribution': {}
        }
        
        if self.blind_spots:
            errors = [spot['error'] for spot in self.blind_spots]
            insights['avg_blind_spot_error'] = np.mean(errors)
            
            # Error distribution
            insights['error_distribution'] = {
                'highly_overestimated': len([e for e in self.projection_errors.values() if e > 20]),
                'overestimated': len([e for e in self.projection_errors.values() if 10 < e <= 20]),
                'accurate': len([e for e in self.projection_errors.values() if -10 <= e <= 10]),
                'underestimated': len([e for e in self.projection_errors.values() if -20 <= e < -10]),
                'highly_underestimated': len([e for e in self.projection_errors.values() if e < -20])
            }
        
        if self.null_space_bases is not None:
            insights['null_space_dimensions'] = self.null_space_bases.shape[1]
        
        return insights

class SingleTargetEngine:
    """Single target adaptive hex-aware GA engine"""
    
    def __init__(self, config: SingleTargetConfig):
        self.config = config
        self.key_size = 32  # secp256k1
        self.crypto = CryptoOps()
        self.hex_manager = AdaptiveHexManager(config)
        self.atomics = SingleTargetAtomics(config)
        
        # Population storage
        self.population = []
        self.scores = []
        self.elite_keys = []
        self.elite_scores = []
        
        # Variant feedback storage
        self.variant_history = []  # Track which variants improve
        self.successful_variant_types = {}  # Count successful variant types
        
        # Topology analysis storage
        self.population_projections = None
        self.sparse_regions = []
        
        self.target_hash = None
    
    def apply_variant_feedback(self, round_num: int):
        """Apply mathematical variants and inject improving ones back"""
        if not self.config.VARIANT_FEEDBACK or round_num % self.config.VARIANT_CHECK_FREQ != 0:
            return
        
        print(f"   🔄 Applying variant feedback analysis...")
        
        improving_variants = []
        variant_improvements = {}
        
        # Test variants on top elite keys
        for i, elite_key in enumerate(self.elite_keys[:20]):
            elite_score = self.elite_scores[i]
            
            # Generate all variants
            variants = apply_key_variants(elite_key)
            
            for variant_name, variant_key in variants.items():
                # Score the variant
                variant_score = self.score_key(variant_key)
                
                # Track if it improves
                if variant_score < elite_score:
                    improvement = elite_score - variant_score
                    improving_variants.append((variant_key, variant_score, variant_name))
                    
                    # Track which variant types work
                    if variant_name not in variant_improvements:
                        variant_improvements[variant_name] = []
                    variant_improvements[variant_name].append(improvement)
        
        # Apply compound variants if enabled
        if self.config.COMPOUND_VARIANTS and improving_variants:
            print(f"   🔄 Testing compound variants...")
            compound_variants = []
            
            # Apply variants to the best improving variants
            for var_key, var_score, var_name in improving_variants[:5]:
                second_variants = apply_key_variants(var_key)
                
                for second_name, second_key in second_variants.items():
                    second_score = self.score_key(second_key)
                    
                    if second_score < var_score:
                        compound_name = f"{var_name}+{second_name}"
                        compound_variants.append((second_key, second_score, compound_name))
            
            improving_variants.extend(compound_variants)
        
        # Inject improving variants back into population
        if improving_variants:
            # Sort by score
            improving_variants.sort(key=lambda x: x[1])
            
            # Calculate how many to inject
            num_to_inject = min(
                len(improving_variants),
                int(len(self.population) * self.config.VARIANT_INJECT_RATE)
            )
            
            print(f"   ✨ Found {len(improving_variants)} improving variants, injecting {num_to_inject}")
            
            # Track successful variant types
            for _, _, variant_type in improving_variants[:num_to_inject]:
                if variant_type not in self.successful_variant_types:
                    self.successful_variant_types[variant_type] = 0
                self.successful_variant_types[variant_type] += 1
            
            # Replace worst performers with best variants
            worst_indices = sorted(range(len(self.scores)), 
                                 key=lambda i: self.scores[i], 
                                 reverse=True)[:num_to_inject]
            
            for i, (var_key, var_score, var_name) in enumerate(improving_variants[:num_to_inject]):
                idx = worst_indices[i]
                self.population[idx] = var_key
                self.scores[idx] = var_score
            
            # Log variant effectiveness
            if variant_improvements:
                print(f"   📊 Most effective variant types:")
                sorted_types = sorted(variant_improvements.items(), 
                                    key=lambda x: sum(x[1])/len(x[1]), 
                                    reverse=True)[:5]
                for vtype, improvements in sorted_types:
                    avg_improvement = sum(improvements) / len(improvements)
                    print(f"      {vtype}: avg improvement {avg_improvement:.2f}")
    
    def apply_variant_echo_chains(self, round_num: int):
        """Apply variant echo chains - compound successful transformations"""
        if not self.config.VARIANT_ECHO or round_num % 2 != 0:
            return
        
        print(f"   🔊 Exploring variant echo chains...")
        
        successful_echoes = []
        echo_stats = {}
        
        # Test echo chains on top elites
        for elite_key in self.elite_keys[:10]:
            elite_score = self.score_key(elite_key)
            
            # Try each variant type as starting point
            variants = apply_key_variants(elite_key)
            
            for variant_type, variant_key in variants.items():
                variant_score = self.score_key(variant_key)
                
                if variant_score < elite_score:  # First improvement
                    # Start echo chain
                    echo_chain = [(elite_key, elite_score, 'original')]
                    echo_chain.append((variant_key, variant_score, variant_type))
                    
                    current_key = variant_key
                    current_score = variant_score
                    
                    # Continue echoing
                    for depth in range(self.config.ECHO_DEPTH):
                        # Apply same variant type again
                        echo_variants = apply_key_variants(current_key)
                        
                        if variant_type in echo_variants:
                            echo_key = echo_variants[variant_type]
                            echo_score = self.score_key(echo_key)
                            
                            echo_chain.append((echo_key, echo_score, f"{variant_type}_x{depth+2}"))
                            
                            if echo_score < current_score:
                                # Echo improved! Continue
                                current_key = echo_key
                                current_score = echo_score
                            else:
                                # Try other variant types
                                for alt_type, alt_key in echo_variants.items():
                                    alt_score = self.score_key(alt_key)
                                    if alt_score < current_score:
                                        echo_chain.append((alt_key, alt_score, f"{variant_type}+{alt_type}"))
                                        current_key = alt_key
                                        current_score = alt_score
                                        break
                                else:
                                    break  # No improvement
                        else:
                            break  # Variant not applicable
                    
                    # If chain improved significantly
                    total_improvement = elite_score - current_score
                    if total_improvement > 5 and len(echo_chain) > 2:
                        successful_echoes.append({
                            'chain': echo_chain,
                            'improvement': total_improvement,
                            'pattern': variant_type,
                            'depth': len(echo_chain) - 1
                        })
                        
                        # Track pattern success
                        if variant_type not in echo_stats:
                            echo_stats[variant_type] = {'count': 0, 'total_improvement': 0}
                        echo_stats[variant_type]['count'] += 1
                        echo_stats[variant_type]['total_improvement'] += total_improvement
        
        # Apply successful echo patterns
        if successful_echoes:
            print(f"   ✨ Found {len(successful_echoes)} successful echo chains!")
            
            # Sort by improvement
            successful_echoes.sort(key=lambda x: x['improvement'], reverse=True)
            
            # Show best patterns
            print(f"   📊 Best echo patterns:")
            for pattern, stats in sorted(echo_stats.items(), 
                                       key=lambda x: x[1]['total_improvement'], 
                                       reverse=True)[:5]:
                avg_improvement = stats['total_improvement'] / stats['count']
                print(f"      {pattern}: {stats['count']} chains, avg improvement {avg_improvement:.1f}")
            
            # Inject best echo results
            n_inject = min(len(successful_echoes), int(len(self.population) * 0.1))
            
            for i in range(n_inject):
                echo_data = successful_echoes[i]
                # Get the final key from the chain
                final_key, final_score, _ = echo_data['chain'][-1]
                
                # Replace worst performer
                worst_idx = max(range(len(self.scores)), key=lambda i: self.scores[i])
                self.population[worst_idx] = final_key
                self.scores[worst_idx] = final_score
            
            # Store successful patterns
            self.successful_echo_chains.extend(successful_echoes[:5])
    
    def apply_topology_guided_search(self, round_num: int):
        """Search guided by variant success topology"""
        if not self.config.TOPOLOGY_TRACKING or not hasattr(self, 'variant_tracker') or not self.variant_tracker:
            return
        
        if round_num % 3 != 0:
            return
        
        print(f"   🗺️  Topology-guided search...")
        
        # Find hot zones
        hot_zones = self.variant_tracker.find_hot_zones(min_improvements=3)
        
        if hot_zones:
            print(f"   🔥 Found {len(hot_zones)} hot zones!")
            
            # Generate keys targeting hot zones
            hot_zone_keys = []
            n_per_zone = int(len(self.population) * self.config.HOT_ZONE_INJECTION / len(hot_zones))
            
            for zone in hot_zones[:5]:  # Top 5 hot zones
                print(f"      Zone: avg improvement {zone['avg_improvement']:.1f}, size {zone['size']}")
                
                # Generate keys that would land in this hot zone
                for _ in range(n_per_zone):
                    # Start with random elite
                    base_key = random.choice(self.elite_keys[:20])
                    
                    # Try to move it toward hot zone
                    attempts = 0
                    best_key = base_key
                    best_distance = float('inf')
                    
                    while attempts < 20:
                        # Apply random mutations
                        mutated = self.adaptive_mutate_key(base_key, strength=0.5)
                        
                        # Check projection distance to hot zone
                        mut_proj = self._get_simple_projection(mutated)
                        distance = np.linalg.norm(mut_proj - zone['center'])
                        
                        if distance < best_distance:
                            best_distance = distance
                            best_key = mutated
                        
                        if distance < 0.5:  # Close enough
                            break
                        
                        attempts += 1
                    
                    hot_zone_keys.append(best_key)
            
            # Inject hot zone keys
            if hot_zone_keys:
                print(f"   🎯 Injecting {len(hot_zone_keys)} hot zone targeted keys")
                
                worst_indices = sorted(range(len(self.scores)), 
                                     key=lambda i: self.scores[i], 
                                     reverse=True)[:len(hot_zone_keys)]
                
                for i, key in enumerate(hot_zone_keys):
                    idx = worst_indices[i]
                    self.population[idx] = key
                    self.scores[idx] = self.score_key(key)
        
        # Compute and follow improvement gradient
        if self.config.IMPROVEMENT_GRADIENT:
            gradient = self.variant_tracker.compute_improvement_gradient()
            
            if gradient is not None:
                print(f"   📈 Following improvement gradient")
                
                # Generate keys along gradient
                gradient_keys = []
                
                for elite in self.elite_keys[:10]:
                    elite_proj = self._get_simple_projection(elite)
                    
                    # Move along gradient
                    for step in [0.1, 0.2, 0.3, 0.5]:
                        target_proj = elite_proj + step * gradient
                        
                        # Generate key toward target
                        grad_key = self._generate_toward_projection(elite, target_proj)
                        gradient_keys.append(grad_key)
                
                # Inject gradient keys
                if gradient_keys:
                    n_inject = min(len(gradient_keys), int(len(self.population) * 0.1))
                    worst_indices = sorted(range(len(self.scores)), 
                                         key=lambda i: self.scores[i], 
                                         reverse=True)[:n_inject]
                    
                    for i, key in enumerate(gradient_keys[:n_inject]):
                        idx = worst_indices[i]
                        self.population[idx] = key
                        self.scores[idx] = self.score_key(key)
    
    def _get_simple_projection(self, key: bytes) -> np.ndarray:
        """Simple 2D projection for topology tracking"""
        # Use first 8 bytes for x, next 8 for y (simple but consistent)
        key_array = np.frombuffer(key, dtype=np.uint8)
        x = np.mean(key_array[:16])
        y = np.mean(key_array[16:])
        return np.array([x, y])
    
    def _generate_toward_projection(self, base_key: bytes, target_proj: np.ndarray) -> bytes:
        """Generate key that moves toward target projection"""
        base_proj = self._get_simple_projection(base_key)
        direction = target_proj - base_proj
        
        # Apply directional mutation
        key_array = np.frombuffer(base_key, dtype=np.uint8).copy()
        
        # Adjust first 16 bytes for x movement
        if direction[0] > 0:
            key_array[:16] = np.clip(key_array[:16] + np.random.randint(1, 10, 16), 0, 255)
        else:
            key_array[:16] = np.clip(key_array[:16] - np.random.randint(1, 10, 16), 0, 255)
        
        # Adjust next 16 bytes for y movement
        if direction[1] > 0:
            key_array[16:] = np.clip(key_array[16:] + np.random.randint(1, 10, 16), 0, 255)
        else:
            key_array[16:] = np.clip(key_array[16:] - np.random.randint(1, 10, 16), 0, 255)
        
        return bytes(key_array)
        """Analyze population topology and inject diversity into sparse regions"""
        if not self.config.TOPOLOGY_DIVERSITY or round_num % self.config.TOPOLOGY_CHECK_FREQ != 0:
            return
        
        if not HAS_SKLEARN:
            return
        
        print(f"   🗺️  Analyzing population topology...")
        
        try:
            # Prepare key matrix
            key_matrix = np.zeros((len(self.population), 32))
            for i, key in enumerate(self.population):
                key_matrix[i] = np.frombuffer(key, dtype=np.uint8)
            
            # Normalize
            key_matrix_normalized = (key_matrix - np.mean(key_matrix, axis=0)) / (np.std(key_matrix, axis=0) + 1e-8)
            
            # Perform PCA
            pca = PCA(n_components=2)
            pca_coords = pca.fit_transform(key_matrix_normalized)
            
            # Find sparse regions using simple grid method
            x_min, x_max = pca_coords[:, 0].min(), pca_coords[:, 0].max()
            y_min, y_max = pca_coords[:, 1].min(), pca_coords[:, 1].max()
            
            # Create grid
            grid_size = 10
            x_bins = np.linspace(x_min, x_max, grid_size)
            y_bins = np.linspace(y_min, y_max, grid_size)
            
            # Count population in each grid cell
            grid_counts = np.zeros((grid_size-1, grid_size-1))
            for coord in pca_coords:
                x_idx = np.searchsorted(x_bins, coord[0]) - 1
                y_idx = np.searchsorted(y_bins, coord[1]) - 1
                if 0 <= x_idx < grid_size-1 and 0 <= y_idx < grid_size-1:
                    grid_counts[x_idx, y_idx] += 1
            
            # Find empty or sparse cells
            sparse_cells = []
            for i in range(grid_size-1):
                for j in range(grid_size-1):
                    if grid_counts[i, j] < 2:  # Less than 2 keys in cell
                        x_center = (x_bins[i] + x_bins[i+1]) / 2
                        y_center = (y_bins[j] + y_bins[j+1]) / 2
                        sparse_cells.append((x_center, y_center))
            
            if sparse_cells:
                print(f"   🔍 Found {len(sparse_cells)} sparse regions")
                
                # Generate keys targeting sparse regions
                num_to_generate = int(len(self.population) * self.config.SPARSE_REGION_FILL)
                num_to_generate = min(num_to_generate, len(sparse_cells))
                
                # For each sparse region, try to generate a key that would land there
                # This is approximate - we generate random keys and check their projection
                sparse_keys = []
                attempts_per_region = 50
                
                for sparse_coord in sparse_cells[:num_to_generate]:
                    best_key = None
                    best_distance = float('inf')
                    
                    for _ in range(attempts_per_region):
                        # Generate a random key
                        test_key = self.hex_manager.generate_adaptive_key()
                        
                        # Project it
                        test_matrix = np.frombuffer(test_key, dtype=np.uint8).reshape(1, -1)
                        test_normalized = (test_matrix - np.mean(key_matrix, axis=0)) / (np.std(key_matrix, axis=0) + 1e-8)
                        test_coord = pca.transform(test_normalized)[0]
                        
                        # Check distance to target sparse region
                        distance = np.sqrt((test_coord[0] - sparse_coord[0])**2 + 
                                         (test_coord[1] - sparse_coord[1])**2)
                        
                        if distance < best_distance:
                            best_distance = distance
                            best_key = test_key
                    
                    if best_key is not None:
                        sparse_keys.append(best_key)
                
                # Inject sparse region keys
                if sparse_keys:
                    print(f"   🎯 Injecting {len(sparse_keys)} keys into sparse regions")
                    
                    # Replace worst performers
                    worst_indices = sorted(range(len(self.scores)), 
                                         key=lambda i: self.scores[i], 
                                         reverse=True)[:len(sparse_keys)]
                    
                    for i, key in enumerate(sparse_keys):
                        idx = worst_indices[i]
                        self.population[idx] = key
                        self.scores[idx] = self.score_key(key)
                        
        except Exception as e:
            print(f"   ⚠️  Topology analysis failed: {str(e)}")
    
    def score_key(self, private_key: bytes) -> int:
        try:
            self.atomics.atomic_increment_evals(1)
            hash160 = self.crypto.private_key_to_hash160(private_key)
            
            # Simple hash distance scoring (no magnetic repulsion now)
            distance = enhanced_fitness(hash160, self.target_hash)
            distance_int = int(round(distance))
            
            improved = self.atomics.try_update_global_best(distance_int, private_key)
            
            return distance_int
        except Exception:
            return 160
    
    def adaptive_mutate_key(self, key: bytes, strength: float) -> bytes:
        """UNBIASED position-aware mutation across full active range"""
        try:
            active_bytes = self.hex_manager.current_active_bytes
            max_range = self.hex_manager.get_active_range()
            
            # Convert to working integer
            key_int = int.from_bytes(key, 'big')
            if key_int > max_range:
                key_int = key_int % max_range
            key_int = max(1, key_int)
            
            mutations = []
            
            # Position-weighted byte mutations - BUT UNBIASED VALUE DISTRIBUTION
            key_bytes = list(key)
            for byte_pos in range(min(active_bytes, self.key_size)):
                position_weight = self.hex_manager.position_weights[byte_pos]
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
            
            mutations.append(bytes(key_bytes[:self.key_size]))
            
            # Integer-level mutations in FULL active range
            for i in range(4):  # More mutations
                if random.random() < strength:
                    # Scale delta by current range - MUCH LARGER DELTAS
                    delta_range = max(1000, int(max_range * strength * 0.1))  # 10% of range
                    delta = random.randint(-delta_range, delta_range)
                    new_int = max(1, min(key_int + delta, max_range))
                    mutations.append(new_int.to_bytes(self.key_size, 'big'))
            
            # Bit flips across FULL active range
            if random.random() < strength:
                max_bit = min(self.key_size * 8 - 1, active_bytes * 8 - 1)
                # Try multiple bit flips
                for _ in range(random.randint(1, 3)):
                    bit_pos = random.randint(0, max_bit)
                    new_int = key_int ^ (1 << bit_pos)
                    new_int = max(1, min(new_int, max_range))
                    mutations.append(new_int.to_bytes(self.key_size, 'big'))
            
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
                    mutations.append(new_int.to_bytes(self.key_size, 'big'))
                except:
                    pass
            
            return random.choice(mutations) if mutations else key
        
        except Exception:
            return key
    
    def evolve_individual(self, base_key: bytes) -> List[bytes]:
        """Generate candidates using adaptive hex approach"""
        candidates = []
        current_strength = self.atomics.atomic_get_all_stats()['mutation_strength']
        
        # Multiple adaptive mutations with varying strength
        for i in range(5):
            try:
                varying_strength = current_strength * (0.4 + i * 0.2)
                mutated = self.adaptive_mutate_key(base_key, varying_strength)
                candidates.append(mutated)
            except Exception:
                continue
        
        # Elite crossover with position awareness
        if len(self.elite_keys) >= 2:
            try:
                parent1, parent2 = random.sample(self.elite_keys, 2)
                child = bytearray(self.key_size)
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
        """Update elite pool - NO DIVERSITY CONSTRAINTS but reject duplicate keys"""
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
        """Inject fresh adaptive diversity to break local optima"""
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
    
    def run_optimization(self, target_hash_hex: str) -> dict:
        """Run adaptive hex GA optimization against target"""
        
        # Parse target
        try:
            self.target_hash = bytes.fromhex(target_hash_hex.replace('0x', ''))
            if len(self.target_hash) != 20:
                raise ValueError(f"Target hash must be 40 hex characters (20 bytes)")
        except Exception as e:
            return {'error': f"Invalid target hash: {e}"}
        
        with self.atomics.start_time.get_lock():
            self.atomics.start_time.value = time.time()
        
        # Initialize population with adaptive hex generation
        print(f"   Initializing {self.config.K_POOL} keys...")
        for i in range(self.config.K_POOL):
            try:
                key = self.hex_manager.generate_adaptive_key()
                score = self.score_key(key)
                self.population.append(key)
                self.scores.append(score)
            except Exception:
                continue
        
        self.update_elite_pool()
        initial_stats = self.atomics.atomic_get_all_stats()
        print(f"   Initial best: {initial_stats['best_score']} bits")
        
        # Main optimization loop
        for round_num in range(self.config.MAX_ROUNDS):
            try:
                round_start_stats = self.atomics.atomic_get_all_stats()
                
                # Show progress
                if round_num % 5 == 0:
                    print(f"   Round {round_num}/{self.config.MAX_ROUNDS} - Best: {round_start_stats['best_score']} bits")
                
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
                
                # Apply variant feedback
                self.apply_variant_feedback(round_num)
                
                # Apply variant echo chains
                self.apply_variant_echo_chains(round_num)
                
                # Apply topology-guided search
                self.apply_topology_guided_search(round_num)
                
                # Apply adaptive PCA learning
                self.apply_adaptive_pca_learning(round_num)
                
                # Analyze topology and inject diversity
                self.analyze_topology_diversity(round_num)
                
                # Adaptive range adjustment
                self.hex_manager.adapt_active_range(round_num, self.elite_scores)
                
                # Apply global weight decay every round to prevent lock-in
                self.hex_manager.apply_global_weight_decay()
                
                # Round statistics
                round_end_stats = self.atomics.atomic_get_all_stats()
                
                improved = round_end_stats['best_score'] < round_start_stats['best_score']
                if improved:
                    self.atomics.atomic_update_mutation_strength(self.config.MUTATION_DECAY)
                    print(f"   ⭐ NEW BEST: {round_end_stats['best_score']} bits at round {round_num}")
                elif round_num % 5 == 0:
                    self.atomics.atomic_update_mutation_strength(self.config.MUTATION_INCREASE)
                
                # Diversity injection on stagnation
                if round_num % 8 == 0:
                    self.inject_diversity()
                
                # Heavy weight reset if locked in (no improvements for many rounds)
                if round_num % 20 == 0 and round_end_stats['best_score'] == round_start_stats['best_score']:
                    self.hex_manager.reset_position_weights()
                
                # Early termination for excellent results
                if round_end_stats['best_score'] <= 30:
                    break
                
            except Exception as e:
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
                'curve_name': 'secp256k1',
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
                'evals_per_second': final_stats['evaluations'] / total_time if total_time > 0 else 0,
                'elite_keys': self.elite_keys,  # Store for post-mortem analysis
                'variant_feedback': {
                    'enabled': self.config.VARIANT_FEEDBACK,
                    'successful_types': dict(sorted(self.successful_variant_types.items(), 
                                                  key=lambda x: x[1], 
                                                  reverse=True)[:10]),
                    'total_successful_variants': sum(self.successful_variant_types.values())
                },
                'variant_echo': {
                    'enabled': self.config.VARIANT_ECHO,
                    'successful_chains': len(self.successful_echo_chains) if hasattr(self, 'successful_echo_chains') else 0,
                    'best_chain': self.successful_echo_chains[0] if (hasattr(self, 'successful_echo_chains') and self.successful_echo_chains) else None
                },
                'topology_tracking': {
                    'enabled': self.config.TOPOLOGY_TRACKING,
                    'hot_zones': len(self.variant_tracker.hot_zones) if (self.variant_tracker and hasattr(self.variant_tracker, 'hot_zones')) else 0,
                    'improvement_regions': len(self.variant_tracker.variant_success_regions) if (self.variant_tracker and hasattr(self.variant_tracker, 'variant_success_regions')) else 0
                }
            }
        except Exception as e:
            return {'error': str(e)}

def run_secp256k1_test():
    """Run GA test on secp256k1 with full post-mortem"""
    print("🔥 SECP256K1 GA TEST - ADVANCED WITH FULL POST-MORTEM")
    print("="*70)
    print(f"🧪 Testing GA performance on Bitcoin's elliptic curve")
    print("🔍 Full variant analysis and topology detection included")
    print("⚡ 20 rounds with adaptive hex management")
    if HAS_COINCURVE:
        print("🚀 Using coincurve for fast operations")
    else:
        print("Using ecdsa (slower)")
    print("="*70)
    
    config = SingleTargetConfig()
    
    # Generate target and true private key
    crypto = CryptoOps()
    import secrets
    
    # Generate a valid private key for secp256k1
    max_key = 0xFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFEBAAEDCE6AF48A03BBFD25E8CD0364140
    private_key_int = secrets.randbelow(max_key) + 1  # Ensure not 0
    true_private_key = private_key_int.to_bytes(32, 'big')
    
    # Generate the target hash from this private key
    target_hash = crypto.private_key_to_hash160(true_private_key)
    target_hash_hex = target_hash.hex()
    
    print(f"🎯 Generated unique target: {target_hash_hex}")
    print(f"🔑 True private key: 0x{int.from_bytes(true_private_key, 'big'):064X}")
    
    # Run GA
    engine = SingleTargetEngine(config)
    results = engine.run_optimization(target_hash_hex)
    
    # Show results
    if 'error' not in results:
        print(f"\n📊 SECP256K1 RESULTS:")
        print(f"   Best Score: {results['best_score']} bits")
        print(f"   Best Key: {results['best_key_int']}")
        print(f"   Evaluations: {results['total_evaluations']:,}")
        print(f"   Time: {results['total_time']:.1f}s")
        print(f"   Speed: {results['evals_per_second']:,.0f} evals/sec")
        print(f"   Active Bytes: {results['final_hex_stats']['current_active_bytes']}")
        print(f"   Improvement over random: {80.0 - results['best_score']:.1f} bits")
        
        # Show variant feedback info
        if 'variant_feedback' in results:
            var_info = results['variant_feedback']
            print(f"\n   🔄 VARIANT FEEDBACK RESULTS:")
            print(f"      Enabled: {var_info['enabled']}")
            print(f"      Total successful variants: {var_info['total_successful_variants']}")
            if var_info['successful_types']:
                print(f"      Most successful variant types:")
                for vtype, count in list(var_info['successful_types'].items())[:5]:
                    print(f"         {vtype}: {count} times")
        
        # Show variant echo info
        if 'variant_echo' in results and results['variant_echo']['enabled']:
            echo_info = results['variant_echo']
            print(f"\n   🔊 VARIANT ECHO RESULTS:")
            print(f"      Successful chains: {echo_info['successful_chains']}")
            if echo_info['best_chain']:
                chain = echo_info['best_chain']
                print(f"      Best chain: {chain['pattern']} x{chain['depth']}, improvement: {chain['improvement']}")
        
        # Show topology tracking info
        if 'topology_tracking' in results and results['topology_tracking']['enabled']:
            topo_info = results['topology_tracking']
            print(f"\n   🗺️  TOPOLOGY TRACKING RESULTS:")
            print(f"      Hot zones found: {topo_info['hot_zones']}")
            print(f"      Improvement regions: {topo_info['improvement_regions']}")
        
        # Show adaptive PCA info
        if 'adaptive_pca' in results and results['adaptive_pca']['enabled']:
            pca_info = results['adaptive_pca']
            if pca_info['insights']:
                insights = pca_info['insights']
                print(f"\n   🧠 ADAPTIVE PCA RESULTS:")
                print(f"      Blind spots found: {insights.get('significant_blind_spots', 0)}")
                if insights.get('avg_blind_spot_error'):
                    print(f"      Avg blind spot error: {insights['avg_blind_spot_error']:.1f}")
                print(f"      Null space dimensions: {insights.get('null_space_dimensions', 0)}")
                if insights.get('error_distribution'):
                    print(f"      Error distribution:")
                    for category, count in insights['error_distribution'].items():
                        if count > 0:
                            print(f"         {category}: {count}")
        
        # POST-MORTEM ANALYSIS
        print(f"\n🔬 POST-MORTEM PRIVATE KEY ANALYSIS:")
        
        key_analysis = analyze_curve_results_with_true_key(results, true_private_key, results['elite_keys'])
        
        print(f"   📌 True Private Key: 0x{key_analysis['true_key_int']:064X}")
        print(f"   🎯 Best Found Key:   0x{key_analysis['best_found_analysis']['key_int']:064X}")
        print(f"   📏 Distance to true: {key_analysis['best_found_analysis']['hamming_distance_bits']} bits")
        print(f"   🎲 Need {key_analysis['best_found_analysis']['power_to_true_key']} operations to reach true key")
        
        if key_analysis['best_found_analysis']['exact_match']:
            print(f"   🎉 EXACT MATCH FOUND!")
        
        print(f"\n   🏆 CLOSEST KEY FOUND (checking all variants):")
        print(f"      Key: 0x{key_analysis['closest_found']['key_int']:064X}")
        print(f"      Source: {key_analysis['closest_found']['source']}")
        print(f"      Variant: {key_analysis['closest_found']['variant_type']}")
        print(f"      Distance: {key_analysis['closest_found']['hamming_distance_bits']} bits away")
        print(f"      To reach true key: {key_analysis['closest_found']['power_to_reach_true_key']} operations")
        print(f"      Correct bits: {key_analysis['closest_found']['correct_bits']}/{key_analysis['closest_found']['key_size_bits']}")
        print(f"      Accuracy: {key_analysis['closest_found']['percentage_correct']:.1f}%")
        
        # Variant analysis table
        print(f"\n   📊 VARIANT ANALYSIS TABLE:")
        print(f"      {'Variant':<25} | {'Description':<50} | {'Best 2^x':<10} | {'Avg 2^x':<10}")
        print(f"      {'-'*25}-+-{'-'*50}-+-{'-'*10}-+-{'-'*10}")
        
        for variant in key_analysis['variant_analysis']['variant_table'][:10]:  # Show top 10
            desc = variant['description'][:50]
            best = f"2^{variant['best_distance']}"
            avg = f"2^{variant['avg_distance']:.1f}"
            print(f"      {variant['variant']:<25} | {desc:<50} | {best:<10} | {avg:<10}")
        
        print(f"\n      Total variants tested: {key_analysis['variant_analysis']['total_variants_tested']}")
        print(f"      Total keys×variants: {key_analysis['variant_analysis']['total_keys_tested']}")
        print(f"      Best variant type: {key_analysis['variant_analysis']['best_variant']}")
        
        # Show top 3 from elite
        print(f"\n   📊 TOP 3 ELITE KEYS (original only):")
        for elite_info in key_analysis['top_10_analysis'][:3]:
            print(f"      #{elite_info['rank']}: {elite_info['hamming_distance_bits']} bits away, "
                  f"need {elite_info['power_to_true_key']} to reach true key")
        
        # TOPOLOGY ANALYSIS
        best_variants = key_analysis['variant_analysis']['best_variants']
        topology = analyze_key_topology(results['elite_keys'], best_variants, true_private_key)
        
        print(f"\n🗺️ TOPOLOGY ANALYSIS:")
        print(f"   Keys analyzed: {topology['key_count']} (elite + best variants)")
        print(f"   Methods available: {', '.join(topology['available_methods'])}")
        
        if 'error' in topology:
            print(f"   ⚠️  {topology['error']}")
        else:
            if topology['detailed_results']:
                # PCA results
                if 'pca' in topology['detailed_results'] and 'error' not in topology['detailed_results']['pca']:
                    pca_res = topology['detailed_results']['pca']
                    print(f"\n   📊 PCA Results:")
                    print(f"      First 2 components explain: {pca_res['first_2_components_variance']:.1%} variance")
                    print(f"      Components for 90% variance: {pca_res['components_for_90_variance']}")
                    print(f"      Top 5 variances: {[f'{v:.1%}' for v in pca_res['top_variances']]}")
                
                # t-SNE results
                if 'tsne' in topology['detailed_results'] and 'error' not in topology['detailed_results']['tsne']:
                    tsne_res = topology['detailed_results']['tsne']
                    if 'cv' in tsne_res:
                        print(f"\n   📊 t-SNE Results:")
                        print(f"      Distance CV: {tsne_res['cv']:.2f}")
                        print(f"      Clustering: {'YES' if tsne_res['cv'] > 0.5 else 'NO'}")
                
                # UMAP results
                if 'umap' in topology['detailed_results'] and 'error' not in topology['detailed_results']['umap']:
                    umap_res = topology['detailed_results']['umap']
                    if 'aspect_ratio' in umap_res:
                        print(f"\n   📊 UMAP Results:")
                        print(f"      Aspect ratio: {umap_res['aspect_ratio']:.2f}")
                        print(f"      Density: {umap_res['density']:.2f}")
            
            print(f"\n   🔍 Structures found:")
            if topology['structures_found']:
                for structure in topology['structures_found']:
                    print(f"      - {structure}")
            else:
                print(f"      - None detected")
            
            print(f"\n   📊 Interpretation: {topology['interpretation']}")
            
            if 'plot_saved' in topology:
                print(f"   📈 Visualization saved to: {topology['plot_saved']}")
        
        # Final interpretation
        print(f"\n{'='*70}")
        print("🧪 INTERPRETATION:")
        
        if key_analysis['closest_found']['hamming_distance_bits'] < 50:
            print(f"⚠️  WARNING: GA found a key only {key_analysis['closest_found']['hamming_distance_bits']} bits away!")
            print(f"   This is {key_analysis['closest_found']['percentage_correct']:.1f}% accuracy.")
            print(f"   The variant '{key_analysis['closest_found']['variant_type']}' performed best.")
        
        if topology['clustering_detected']:
            print(f"\n🚨 STRUCTURE DETECTED: Elite keys show clustering patterns!")
            print(f"   This suggests the GA is following specific topological features.")
        
    else:
        print(f"❌ Error: {results['error']}")
    
    return results

# Main execution
if __name__ == "__main__":
    results = run_secp256k1_test()
    
    print(f"\n{'='*70}")
    print("🔬 TEST COMPLETE")
    print("="*70)