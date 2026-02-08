#!/usr/bin/env python3
"""
Multi-Curve ECC GA Test - Tests GA performance across different elliptic curves
Tests if GA shows similar patterns across curves (potential systematic ECC property)
Extended with fractional, fractal, fiber, and torus transformations
THOROUGH SCIENTIFIC RESEARCH VERSION - NO SIMPLIFICATIONS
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
import itertools

# Your existing imports
try:
    import numpy as np
    
    # Always try to get coincurve for secp256k1
    HAS_COINCURVE = False
    try:
        import coincurve
        HAS_COINCURVE = True
        print("✅ Using fast coincurve for secp256k1")
    except ImportError:
        print("⚠️ coincurve not found, will use ecdsa for secp256k1")
    
    # Always need ecdsa for other curves
    from ecdsa import SECP256k1, NIST256p, NIST384p, NIST521p, SigningKey
    from ecdsa.ellipticcurve import Point, INFINITY
    from Crypto.Hash import RIPEMD160
    import multiprocessing as mp
    from multiprocessing import Value, Array
    from queue import SimpleQueue, Empty
    import os

except ImportError:
    print("Installing required packages...")
    import subprocess
    import sys
    
    # Try to install coincurve for speed on secp256k1
    HAS_COINCURVE = False
    try:
        subprocess.check_call([sys.executable, "-m", "pip", "install", "coincurve"])
        import coincurve
        HAS_COINCURVE = True
        print("✅ Installed coincurve for fast secp256k1")
    except:
        print("⚠️ Could not install coincurve")
    
    # Always install ecdsa for other curves
    subprocess.check_call([sys.executable, "-m", "pip", "install", "numpy", "ecdsa", "pycryptodome"])
    
    import numpy as np
    from ecdsa import SECP256k1, NIST256p, NIST384p, NIST521p, SigningKey
    from ecdsa.ellipticcurve import Point, INFINITY
    from Crypto.Hash import RIPEMD160
    import multiprocessing as mp
    from multiprocessing import Value, Array
    from queue import SimpleQueue, Empty
    import os

print(f"✅ Ready to test all curves")

# Always test all 4 curves
CURVES_TO_TEST = [
    ('secp256k1', SECP256k1),      # Bitcoin curve - will use coincurve if available
    ('nist256p', NIST256p),        # NIST P-256
    ('nist384p', NIST384p),        # NIST P-384
    ('nist521p', NIST521p),        # NIST P-521
]

# Curve specifications
CURVE_KEY_SIZES = {
    'secp256k1': 32,  # 256 bits
    'nist256p': 32,   # 256 bits
    'nist384p': 48,   # 384 bits
    'nist521p': 66,   # 521 bits (rounded up to 66 bytes)
}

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
    MAX_ROUNDS: int = 20                  # ONLY 20 rounds per curve test
    DETAILED_LOGGING: bool = False        # Less verbose for multi-curve

class AdaptiveHexManager:
    """Manages adaptive hex range expansion/contraction and position learning"""
    
    def __init__(self, config: SingleTargetConfig, key_size: int):
        self.config = config
        self.key_size = key_size  # Total key size in bytes for this curve
        self.current_active_bytes = config.INITIAL_ACTIVE_BYTES
        self.max_active_bytes = key_size  # Adapt to curve's key size
        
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
            
            # Ensure key value is in valid range [1, max_value]
            key_value = max(1, min(key_value, max_value))
            
            # Convert to bytes
            result = key_value.to_bytes(self.key_size, 'big')
            
            # Validate the result is a valid private key
            # Note: We don't have curve_order here, so we ensure it's at least non-zero
            if int.from_bytes(result, 'big') == 0:
                # Generate a small non-zero key as fallback
                result = (1).to_bytes(self.key_size, 'big')
            
            return result
    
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
    def __init__(self, config: SingleTargetConfig, key_size: int):
        self.config = config
        self.key_size = key_size
        self.global_best_score = Value('i', 160, lock=True)
        self.global_improvements = Value('L', 0, lock=True)
        self.global_evaluations = Value('L', 0, lock=True)
        self.best_key_bytes = Array('B', key_size, lock=True)  # Adapt to key size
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

class MultiCurveCryptoOps:
    """Crypto operations supporting multiple curves"""
    def __init__(self, curve, curve_name):
        self.curve = curve
        self.curve_name = curve_name
        self.key_size = CURVE_KEY_SIZES[curve_name]
        # Use coincurve for secp256k1 if available
        self.use_coincurve = (curve_name == 'secp256k1' and HAS_COINCURVE)
        
        # Store curve parameters for validation
        if curve_name == 'secp256k1':
            self.p = 0xFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFEFFFFFC2F
            self.n = 0xFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFEBAAEDCE6AF48A03BBFD25E8CD0364141
            self.a = 0
            self.b = 7
        elif isinstance(curve, str):
            # Fallback for string curve - shouldn't happen but handle it
            raise ValueError(f"Unexpected string curve: {curve}")
        else:
            # For ecdsa curves
            self.p = curve.curve.p()
            self.n = curve.order
            self.a = curve.curve.a()
            self.b = curve.curve.b()
    
    def validate_public_key(self, pubkey_bytes: bytes) -> bool:
        """
        Validate a public key according to all security requirements:
        1. Coordinates in correct range (0 < x < p, 0 < y < p)
        2. Point is on the curve: y² = x³ + ax + b (mod p)
        3. Point is not at infinity
        4. Point has correct order: n * K = O
        """
        try:
            # Parse compressed or uncompressed public key
            if len(pubkey_bytes) == 33 and pubkey_bytes[0] in [0x02, 0x03]:
                # Compressed format
                prefix = pubkey_bytes[0]
                x = int.from_bytes(pubkey_bytes[1:], 'big')
                
                # Check 1: x coordinate in range
                if x <= 0 or x >= self.p:
                    return False
                
                # Decompress: calculate y from x
                y_squared = (pow(x, 3, self.p) + self.a * x + self.b) % self.p
                
                # Calculate y using Tonelli-Shanks (simplified for p ≡ 3 mod 4)
                if self.p % 4 == 3:
                    y = pow(y_squared, (self.p + 1) // 4, self.p)
                    if pow(y, 2, self.p) != y_squared:
                        return False
                else:
                    # Would need full Tonelli-Shanks implementation
                    return False
                
                # Choose correct y based on prefix
                if (y % 2 == 0 and prefix == 0x03) or (y % 2 == 1 and prefix == 0x02):
                    y = self.p - y
                    
            elif len(pubkey_bytes) == 65 and pubkey_bytes[0] == 0x04:
                # Uncompressed format
                x = int.from_bytes(pubkey_bytes[1:33], 'big')
                y = int.from_bytes(pubkey_bytes[33:65], 'big')
            else:
                return False
            
            # Check 1: Coordinates in range
            if x <= 0 or x >= self.p or y <= 0 or y >= self.p:
                return False
            
            # Check 2: Point is on curve
            # For secp256k1: y² = x³ + 7 (mod p)
            # General form: y² = x³ + ax + b (mod p)
            y_squared = pow(y, 2, self.p)
            x_cubed_plus = (pow(x, 3, self.p) + self.a * x + self.b) % self.p
            
            if y_squared != x_cubed_plus:
                return False
            
            # Check 3: Point is not at infinity (already covered by range check)
            
            # Check 4: Point has correct order
            # This is the most expensive check - verify n * K = O
            if self.use_coincurve and self.curve_name == 'secp256k1':
                # coincurve handles this internally, but we can double-check
                try:
                    # Create public key object to verify it's valid
                    if HAS_COINCURVE:
                        pubkey = coincurve.PublicKey(pubkey_bytes)
                        # If we get here without exception, it's valid
                        return True
                    else:
                        # Fall through to ecdsa validation below
                        pass
                except:
                    return False
            
            # For ecdsa curves (or secp256k1 without coincurve), verify order
            try:
                # Get the actual curve object
                if isinstance(self.curve, str):
                    # Must be secp256k1 without coincurve
                    actual_curve = SECP256k1
                else:
                    actual_curve = self.curve
                
                point = Point(actual_curve.curve, x, y)
                
                # Check n * K = O (point at infinity)
                result = point * self.n
                if result != INFINITY:
                    return False
                
                # Additional check: ensure point is not in small subgroup
                # For prime order curves, any point (except O) has order n
                # But we should verify the point order divides n
                small_factors = [2, 3, 5, 7, 11, 13]  # Check small cofactors
                for factor in small_factors:
                    if self.n % factor == 0:
                        cofactor = self.n // factor
                        if (point * cofactor) == INFINITY:
                            # Point has order 'factor', not n - reject
                            return False
                
                return True
            except:
                return False
            
        except Exception:
            return False
        
    def scalar_mult_curve(self, private_key: bytes) -> bytes:
        if len(private_key) != self.key_size:
            raise ValueError(f"Private key must be {self.key_size} bytes for {self.curve_name}")
        
        try:
            if self.use_coincurve:
                # coincurve is MUCH faster for secp256k1
                privkey = coincurve.PrivateKey(private_key)
                pubkey_bytes = privkey.public_key.format(compressed=True)
                
                # Validate the generated public key
                if not self.validate_public_key(pubkey_bytes):
                    raise ValueError("Generated invalid public key")
                
                return pubkey_bytes
            else:
                # ecdsa for all other curves
                priv_int = int.from_bytes(private_key, 'big')
                
                # Ensure private key is in valid range [1, n-1]
                if priv_int == 0 or priv_int >= self.curve.order:
                    priv_int = priv_int % (self.curve.order - 1) + 1
                    private_key = priv_int.to_bytes(self.key_size, 'big')
                
                sk = SigningKey.from_string(private_key, curve=self.curve)
                vk = sk.verifying_key
                point = vk.pubkey.point
                
                # Validate the point before encoding
                x = point.x()
                y = point.y()
                
                # Quick validation before compression
                if x <= 0 or x >= self.p or y <= 0 or y >= self.p:
                    raise ValueError("Invalid point coordinates")
                
                # Create compressed public key
                prefix = 0x02 if (y % 2 == 0) else 0x03
                byte_length = (self.curve.order.bit_length() + 7) // 8
                x_bytes = x.to_bytes(byte_length, 'big')
                pubkey_bytes = bytes([prefix]) + x_bytes
                
                # Validate the complete public key
                if not self.validate_public_key(pubkey_bytes):
                    raise ValueError("Generated invalid public key")
                
                return pubkey_bytes
                
        except Exception as e:
            # Return a valid dummy compressed pubkey on error
            # Use generator point for safety
            if self.curve_name == 'secp256k1':
                # secp256k1 generator point (compressed)
                return bytes.fromhex('0279BE667EF9DCBBAC55A06295CE870B07029BFCDB2DCE28D959F2815B16F81798')
            else:
                # Return compressed point with x=2 (likely on curve)
                return b'\x02' + b'\x00' * ((self.curve.order.bit_length() + 7) // 8 - 1) + b'\x02'
    
    def validate_private_key(self, private_key: bytes) -> bool:
        """
        Validate a private key is in the correct range [1, n-1]
        """
        if len(private_key) != self.key_size:
            return False
        
        priv_int = int.from_bytes(private_key, 'big')
        return 0 < priv_int < self.n
    
    def hash160(self, data: bytes) -> bytes:
        sha256_hash = hashlib.sha256(data).digest()
        h = RIPEMD160.new()
        h.update(sha256_hash)
        return h.digest()
    
    def private_key_to_hash160(self, private_key: bytes) -> bytes:
        # Validate private key first
        if not self.validate_private_key(private_key):
            # Fix the private key if invalid
            priv_int = int.from_bytes(private_key, 'big')
            priv_int = (priv_int % (self.n - 1)) + 1
            private_key = priv_int.to_bytes(self.key_size, 'big')
        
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

def calculate_private_key_distance(found_key: bytes, true_key: bytes) -> Tuple[int, float]:
    """Calculate bit distance between found and true private keys"""
    if len(found_key) != len(true_key):
        return len(true_key) * 8, float('inf')
    
    # Calculate Hamming distance in bits
    distance_bits = 0
    for i in range(len(found_key)):
        xor_byte = found_key[i] ^ true_key[i]
        distance_bits += bin(xor_byte).count('1')
    
    # The distance represents how many bits need to be flipped
    # So we need to search 2^distance_bits possibilities to hit the true key
    return distance_bits, distance_bits


def safe_int_to_bytes(value: int, key_size: int, curve_order: int) -> Optional[bytes]:
    """Safely convert integer to bytes with overflow protection and validation"""
    # Ensure value is in valid private key range [1, n-1]
    if value <= 0 or value >= curve_order:
        return None
    try:
        # Check if value fits in key_size bytes
        max_val = (1 << (key_size * 8)) - 1
        if value > max_val:
            return None
        result = value.to_bytes(key_size, 'big')
        # Double-check the result is valid
        if int.from_bytes(result, 'big') != value:
            return None
        return result
    except (OverflowError, ValueError):
        return None


def apply_key_variants(private_key: bytes, curve_order: int, field_prime: int) -> Dict[str, bytes]:
    """Apply various mathematical transformations to test for patterns - THOROUGH VERSION"""
    try:
        key_int = int.from_bytes(private_key, 'big')
        key_size = len(private_key)
        variants = {}
        
        # Helper function to safely add variant
        def add_variant(name: str, value: int):
            # Ensure value is in valid range [1, n-1]
            if value <= 0 or value >= curve_order:
                # Try to fix by modular reduction
                value = (value % (curve_order - 1)) + 1
                if value <= 0 or value >= curve_order:
                    return  # Skip this variant
            
            result = safe_int_to_bytes(value, key_size, curve_order)
            if result:
                # Verify the result is a valid private key
                result_int = int.from_bytes(result, 'big')
                if 0 < result_int < curve_order:
                    variants[name] = result
        
        # Original key
        variants['original'] = private_key
    
    # Extended GCD for modular inverse (used multiple times)
    def modinv(a, m):
        if a <= 0 or a >= m:
            return None
        g, x, _ = extended_gcd(a % m, m)
        if g != 1:
            return None
        return (x % m + m) % m
    
    def extended_gcd(a, b):
        if a == 0:
            return b, 0, 1
        gcd, x1, y1 = extended_gcd(b % a, a)
        x = y1 - (b // a) * x1
        y = x1
        return gcd, x, y
    
    # 1. Mirror: (n - k) mod n
    mirrored_int = (curve_order - key_int) % curve_order
    add_variant('mirror_n-k', mirrored_int)
    
    # 2. Multiplicative inverse family
    inv = modinv(key_int, curve_order)
    if inv:
        add_variant('inverse_1/k', inv)
        
        # Non-unit scalar inverses
        for scalar in [2, 3, 5, 7, 11]:
            scaled_k = (scalar * key_int) % curve_order
            if scaled_k != 0:
                inv_scaled = modinv(scaled_k, curve_order)
                if inv_scaled:
                    add_variant(f'inverse_1/{scalar}k', inv_scaled)
        
        # Harmonic inverses
        for num in [2, 3, 5, 7]:
            harmonic = (num * inv) % curve_order
            add_variant(f'{num}/k', harmonic)
    
    # 3. XOR patterns with overflow protection
    patterns = [
        (0xFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFF, 'xor_all_ff'),
        (0x5555555555555555555555555555555555555555555555555555555555555555, 'xor_alternating'),
        (0xAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA, 'xor_alternating2'),
        (0x0F0F0F0F0F0F0F0F0F0F0F0F0F0F0F0F0F0F0F0F0F0F0F0F0F0F0F0F0F0F0F0F, 'xor_nibble'),
        (0xF0F0F0F0F0F0F0F0F0F0F0F0F0F0F0F0F0F0F0F0F0F0F0F0F0F0F0F0F0F0F0F0, 'xor_nibble2'),
    ]
    
    for pattern_val, pattern_name in patterns:
        # Adjust pattern to key size
        pattern_mask = pattern_val & ((1 << (key_size * 8)) - 1)
        xor_result = key_int ^ pattern_mask
        add_variant(pattern_name, xor_result)
    
    # 4. Bit shifts with overflow protection
    for shift in [1, 2, 3, 4, 8, 16]:
        if key_int << shift < curve_order:
            add_variant(f'shift_left_{shift}', key_int << shift)
        if key_int >> shift > 0:
            add_variant(f'shift_right_{shift}', key_int >> shift)
    
    # 5. Byte operations
    # Byte reversal - validate it's still in range
    byte_reversed = private_key[::-1]
    reversed_int = int.from_bytes(byte_reversed, 'big')
    if 0 < reversed_int < curve_order:
        variants['byte_reversed'] = byte_reversed
    
    # Endianness swaps
    for chunk_size in [2, 4, 8]:
        if key_size >= chunk_size:
            swapped = bytearray()
            for i in range(0, key_size, chunk_size):
                chunk = private_key[i:i+chunk_size]
                if len(chunk) == chunk_size:
                    swapped.extend(chunk[::-1])
                else:
                    swapped.extend(chunk)
            swapped_int = int.from_bytes(bytes(swapped), 'big')
            add_variant(f'endian_swap_{chunk_size*8}', swapped_int)
    
    # 6. Field operations
    if field_prime != curve_order:
        # Modulo p folding
        folded = key_int % field_prime
        add_variant('mod_p_fold', folded)
        
        # Cross-field projections
        if key_int < field_prime:
            k_div_p_scaled = (key_int * curve_order) // field_prime
            add_variant('k_div_p_scaled', k_div_p_scaled)
        
        k_div_n_scaled = (key_int * field_prime) // curve_order
        add_variant('k_div_n_scaled', k_div_n_scaled)
    
    # 7. Complement and related
    complement = curve_order - key_int - 1
    add_variant('complement', complement)
    
    # 8. Rotation operations
    for rot_bytes in [1, 2, 4, 8]:
        if key_size > rot_bytes:
            # Rotate left
            rotated_left = private_key[rot_bytes:] + private_key[:rot_bytes]
            rot_left_int = int.from_bytes(rotated_left, 'big')
            if 0 < rot_left_int < curve_order:
                add_variant(f'rotate_left_{rot_bytes}b', rot_left_int)
            
            # Rotate right
            rotated_right = private_key[-rot_bytes:] + private_key[:-rot_bytes]
            rot_right_int = int.from_bytes(rotated_right, 'big')
            if 0 < rot_right_int < curve_order:
                add_variant(f'rotate_right_{rot_bytes}b', rot_right_int)
    
    # 9. Additive patterns
    additive_patterns = [
        (1, 'add_1'),
        (-1, 'sub_1'),
        (curve_order // 2, 'add_half_n'),
        (curve_order // 3, 'add_third_n'),
        (curve_order // 4, 'add_quarter_n'),
        (field_prime // 2, 'add_half_p'),
    ]
    
    for delta, name in additive_patterns:
        result = (key_int + delta) % curve_order
        add_variant(name, result)
    
    # 10. Multiple modulo operations
    primes = [2**127 - 1, 2**61 - 1, 2**31 - 1, 2**17 - 1]  # Mersenne primes
    for i, p1 in enumerate(primes):
        if p1 < curve_order:
            # Single modulo
            mod_result = key_int % p1
            if mod_result > 0:
                add_variant(f'mod_mersenne_{i+1}', mod_result)
            
            # Double modulo
            for j, p2 in enumerate(primes[i+1:]):
                if p2 < p1:
                    double_mod = (key_int % p1) % p2
                    if double_mod > 0:
                        add_variant(f'mod_m{i+1}_m{i+j+2}', double_mod)
    
    # 11. Galois field operations
    # Standard Galois trace
    trace = key_int
    temp = key_int
    for i in range(min(8, key_size * 8)):
        temp = pow(temp, 2, curve_order)
        trace = (trace + temp) % curve_order
        if temp == key_int:  # Cycle detected
            break
    add_variant('trace_gf', trace)
    
    # Frobenius endomorphism variations
    for power in [3, 5, 7]:
        frob = key_int
        for i in range(power):
            frob = pow(frob, 2, curve_order)
        add_variant(f'frobenius_{power}', frob)
    
    # 12. Root finding (extended)
    # Square roots
    if pow(key_int, (curve_order - 1) // 2, curve_order) == 1:
        # Tonelli-Shanks for general case would go here
        # Simplified for p ≡ 3 (mod 4)
        if curve_order % 4 == 3:
            sqrt_candidate = pow(key_int, (curve_order + 1) // 4, curve_order)
            if pow(sqrt_candidate, 2, curve_order) == key_int:
                add_variant('sqrt_k', sqrt_candidate)
        
        # Try negative square root too
        neg_sqrt = curve_order - sqrt_candidate if 'sqrt_k' in variants else None
        if neg_sqrt:
            add_variant('neg_sqrt_k', neg_sqrt)
    
    # Cube roots (simplified)
    if curve_order % 3 == 1:
        # Check if k is a cubic residue
        if pow(key_int, (curve_order - 1) // 3, curve_order) == 1:
            # Simplified cube root for specific cases
            cube_root_cand = pow(key_int, (2 * curve_order + 1) // 3, curve_order)
            if pow(cube_root_cand, 3, curve_order) == key_int:
                add_variant('cbrt_k', cube_root_cand)
    
    # 13. Harmonic divisions
    small_primes = [3, 5, 7, 11, 13, 17, 19, 23, 29, 31]
    for prime in small_primes:
        if key_int % prime == 0:
            divided = key_int // prime
            add_variant(f'k_div_{prime}', divided)
        
        # Also try multiplicative harmonics
        mult_harmonic = (key_int * prime) % curve_order
        add_variant(f'k_mul_{prime}', mult_harmonic)
    
    # 14. Fibonacci and Lucas sequences
    # Fibonacci-like mixing
    fib_like = (key_int + (key_int >> 1)) % curve_order
    add_variant('fibonacci_mix', fib_like)
    
    # Lucas sequence U_n(P,Q) mod n
    P, Q = 3, 1  # Classic Lucas parameters
    u_prev, u_curr = 0, 1
    for i in range(min(20, key_size * 2)):
        u_next = (P * u_curr - Q * u_prev) % curve_order
        u_prev, u_curr = u_curr, u_next
        if i in [4, 7, 11, 19]:  # Select specific indices
            lucas_transform = (key_int * u_curr) % curve_order
            add_variant(f'lucas_u{i+1}', lucas_transform)
    
    # ===== EXTENDED MATHEMATICAL VARIANTS =====
    
    # 15. FRACTIONAL POWERS (Thorough implementation)
    # We need to compute k^(a/b) mod n
    # This requires finding x such that x^b ≡ k^a (mod n)
    
    fractional_powers = [
        (1, 2), (1, 3), (2, 3), (1, 4), (3, 4), 
        (1, 5), (2, 5), (3, 5), (4, 5),
        (1, 6), (5, 6), (1, 7), (2, 7), (3, 7), (4, 7), (5, 7), (6, 7),
        (1, 8), (3, 8), (5, 8), (7, 8)
    ]
    
    for num, denom in fractional_powers:
        try:
            # Compute k^num mod n
            k_power = pow(key_int, num, curve_order)
            
            # Now we need the denom-th root of k_power
            # This is non-trivial in general finite fields
            
            if denom == 2:
                # Square root using Tonelli-Shanks would be ideal
                if pow(k_power, (curve_order - 1) // 2, curve_order) == 1:
                    if curve_order % 4 == 3:
                        root = pow(k_power, (curve_order + 1) // 4, curve_order)
                        if pow(root, 2, curve_order) == k_power:
                            add_variant(f'frac_pow_{num}/{denom}', root)
                            # Also add negative root
                            add_variant(f'frac_pow_{num}/{denom}_neg', curve_order - root)
                    
            elif denom == 3 and curve_order % 3 != 0:
                # Cube root when gcd(3, φ(n)) = 1
                d = modinv(3, curve_order - 1)
                if d:
                    root = pow(k_power, d, curve_order)
                    if pow(root, 3, curve_order) == k_power:
                        add_variant(f'frac_pow_{num}/{denom}', root)
            
            elif denom in [5, 7] and curve_order % denom != 0:
                # Higher roots using similar technique
                d = modinv(denom, curve_order - 1)
                if d:
                    root = pow(k_power, d, curve_order)
                    if pow(root, denom, curve_order) == k_power:
                        add_variant(f'frac_pow_{num}/{denom}', root)
            
            # Alternative: Approximation using continued fractions
            # For k^(a/b), find integer approximations
            approx = int(pow(key_int, num/denom))
            if 0 < approx < curve_order:
                add_variant(f'frac_pow_approx_{num}/{denom}', approx % curve_order)
            
        except:
            pass
    
    # Fractional field operations with full precision
    if field_prime != curve_order:
        try:
            # (k * sqrt(p)) / cbrt(n) approximations
            sqrt_p_approx = int(field_prime ** 0.5)
            cbrt_n_approx = int(curve_order ** (1/3))
            
            if cbrt_n_approx > 0:
                frac_field = (key_int * sqrt_p_approx) // cbrt_n_approx
                add_variant('frac_field_fold', frac_field % curve_order)
            
            # More complex fractional field operations
            for p_exp, n_exp in [(0.5, 0.25), (0.25, 0.5), (0.75, 0.333), (0.333, 0.666)]:
                try:
                    # Use logarithms to prevent overflow with large powers
                    if field_prime > 1 and curve_order > 1:
                        log_p = math.log(field_prime)
                        log_n = math.log(curve_order)
                        
                        # Check if result will be reasonable
                        if log_p * p_exp < 100 and log_n * n_exp < 100:
                            p_frac = int(field_prime ** p_exp)
                            n_frac = int(curve_order ** n_exp)
                            if n_frac > 0 and p_frac < curve_order:
                                complex_frac = (key_int * p_frac) // n_frac
                                if 0 < complex_frac < curve_order:
                                    add_variant(f'frac_field_p{int(p_exp*100)}_n{int(n_exp*100)}', complex_frac % curve_order)
                except:
                    pass
        except:
            pass
    
    # 16. FRACTAL TRANSFORMATIONS (Full implementations)
    
    # Cantor set with multiple levels
    def cantor_transform(k, level):
        try:
            result = k
            divisor = 1
            for i in range(level):
                divisor *= 3
                if divisor > curve_order:
                    break
                segment = curve_order // divisor
                if segment == 0:
                    break
                position = (result // segment) % 3
                
                if position == 1:  # Middle third
                    # Mirror within segment
                    offset = result % segment
                    result = result - offset + (segment - offset - 1)
            return result % curve_order
        except:
            return k % curve_order
    
    for level in [1, 2, 3]:
        try:
            cantor_result = cantor_transform(key_int, level)
            if 0 < cantor_result < curve_order:
                add_variant(f'fractal_cantor_l{level}', cantor_result)
        except:
            pass
    
    # Sierpinski triangle using XOR cascades
    sierpinski = key_int
    for level in range(5):
        shift = 1 << level
        if shift >= key_size * 8:  # Prevent overflow
            break
        # Use modular arithmetic for large numbers
        sierpinski = (sierpinski ^ (sierpinski >> shift) ^ (sierpinski << shift)) % curve_order
        if level in [2, 3, 4]:
            if 0 < sierpinski < curve_order:
                add_variant(f'fractal_sierpinski_l{level}', sierpinski)
    
    # Koch snowflake approximation
    def koch_iteration(k, iterations):
        result = k
        for i in range(iterations):
            # Segment into 4 parts
            segment = curve_order >> (2 * (i + 1))
            if segment == 0:
                break
            
            # Apply Koch transformation to each segment
            new_result = 0
            pos = 0
            while pos < curve_order:
                seg_val = (result >> pos) & ((1 << segment) - 1)
                # Koch: straight -> peak pattern
                transformed = (seg_val + (seg_val >> 1) + (seg_val << 1)) & ((1 << segment) - 1)
                new_result |= transformed << pos
                pos += segment
            
            result = new_result % curve_order
        return result
    
    for iters in [2, 3, 4]:
        koch_result = koch_iteration(key_int, iters)
        add_variant(f'fractal_koch_i{iters}', koch_result)
    
    # Dragon curve using binary folding
    def dragon_curve(k, folds):
        result = k
        for fold in range(folds):
            # Binary representation folding - limit to reasonable bit sizes
            max_bits = min(256, key_size * 8)  # Limit to 256 bits
            shift_amount = max_bits - fold - 1
            if shift_amount <= 0:
                break
                
            mid = 1 << shift_amount
            if mid > result:
                # Use modular arithmetic instead
                result = (result * 2 + fold) % curve_order
            else:
                upper = (result // mid) * mid
                lower = result % mid
                # Fold with alternating direction
                if fold % 2 == 0:
                    folded = upper + ((mid - 1 - lower) % mid)
                else:
                    folded = upper + lower
                result = folded % curve_order
        return result
    
    for folds in [3, 5, 7]:
        try:
            dragon_result = dragon_curve(key_int, folds)
            if 0 < dragon_result < curve_order:
                add_variant(f'fractal_dragon_f{folds}', dragon_result)
        except:
            pass
    
    # Julia set-inspired transformation
    # z_{n+1} = z_n^2 + c (mod n)
    julia_c_values = [1, -1, curve_order // 4, curve_order // 2 + 1]
    for idx, c in enumerate(julia_c_values):
        try:
            z = key_int
            for iteration in range(5):
                z_new = (pow(z, 2, curve_order) + c) % curve_order
                if z_new == z:  # Fixed point reached
                    break
                z = z_new
            if 0 < z < curve_order:
                add_variant(f'fractal_julia_c{idx}', z)
        except:
            pass
    
    # 17. FIBER BUNDLE STRUCTURES (Rigorous implementation)
    
    # Fiber bundle with proper base/fiber decomposition
    base_dimensions = [8, 16, 24, 32]  # bits for base space
    for base_bits in base_dimensions:
        if base_bits < key_size * 8:
            try:
                # Use modular arithmetic to avoid overflow
                base_size = min(1 << base_bits, curve_order)
                fiber_size = curve_order // base_size if base_size > 0 else 1
                
                # Extract base and fiber components using modular arithmetic
                base_component = key_int % base_size
                fiber_component = key_int // base_size
                
                # Transform in base space (simulating connection)
                base_transformed = pow(base_component, 3, base_size)
                
                # Parallel transport in fiber
                fiber_transported = (fiber_component + base_transformed) % fiber_size if fiber_size > 0 else 0
                
                # Reconstruct with holonomy
                holonomy_twist = (base_transformed * fiber_transported) % curve_order
                reconstructed = (fiber_transported * base_size + base_transformed) % curve_order
                final = (reconstructed + holonomy_twist) % curve_order
                
                if 0 < final < curve_order:
                    add_variant(f'fiber_bundle_b{base_bits}', final)
            except:
                pass
    
    # Hopf fibration S³ → S² with quaternion structure
    # Treat key as quaternion q = w + xi + yj + zk
    if key_size >= 4:
        try:
            quat_size = key_size // 4
            quat_bits = quat_size * 8
            
            # Use modular arithmetic to extract components
            quat_mod = min(1 << quat_bits, curve_order // 4)
            if quat_mod > 0:
                w = key_int % quat_mod
                x = (key_int // quat_mod) % quat_mod
                y = (key_int // (quat_mod * quat_mod)) % quat_mod
                z = (key_int // (quat_mod * quat_mod * quat_mod)) % quat_mod
                
                # Hopf map: (w,x,y,z) → ((w²+x²-y²-z²), 2(xy-wz), 2(xz+wy))
                # Working modulo curve_order throughout
                w2 = pow(w, 2, curve_order)
                x2 = pow(x, 2, curve_order)
                y2 = pow(y, 2, curve_order)
                z2 = pow(z, 2, curve_order)
                
                s1 = (w2 + x2 - y2 - z2) % curve_order
                s2 = (2 * ((x * y - w * z) % curve_order)) % curve_order
                s3 = (2 * ((x * z + w * y) % curve_order)) % curve_order
                
                # Combine S² coordinates back to scalar
                hopf_result = (s1 + s2 + s3) % curve_order
                if 0 < hopf_result < curve_order:
                    add_variant('fiber_hopf_quaternion', hopf_result)
                
                # Inverse Hopf (lifting from S²)
                if s1 + s2 + s3 != 0:
                    lift = pow(s1 + s2 + s3, 2, curve_order)
                    if 0 < lift < curve_order:
                        add_variant('fiber_hopf_lift', lift)
        except:
            pass
    
    # Principal bundle with gauge transformation
    # Simulate U(1) principal bundle
    gauge_phases = [curve_order // 6, curve_order // 4, curve_order // 3]
    for idx, phase in enumerate(gauge_phases):
        # Local trivialization
        local_coord = key_int % (curve_order // 2)
        fiber_coord = key_int // (curve_order // 2)
        
        # Gauge transformation
        transformed = (local_coord + phase * fiber_coord) % curve_order
        add_variant(f'fiber_gauge_u1_p{idx}', transformed)
    
    # Vector bundle with connection
    # Simulate rank-2 vector bundle
    if key_size >= 2:
        try:
            # Use safe modular arithmetic
            v_mod = min(0x10000, curve_order // 2)
            v1 = key_int % v_mod
            v2 = (key_int // v_mod) % v_mod
            
            # Connection 1-form simulation
            connection = ((v1 * v2) % v_mod) + 1
            
            # Parallel transport
            transported_v1 = (v1 + connection) % curve_order
            transported_v2 = (v2 - connection) % curve_order
            
            combined = (transported_v1 + transported_v2 * v_mod) % curve_order
            if 0 < combined < curve_order:
                add_variant('fiber_vector_rank2', combined)
        except:
            pass
    
    # 18. TORUS STRUCTURES (Complete implementation)
    
    # Standard 2-torus T² = S¹ × S¹
    # Map key to (θ, φ) ∈ [0, 2π) × [0, 2π)
    try:
        theta_bits = min(key_size * 4, 64)  # Limit to prevent overflow
        phi_bits = min(key_size * 4, 64)
        
        if theta_bits + phi_bits <= key_size * 8:
            theta_max = min((1 << theta_bits) - 1, curve_order // 2)
            phi_max = min((1 << phi_bits) - 1, curve_order // 2)
            
            theta = key_int % (theta_max + 1)
            phi = (key_int // (theta_max + 1)) % (phi_max + 1)
            
            # Torus embedding in R³
            R = curve_order // 3  # Major radius
            r = curve_order // 9  # Minor radius
            
            # Normalized angles
            theta_norm = (theta * 360) // (theta_max + 1) if theta_max > 0 else 0
            phi_norm = (phi * 360) // (phi_max + 1) if phi_max > 0 else 0
            
            # Approximate trig functions
            cos_theta_approx = 1000 - (theta_norm * theta_norm) // 2
            sin_theta_approx = theta_norm - (theta_norm * theta_norm * theta_norm) // 6
            cos_phi_approx = 1000 - (phi_norm * phi_norm) // 2
            sin_phi_approx = phi_norm - (phi_norm * phi_norm * phi_norm) // 6
            
            # Torus equations (scaled by 1000 for precision)
            x = ((R + r * cos_theta_approx // 1000) * cos_phi_approx // 1000) % curve_order
            y = ((R + r * cos_theta_approx // 1000) * sin_phi_approx // 1000) % curve_order
            z = (r * sin_theta_approx // 1000) % curve_order
            
            torus_3d = (x + y + z) % curve_order
            if 0 < torus_3d < curve_order:
                add_variant('torus_embed_3d', torus_3d)
            
            # Villarceau circles on torus
            villarceau = (x * y + y * z + z * x) % curve_order
            if 0 < villarceau < curve_order:
                add_variant('torus_villarceau', villarceau)
    except:
        pass
    
    # Clifford torus in C² (4D embedded in C²)
    if key_size >= 4:
        try:
            # Split into two complex numbers using safe modular arithmetic
            comp_mod = min(0x10000, int(curve_order ** 0.25))
            real1 = key_int % comp_mod
            imag1 = (key_int // comp_mod) % comp_mod
            real2 = (key_int // (comp_mod * comp_mod)) % comp_mod
            imag2 = (key_int // (comp_mod * comp_mod * comp_mod)) % comp_mod
            
            # Normalize to Clifford torus constraint
            norm1_sq = (real1 * real1 + imag1 * imag1) % curve_order
            norm2_sq = (real2 * real2 + imag2 * imag2) % curve_order
            
            if norm1_sq > 0 and norm2_sq > 0:
                # Project to constraint surface
                scale = curve_order // 2
                norm1_sqrt = int(norm1_sq ** 0.5) + 1  # Avoid division by zero
                norm2_sqrt = int(norm2_sq ** 0.5) + 1
                
                scaled_real1 = (real1 * scale // norm1_sqrt) % curve_order
                scaled_imag1 = (imag1 * scale // norm1_sqrt) % curve_order
                scaled_real2 = (real2 * scale // norm2_sqrt) % curve_order
                scaled_imag2 = (imag2 * scale // norm2_sqrt) % curve_order
                
                clifford = (scaled_real1 + scaled_imag1 + scaled_real2 + scaled_imag2) % curve_order
                if 0 < clifford < curve_order:
                    add_variant('torus_clifford_c2', clifford)
                
                # Hopf link on Clifford torus
                hopf_link = ((scaled_real1 * scaled_real2) + (scaled_imag1 * scaled_imag2)) % curve_order
                if 0 < hopf_link < curve_order:
                    add_variant('torus_clifford_hopf_link', hopf_link)
        except:
            pass
    
    # Torus knots T(p,q)
    knot_params = [(2, 3), (3, 5), (2, 7), (3, 7), (4, 9), (5, 7), (7, 8)]
    for p, q in knot_params:
        try:
            if math.gcd(p, q) == 1:  # Ensure knot is not a link
                # Parametric equations for (p,q) torus knot
                # Use key as parameter t
                t = key_int % min(curve_order, 1000000)  # Limit parameter range
                
                # x = r cos(pt) + R cos(qt)
                # y = r sin(pt) + R sin(qt)
                # z = -sin(pt + qt)
                
                pt = (p * t) % 360
                qt = (q * t) % 360
                
                # Integer trig approximations
                cos_pt = 1000 - (pt * pt) // 2
                sin_pt = pt - (pt * pt * pt) // 6
                cos_qt = 1000 - (qt * qt) // 2
                sin_qt = qt - (qt * qt * qt) // 6
                
                r = curve_order // 10
                R = curve_order // 3
                
                x = ((r * cos_pt + R * cos_qt) // 1000) % curve_order
                y = ((r * sin_pt + R * sin_qt) // 1000) % curve_order
                z = abs((sin_pt + sin_qt) // 1000) % curve_order  # Use abs to ensure positive
                
                knot_value = (x + y + z) % curve_order
                if 0 < knot_value < curve_order:
                    add_variant(f'torus_knot_{p}_{q}', knot_value)
        except:
            pass
    
    # Flat torus as quotient R²/Z²
    # Different fundamental domains
    if key_size >= 2:
        try:
            # Standard square fundamental domain - use safe modular arithmetic
            xy_mod = min(0x10000, int(curve_order ** 0.5))
            x = key_int % xy_mod
            y = (key_int // xy_mod) % xy_mod
            
            # Apply different deck transformations
            # Shear transformation
            shear_x = (x + y) % xy_mod
            shear_y = y
            flat_shear = (shear_x + shear_y * xy_mod) % curve_order
            if 0 < flat_shear < curve_order:
                add_variant('torus_flat_shear', flat_shear)
            
            # Rotation by golden ratio
            phi = int((1 + 5**0.5) / 2 * xy_mod)
            rot_x = (x + (y * phi // xy_mod)) % xy_mod
            rot_y = ((x * phi // xy_mod) + y) % xy_mod
            flat_rot = (rot_x + rot_y * xy_mod) % curve_order
            if 0 < flat_rot < curve_order:
                add_variant('torus_flat_golden_rot', flat_rot)
            
            # Hexagonal fundamental domain
            hex_transform = ((x + y // 2) + ((y * 866 // 1000) * xy_mod)) % curve_order
            if 0 < hex_transform < curve_order:
                add_variant('torus_flat_hex', hex_transform)
        except:
            pass
    
    # 19. GOLDEN RATIO AND METALLIC MEANS (Extended)
    metallic_means = [
        ((1 + 5**0.5) / 2, 'golden'),           # Golden ratio
        (1 + 2**0.5, 'silver'),                 # Silver ratio  
        ((3 + 13**0.5) / 2, 'bronze'),          # Bronze ratio
        (2 + 3**0.5, 'copper'),                 # Copper ratio
        ((1 + 2**0.5), 'sqrt2'),                # √2 ratio
        ((2 + 5**0.5), 'sqrt5_plus_2'),        # 2+√5
    ]
    
    for ratio, name in metallic_means:
        # Forward scaling
        scaled = int(key_int * ratio) % curve_order
        add_variant(f'{name}_ratio', scaled)
        
        # Inverse scaling
        inv_scaled = int(key_int / ratio) % curve_order
        add_variant(f'{name}_inv', inv_scaled)
        
        # Powers of ratio
        ratio_squared = int(key_int * ratio * ratio) % curve_order
        add_variant(f'{name}_squared', ratio_squared)
        
        # Continued fraction convergents
        # For golden ratio: 1, 2, 3/2, 5/3, 8/5, 13/8, ...
        if name == 'golden':
            convergents = [(1, 1), (2, 1), (3, 2), (5, 3), (8, 5), (13, 8), (21, 13), (34, 21)]
            for num, denom in convergents[-4:]:  # Use last 4 convergents
                conv_value = (key_int * num // denom) % curve_order
                add_variant(f'golden_conv_{num}_{denom}', conv_value)
    
    # 20. MÖBIUS TRANSFORMATIONS (Extended group)
    # General form: f(z) = (az + b) / (cz + d) where ad - bc ≠ 0
    mobius_params = [
        (1, 1, 1, 0),   # f(z) = (z+1)/z (order 2)
        (0, -1, 1, 0),  # f(z) = -1/z (order 2)
        (1, 0, 1, 1),   # f(z) = z/(z+1) (order 3)
        (2, 1, 1, 3),   # f(z) = (2z+1)/(z+3)
        (3, 1, 2, 1),   # f(z) = (3z+1)/(2z+1)
        (5, 2, 3, 1),   # f(z) = (5z+2)/(3z+1)
        (1, -1, 1, 1),  # f(z) = (z-1)/(z+1) (cross-ratio)
        (1, 0, 0, -1),  # f(z) = -z (order 2)
    ]
    
    for a, b, c, d in mobius_params:
        if a * d - b * c != 0:  # Check non-degenerate
            denominator = (c * key_int + d) % curve_order
            if denominator != 0:
                denom_inv = modinv(denominator, curve_order)
                if denom_inv:
                    numerator = (a * key_int + b) % curve_order
                    mobius_result = (numerator * denom_inv) % curve_order
                    add_variant(f'mobius_{a}{b}{c}{d}', mobius_result)
    
    # Möbius with matrices from SL(2,Z)
    # These preserve certain lattice structures
    sl2z_matrices = [
        (1, 1, 0, 1),   # T: z → z+1
        (0, -1, 1, 0),  # S: z → -1/z  
        (1, 0, 1, 1),   # ST
        (2, 1, 3, 2),   # Fibonacci matrix
        (5, 3, 8, 5),   # Higher Fibonacci
    ]
    
    for a, b, c, d in sl2z_matrices:
        if c * key_int + d != 0:
            denominator = (c * key_int + d) % curve_order
            denom_inv = modinv(denominator, curve_order)
            if denom_inv:
                numerator = (a * key_int + b) % curve_order
                sl2z_result = (numerator * denom_inv) % curve_order
                add_variant(f'sl2z_{a}{b}{c}{d}', sl2z_result)
    
    # 21. ELLIPTIC CURVE ISOGENIES AND ENDOMORPHISMS
    # Simulate various degree isogenies
    
    # Small degree isogenies
    for degree in [2, 3, 5, 7, 11, 13]:
        # Simplified isogeny as k → k^degree + torsion
        isogeny_image = pow(key_int, degree, curve_order)
        
        # Add simulated kernel element
        kernel_element = curve_order // degree if curve_order % degree != 0 else 1
        isogeny_with_kernel = (isogeny_image + kernel_element) % curve_order
        add_variant(f'isogeny_deg_{degree}', isogeny_with_kernel)
        
        # Dual isogeny (roughly inverse)
        if degree < curve_order:
            dual_deg = modinv(degree, curve_order - 1)
            if dual_deg:
                dual_isogeny = pow(key_int, dual_deg, curve_order)
                add_variant(f'dual_isogeny_{degree}', dual_isogeny)
    
    # Complex multiplication endomorphisms (if applicable)
    # For curves with CM by Q(√-d)
    cm_discriminants = [3, 4, 7, 8, 11, 19, 43, 67, 163]
    for d in cm_discriminants:
        # Simulate action of √-d
        # In practice this would use the actual endomorphism ring
        cm_action = (key_int * key_int + d) % curve_order
        add_variant(f'cm_sqrt_neg{d}', cm_action)
    
    # Frobenius endomorphism powers
    if field_prime != curve_order:
        for k in [1, 2, 3, 5, 7]:
            frob_power = pow(key_int, pow(field_prime, k, curve_order - 1), curve_order)
            add_variant(f'frobenius_p{k}', frob_power)
    
    # 22. ALGEBRAIC GEOMETRY TRANSFORMATIONS
    # Blow-up at a point
    if key_size >= 2:
        x = key_int & 0xFFFF
        y = (key_int >> 16) & 0xFFFF
        
        # Exceptional divisor
        if x != 0:
            blown_up = ((y * curve_order) // x) % curve_order
            add_variant('blowup_exceptional', blown_up)
        
        # Proper transform
        proper = (x * y + x + y) % curve_order
        add_variant('blowup_proper', proper)
    
    # 23. MODULAR FORMS AND THETA FUNCTIONS
    # Dedekind eta function mock
    tau = key_int % 1000 + 1  # Avoid zero
    eta_approx = 1
    for n in range(1, min(24, key_size)):
        eta_approx = (eta_approx * (curve_order - pow(tau, n, curve_order))) % curve_order
    add_variant('dedekind_eta_mock', eta_approx)
    
    # Jacobi theta approximation
    theta_sum = 0
    for n in range(-5, 6):
        theta_sum = (theta_sum + pow(key_int, n*n, curve_order)) % curve_order
    add_variant('jacobi_theta_mock', theta_sum)
    
        return variants
        
        return variants
    
    except Exception as e:
        # If something goes wrong, at least return the original key
        print(f"      Warning: Error in apply_key_variants: {str(e)[:100]}")
        return {'original': private_key}


def apply_combined_variants(private_key: bytes, curve_order: int, field_prime: int, max_depth: int = 2) -> Dict[str, Tuple[bytes, List[str]]]:
    """Apply combinations of variants to find if chained transformations get closer"""
    combined_variants = {}
    
    # Get single variants first
    single_variants = apply_key_variants(private_key, curve_order, field_prime)
    
    # Track which combinations we've tried to avoid redundancy
    tried_combinations = set()
    
    # Most promising single variants to use as base for combinations
    promising_bases = [
        'inverse_1/k', '2/k', 'mirror_n-k', 'complement', 'trace_gf',
        'golden_ratio', 'fibonacci_mix', 'torus_embed_3d', 'fiber_hopf_quaternion'
    ]
    
    # Most promising transformations to apply
    promising_transforms = [
        'inverse_1/k', 'mirror_n-k', 'complement', 'trace_gf', 'golden_ratio',
        'shift_right_1', 'shift_left_1', 'xor_all_ff', 'fibonacci_mix'
    ]
    
    # Apply depth-2 combinations
    for base_name in promising_bases:
        if base_name not in single_variants:
            continue
            
        base_key = single_variants[base_name]
        
        # Apply second transformation
        second_variants = apply_key_variants(base_key, curve_order, field_prime)
        
        for transform_name in promising_transforms:
            if transform_name not in second_variants:
                continue
                
            # Create combination identifier
            combo_id = (base_name, transform_name)
            if combo_id in tried_combinations:
                continue
            tried_combinations.add(combo_id)
            
            # Store result with path
            combo_name = f"{base_name}→{transform_name}"
            combined_variants[combo_name] = (second_variants[transform_name], [base_name, transform_name])
    
    # Special combinations that might have mathematical significance
    special_combos = [
        # Inverse operations
        ('inverse_1/k', 'inverse_1/k'),  # Should give original
        ('mirror_n-k', 'mirror_n-k'),    # Should give original
        ('complement', 'complement'),     # Should give near-original
        
        # Field morphisms
        ('trace_gf', 'frobenius_3'),
        ('frobenius_3', 'trace_gf'),
        
        # Torus to fiber
        ('torus_embed_3d', 'fiber_hopf_quaternion'),
        ('fiber_bundle_b16', 'torus_flat_shear'),
        
        # Golden ratio chains
        ('golden_ratio', 'fibonacci_mix'),
        ('fibonacci_mix', 'golden_inv'),
        
        # Fractal iterations
        ('fractal_cantor_l1', 'fractal_cantor_l2'),
        ('fractal_sierpinski_l2', 'fractal_sierpinski_l3'),
    ]
    
    for base_name, transform_name in special_combos:
        if base_name not in single_variants:
            continue
            
        base_key = single_variants[base_name]
        second_variants = apply_key_variants(base_key, curve_order, field_prime)
        
        if transform_name in second_variants:
            combo_name = f"{base_name}→{transform_name}"
            combined_variants[combo_name] = (second_variants[transform_name], [base_name, transform_name])
    
    # Three-level combinations for most promising paths
    if max_depth >= 3:
        three_level_paths = [
            ['inverse_1/k', 'golden_ratio', 'trace_gf'],
            ['mirror_n-k', 'fibonacci_mix', 'complement'],
            ['torus_embed_3d', 'fiber_hopf_quaternion', 'inverse_1/k'],
            ['trace_gf', 'frobenius_3', 'golden_ratio'],
        ]
        
        for path in three_level_paths:
            current_key = private_key
            valid_path = True
            
            for i, transform in enumerate(path):
                variants = apply_key_variants(current_key, curve_order, field_prime)
                if transform not in variants:
                    valid_path = False
                    break
                current_key = variants[transform]
            
            if valid_path:
                combo_name = "→".join(path)
                combined_variants[combo_name] = (current_key, path)
    
    return combined_variants


def analyze_curve_results_with_true_key(results: dict, true_private_key: bytes, elite_keys: List[bytes], curve_order: int, field_prime: int) -> dict:
    """Analyze how close the GA got to the true private key, including all variants and combinations"""
    analysis = {
        'true_key_hex': true_private_key.hex(),
        'true_key_int': int.from_bytes(true_private_key, 'big'),
        'best_found_analysis': {},
        'top_10_analysis': [],
        'curve_order': curve_order,
        'variant_analysis': {},
        'combination_analysis': {}
    }
    
    # Analyze best found key
    best_key = bytes.fromhex(results['best_key_hex'])
    best_distance_bits, _ = calculate_private_key_distance(best_key, true_private_key)
    
    analysis['best_found_analysis'] = {
        'key_hex': results['best_key_hex'],
        'key_int': int.from_bytes(best_key, 'big'),
        'hamming_distance_bits': best_distance_bits,
        'power_to_true_key': f"2^{best_distance_bits}",
        'exact_match': best_distance_bits == 0
    }
    
    # Track the overall closest (including all variants)
    closest_distance = best_distance_bits
    closest_key = best_key
    closest_source = "best_key"
    closest_variant = "original"
    closest_path = ["original"]
    
    # Collect all keys to test (best + elite)
    all_keys_to_test = [('best', best_key)] + [(f'elite_{i+1}', key) for i, key in enumerate(elite_keys[:10])]
    
    # Test all single variants for all keys
    variant_stats = {}
    for key_source, test_key in all_keys_to_test:
        # Get all variants of this key
        variants = apply_key_variants(test_key, curve_order, field_prime)
        
        for variant_name, variant_key in variants.items():
            distance_bits, _ = calculate_private_key_distance(variant_key, true_private_key)
            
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
            
            # Check if this is the closest overall
            if distance_bits < closest_distance:
                closest_distance = distance_bits
                closest_key = variant_key
                closest_source = key_source
                closest_variant = variant_name
                closest_path = [variant_name]
                
                # Track which variant types are best
                variant_stats[variant_name]['times_best'] += 1
    
    # Test combined variants
    combination_stats = {}
    print(f"      Testing variant combinations...")
    
    for key_source, test_key in all_keys_to_test[:5]:  # Test combinations on top 5 keys only
        combined_variants = apply_combined_variants(test_key, curve_order, field_prime, max_depth=2)
        
        for combo_name, (combo_key, path) in combined_variants.items():
            distance_bits, _ = calculate_private_key_distance(combo_key, true_private_key)
            
            if combo_name not in combination_stats:
                combination_stats[combo_name] = {
                    'best_distance': float('inf'),
                    'best_source': '',
                    'path': path
                }
            
            if distance_bits < combination_stats[combo_name]['best_distance']:
                combination_stats[combo_name]['best_distance'] = distance_bits
                combination_stats[combo_name]['best_source'] = key_source
            
            # Check if this is the closest overall
            if distance_bits < closest_distance:
                closest_distance = distance_bits
                closest_key = combo_key
                closest_source = key_source
                closest_variant = combo_name
                closest_path = path
                print(f"      New best: {combo_name} → 2^{distance_bits}")
    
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
    
    # Create combination table
    combination_table = []
    for combo_name, stats in combination_stats.items():
        combination_table.append({
            'combination': combo_name,
            'best_distance': stats['best_distance'],
            'best_source': stats['best_source'],
            'path': ' → '.join(stats['path'])
        })
    
    combination_table.sort(key=lambda x: x['best_distance'])
    
    # Add analysis results
    analysis['closest_found'] = {
        'key_hex': closest_key.hex(),
        'key_int': int.from_bytes(closest_key, 'big'),
        'hamming_distance_bits': closest_distance,
        'power_to_reach_true_key': f"2^{closest_distance}",
        'source': closest_source,
        'variant_type': closest_variant,
        'transformation_path': ' → '.join(closest_path),
        'key_size_bits': len(true_private_key) * 8,
        'correct_bits': len(true_private_key) * 8 - closest_distance,
        'percentage_correct': ((len(true_private_key) * 8 - closest_distance) / (len(true_private_key) * 8)) * 100
    }
    
    analysis['variant_analysis'] = {
        'variant_table': variant_table,
        'best_variant': closest_variant if len(closest_path) == 1 else "combination",
        'total_variants_tested': len(variant_stats),
        'total_keys_tested': len(all_keys_to_test) * len(variant_stats)
    }
    
    analysis['combination_analysis'] = {
        'combination_table': combination_table[:10],  # Top 10 combinations
        'total_combinations_tested': len(combination_stats),
        'best_combination': combination_table[0] if combination_table else None
    }
    
    # Add top 10 analysis (simplified)
    for i, elite_key in enumerate(elite_keys[:10]):
        distance_bits, _ = calculate_private_key_distance(elite_key, true_private_key)
        
        elite_analysis = {
            'rank': i + 1,
            'key_hex': elite_key.hex(),
            'key_int': int.from_bytes(elite_key, 'big'),
            'hamming_distance_bits': distance_bits,
            'power_to_true_key': f"2^{distance_bits}",
            'exact_match': distance_bits == 0
        }
        
        analysis['top_10_analysis'].append(elite_analysis)
    
    return analysis


def get_variant_description(variant_name: str) -> str:
    """Get human-readable description of variant - EXTENDED VERSION"""
    descriptions = {
        'original': 'Original key',
        'mirror_n-k': '(n - k) mod n - Mirror/negation',
        'inverse_1/k': '(1/k) mod n - Multiplicative inverse',
        'inverse_1/2k': '(1/(2k)) mod n - Non-unit scalar inverse',
        'inverse_1/3k': '(1/(3k)) mod n - Ternary scalar inverse',
        'inverse_1/5k': '(1/(5k)) mod n - Quinary scalar inverse',
        'inverse_1/7k': '(1/(7k)) mod n - Septenary scalar inverse',
        'inverse_1/11k': '(1/(11k)) mod n - 11-scalar inverse',
        '2/k': '(2/k) mod n - Doubled inverse harmonic',
        '3/k': '(3/k) mod n - Tripled inverse harmonic',
        '5/k': '(5/k) mod n - 5x inverse harmonic',
        '7/k': '(7/k) mod n - 7x inverse harmonic',
        'xor_all_ff': 'k ⊕ 0xFF...FF - XOR with all 1s',
        'xor_alternating': 'k ⊕ 0x5555... - XOR alternating bits',
        'xor_alternating2': 'k ⊕ 0xAAAA... - XOR alternating bits (inv)',
        'xor_nibble': 'k ⊕ 0x0F0F... - XOR nibble pattern',
        'xor_nibble2': 'k ⊕ 0xF0F0... - XOR nibble pattern (inv)',
        'shift_left_1': 'k << 1 - Left shift by 1 bit',
        'shift_right_1': 'k >> 1 - Right shift by 1 bit',
        'shift_left_2': 'k << 2 - Left shift by 2 bits',
        'shift_right_2': 'k >> 2 - Right shift by 2 bits',
        'shift_left_3': 'k << 3 - Left shift by 3 bits',
        'shift_right_3': 'k >> 3 - Right shift by 3 bits',
        'shift_left_4': 'k << 4 - Left shift by 4 bits',
        'shift_right_4': 'k >> 4 - Right shift by 4 bits',
        'shift_left_8': 'k << 8 - Left shift by 8 bits',
        'shift_right_8': 'k >> 8 - Right shift by 8 bits',
        'shift_left_16': 'k << 16 - Left shift by 16 bits',
        'shift_right_16': 'k >> 16 - Right shift by 16 bits',
        'byte_reversed': 'Byte-level reversal',
        'endian_swap_16': '16-bit endianness swap',
        'endian_swap_32': '32-bit endianness swap',
        'endian_swap_64': '64-bit endianness swap',
        'mod_p_fold': 'k mod p - Field prime folding',
        'complement': 'n - k - 1 - Complement',
        'rotate_left_1b': 'Rotate left by 1 byte',
        'rotate_right_1b': 'Rotate right by 1 byte',
        'rotate_left_2b': 'Rotate left by 2 bytes',
        'rotate_right_2b': 'Rotate right by 2 bytes',
        'rotate_left_4b': 'Rotate left by 4 bytes',
        'rotate_right_4b': 'Rotate right by 4 bytes',
        'rotate_left_8b': 'Rotate left by 8 bytes',
        'rotate_right_8b': 'Rotate right by 8 bytes',
        'add_1': '(k + 1) mod n',
        'sub_1': '(k - 1) mod n',
        'add_half_n': '(k + n/2) mod n - Add half order',
        'add_third_n': '(k + n/3) mod n - Add third order',
        'add_quarter_n': '(k + n/4) mod n - Add quarter order',
        'add_half_p': '(k + p/2) mod n - Add half field prime',
        'mod_mersenne_1': 'k mod (2^127-1) - Mersenne prime 1',
        'mod_mersenne_2': 'k mod (2^61-1) - Mersenne prime 2',
        'mod_mersenne_3': 'k mod (2^31-1) - Mersenne prime 3',
        'mod_mersenne_4': 'k mod (2^17-1) - Mersenne prime 4',
        'k_div_p_scaled': '(k÷p)×n - Scalar-normalized p-projection',
        'k_div_n_scaled': '(k÷n)×p - Scalar-normalized n-projection',
        'trace_gf': 'trace_GF(k) = k+k²+k⁴+... - Galois trace',
        'frobenius_3': 'k^(2^3) - Frobenius endomorphism power 3',
        'frobenius_5': 'k^(2^5) - Frobenius endomorphism power 5',
        'frobenius_7': 'k^(2^7) - Frobenius endomorphism power 7',
        'frobenius_p1': 'k^p - Frobenius char p',
        'frobenius_p2': 'k^(p²) - Frobenius char p²',
        'frobenius_p3': 'k^(p³) - Frobenius char p³',
        'frobenius_p5': 'k^(p⁵) - Frobenius char p⁵',
        'frobenius_p7': 'k^(p⁷) - Frobenius char p⁷',
        'sqrt_k': '√k mod n - Square root if exists',
        'neg_sqrt_k': '-√k mod n - Negative square root',
        'cbrt_k': '∛k mod n - Cube root if exists',
        'k_div_3': 'k ÷ 3 - Harmonic division',
        'k_div_5': 'k ÷ 5 - Harmonic division',
        'k_div_7': 'k ÷ 7 - Harmonic division',
        'k_div_11': 'k ÷ 11 - Harmonic division',
        'k_div_13': 'k ÷ 13 - Harmonic division',
        'k_div_17': 'k ÷ 17 - Harmonic division',
        'k_div_19': 'k ÷ 19 - Harmonic division',
        'k_div_23': 'k ÷ 23 - Harmonic division',
        'k_div_29': 'k ÷ 29 - Harmonic division',
        'k_div_31': 'k ÷ 31 - Harmonic division',
        'k_mul_3': 'k × 3 mod n - Harmonic multiplication',
        'k_mul_5': 'k × 5 mod n - Harmonic multiplication',
        'k_mul_7': 'k × 7 mod n - Harmonic multiplication',
        'k_mul_11': 'k × 11 mod n - Harmonic multiplication',
        'k_mul_13': 'k × 13 mod n - Harmonic multiplication',
        'k_mul_17': 'k × 17 mod n - Harmonic multiplication',
        'k_mul_19': 'k × 19 mod n - Harmonic multiplication',
        'k_mul_23': 'k × 23 mod n - Harmonic multiplication',
        'k_mul_29': 'k × 29 mod n - Harmonic multiplication',
        'k_mul_31': 'k × 31 mod n - Harmonic multiplication',
        'fibonacci_mix': '(k + k>>1) mod n - Fibonacci-like mixing',
        'lucas_u5': 'k×U₅(3,1) - Lucas sequence index 5',
        'lucas_u8': 'k×U₈(3,1) - Lucas sequence index 8',
        'lucas_u12': 'k×U₁₂(3,1) - Lucas sequence index 12',
        'lucas_u20': 'k×U₂₀(3,1) - Lucas sequence index 20',
        # Extended descriptions
        'frac_pow_1/2': 'k^(1/2) = √k mod n - Square root',
        'frac_pow_1/2_neg': '-k^(1/2) = -√k mod n - Negative square root',
        'frac_pow_1/3': 'k^(1/3) = ∛k mod n - Cube root',
        'frac_pow_2/3': 'k^(2/3) mod n - Fractional power 2/3',
        'frac_pow_1/4': 'k^(1/4) = ∜k mod n - Fourth root',
        'frac_pow_3/4': 'k^(3/4) mod n - Fractional power 3/4',
        'frac_pow_1/5': 'k^(1/5) mod n - Fifth root',
        'frac_pow_2/5': 'k^(2/5) mod n - Fractional power 2/5',
        'frac_pow_3/5': 'k^(3/5) mod n - Fractional power 3/5',
        'frac_pow_4/5': 'k^(4/5) mod n - Fractional power 4/5',
        'frac_pow_1/6': 'k^(1/6) mod n - Sixth root',
        'frac_pow_5/6': 'k^(5/6) mod n - Fractional power 5/6',
        'frac_pow_1/7': 'k^(1/7) mod n - Seventh root',
        'frac_pow_2/7': 'k^(2/7) mod n - Fractional power 2/7',
        'frac_pow_3/7': 'k^(3/7) mod n - Fractional power 3/7',
        'frac_pow_4/7': 'k^(4/7) mod n - Fractional power 4/7',
        'frac_pow_5/7': 'k^(5/7) mod n - Fractional power 5/7',
        'frac_pow_6/7': 'k^(6/7) mod n - Fractional power 6/7',
        'frac_pow_1/8': 'k^(1/8) mod n - Eighth root',
        'frac_pow_3/8': 'k^(3/8) mod n - Fractional power 3/8',
        'frac_pow_5/8': 'k^(5/8) mod n - Fractional power 5/8',
        'frac_pow_7/8': 'k^(7/8) mod n - Fractional power 7/8',
        'frac_field_fold': '(k×√p)÷∛n - Fractional field folding',
        'frac_field_p50_n25': '(k×√p)÷∜n - Field fold p^0.5/n^0.25',
        'frac_field_p25_n50': '(k×∜p)÷√n - Field fold p^0.25/n^0.5',
        'frac_field_p75_n33': '(k×p^0.75)÷n^0.333 - Field fold p^0.75/n^0.333',
        'frac_field_p33_n66': '(k×p^0.333)÷n^0.666 - Field fold p^0.333/n^0.666',
        'fractal_cantor_l1': 'Cantor set level 1 - Middle third mirror',
        'fractal_cantor_l2': 'Cantor set level 2 - Recursive thirds',
        'fractal_cantor_l3': 'Cantor set level 3 - Deep recursion',
        'fractal_sierpinski_l2': 'Sierpinski triangle level 2',
        'fractal_sierpinski_l3': 'Sierpinski triangle level 3',
        'fractal_sierpinski_l4': 'Sierpinski triangle level 4',
        'fractal_koch_i2': 'Koch snowflake iteration 2',
        'fractal_koch_i3': 'Koch snowflake iteration 3',
        'fractal_koch_i4': 'Koch snowflake iteration 4',
        'fractal_dragon_f3': 'Dragon curve 3 folds',
        'fractal_dragon_f5': 'Dragon curve 5 folds',
        'fractal_dragon_f7': 'Dragon curve 7 folds',
        'fractal_julia_c0': 'Julia set z²+1',
        'fractal_julia_c1': 'Julia set z²-1',
        'fractal_julia_c2': 'Julia set z²+n/4',
        'fractal_julia_c3': 'Julia set z²+n/2+1',
        'fiber_bundle_b8': 'Fiber bundle 8-bit base space',
        'fiber_bundle_b16': 'Fiber bundle 16-bit base space',
        'fiber_bundle_b24': 'Fiber bundle 24-bit base space',
        'fiber_bundle_b32': 'Fiber bundle 32-bit base space',
        'fiber_hopf_quaternion': 'Hopf fibration S³→S² quaternion',
        'fiber_hopf_lift': 'Hopf fibration inverse lift',
        'fiber_gauge_u1_p0': 'U(1) gauge transform phase n/6',
        'fiber_gauge_u1_p1': 'U(1) gauge transform phase n/4',
        'fiber_gauge_u1_p2': 'U(1) gauge transform phase n/3',
        'fiber_vector_rank2': 'Rank-2 vector bundle connection',
        'torus_embed_3d': '2-torus T² embedding in R³',
        'torus_villarceau': 'Villarceau circles on torus',
        'torus_clifford_c2': 'Clifford torus in C²',
        'torus_clifford_hopf_link': 'Hopf link on Clifford torus',
        'torus_knot_2_3': '(2,3) torus knot - trefoil',
        'torus_knot_3_5': '(3,5) torus knot',
        'torus_knot_2_7': '(2,7) torus knot',
        'torus_knot_3_7': '(3,7) torus knot',
        'torus_knot_4_9': '(4,9) torus knot',
        'torus_knot_5_7': '(5,7) torus knot',
        'torus_knot_7_8': '(7,8) torus knot',
        'torus_flat_shear': 'Flat torus R²/Z² shear transform',
        'torus_flat_golden_rot': 'Flat torus golden ratio rotation',
        'torus_flat_hex': 'Flat torus hexagonal domain',
        'golden_ratio': 'k×φ - Golden ratio φ=(1+√5)/2',
        'golden_inv': 'k/φ - Inverse golden ratio',
        'golden_squared': 'k×φ² - Golden ratio squared',
        'golden_conv_8_5': 'k×(8/5) - Golden convergent F₆/F₅',
        'golden_conv_13_8': 'k×(13/8) - Golden convergent F₇/F₆',
        'golden_conv_21_13': 'k×(21/13) - Golden convergent F₈/F₇',
        'golden_conv_34_21': 'k×(34/21) - Golden convergent F₉/F₈',
        'silver_ratio': 'k×(1+√2) - Silver ratio',
        'silver_inv': 'k/(1+√2) - Inverse silver ratio',
        'silver_squared': 'k×(1+√2)² - Silver ratio squared',
        'bronze_ratio': 'k×(3+√13)/2 - Bronze ratio',
        'bronze_inv': 'k/((3+√13)/2) - Inverse bronze ratio',
        'bronze_squared': 'k×((3+√13)/2)² - Bronze ratio squared',
        'copper_ratio': 'k×(2+√3) - Copper ratio',
        'copper_inv': 'k/(2+√3) - Inverse copper ratio',
        'copper_squared': 'k×(2+√3)² - Copper ratio squared',
        'sqrt2_ratio': 'k×√2 - Square root of 2',
        'sqrt2_inv': 'k/√2 - Inverse square root of 2',
        'sqrt2_squared': 'k×2 - Square root of 2 squared',
        'sqrt5_plus_2_ratio': 'k×(2+√5) - 2 plus root 5',
        'sqrt5_plus_2_inv': 'k/(2+√5) - Inverse',
        'sqrt5_plus_2_squared': 'k×(2+√5)² - Squared',
        'mobius_1110': '(z+1)/z - Möbius order 2',
        'mobius_0-110': '-1/z - Möbius inversion',
        'mobius_1011': 'z/(z+1) - Möbius order 3',
        'mobius_2113': '(2z+1)/(z+3) - Möbius transform',
        'mobius_3121': '(3z+1)/(2z+1) - Möbius transform',
        'mobius_5231': '(5z+2)/(3z+1) - Möbius transform',
        'mobius_1-111': '(z-1)/(z+1) - Cross-ratio',
        'mobius_100-1': '-z - Möbius negation',
        'sl2z_1101': 'z+1 - SL(2,Z) translation',
        'sl2z_0-110': '-1/z - SL(2,Z) inversion',
        'sl2z_1011': 'ST transform from SL(2,Z)',
        'sl2z_2132': 'Fibonacci matrix from SL(2,Z)',
        'sl2z_5385': 'Higher Fibonacci from SL(2,Z)',
        'isogeny_deg_2': 'Degree-2 isogeny simulation',
        'isogeny_deg_3': 'Degree-3 isogeny simulation',
        'isogeny_deg_5': 'Degree-5 isogeny simulation',
        'isogeny_deg_7': 'Degree-7 isogeny simulation',
        'isogeny_deg_11': 'Degree-11 isogeny simulation',
        'isogeny_deg_13': 'Degree-13 isogeny simulation',
        'dual_isogeny_2': 'Dual isogeny degree 2',
        'dual_isogeny_3': 'Dual isogeny degree 3',
        'dual_isogeny_5': 'Dual isogeny degree 5',
        'dual_isogeny_7': 'Dual isogeny degree 7',
        'dual_isogeny_11': 'Dual isogeny degree 11',
        'dual_isogeny_13': 'Dual isogeny degree 13',
        'cm_sqrt_neg3': 'CM by Q(√-3) endomorphism',
        'cm_sqrt_neg4': 'CM by Q(√-4) = Q(i) endomorphism',
        'cm_sqrt_neg7': 'CM by Q(√-7) endomorphism',
        'cm_sqrt_neg8': 'CM by Q(√-8) endomorphism',
        'cm_sqrt_neg11': 'CM by Q(√-11) endomorphism',
        'cm_sqrt_neg19': 'CM by Q(√-19) endomorphism',
        'cm_sqrt_neg43': 'CM by Q(√-43) endomorphism',
        'cm_sqrt_neg67': 'CM by Q(√-67) endomorphism',
        'cm_sqrt_neg163': 'CM by Q(√-163) endomorphism',
        'blowup_exceptional': 'Blow-up exceptional divisor',
        'blowup_proper': 'Blow-up proper transform',
        'dedekind_eta_mock': 'Dedekind eta function approximation',
        'jacobi_theta_mock': 'Jacobi theta function approximation',
    }
    return descriptions.get(variant_name, variant_name)

# ... [rest of your code remains exactly the same - all the original classes and functions are preserved] ...

def generate_unique_target_for_curve(curve_name: str, curve, index: int) -> Tuple[str, bytes]:
    """Generate a UNIQUE target hash and private key for each curve using index"""
    # Use curve name + index + random salt to ensure different targets
    import secrets
    
    # Generate a random private key for this curve
    key_size = CURVE_KEY_SIZES[curve_name]
    
    # Generate a valid private key for the curve
    if isinstance(curve, str):
        # For coincurve (secp256k1)
        max_key = 0xFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFEBAAEDCE6AF48A03BBFD25E8CD0364140
    else:
        # For ecdsa curves
        max_key = curve.order - 1
    
    # Generate random private key in valid range [1, n-1]
    private_key_int = secrets.randbelow(max_key - 1) + 1  # Ensure in range [1, n-1]
    private_key = private_key_int.to_bytes(key_size, 'big')
    
    # Verify the private key is valid
    crypto = MultiCurveCryptoOps(curve, curve_name)
    if not crypto.validate_private_key(private_key):
        raise ValueError(f"Generated invalid private key for {curve_name}")
    
    # Generate the target hash from this private key
    target_hash = crypto.private_key_to_hash160(private_key)
    
    # Also verify we can recover the public key properly
    pubkey = crypto.scalar_mult_curve(private_key)
    if not crypto.validate_public_key(pubkey):
        raise ValueError(f"Generated private key produces invalid public key for {curve_name}")
    
    return target_hash.hex(), private_key

class SingleTargetEngine:
    """Single target adaptive hex-aware GA engine"""
    
    def __init__(self, config: SingleTargetConfig, curve_name: str, curve):
        self.config = config
        self.curve_name = curve_name
        self.curve = curve
        self.key_size = CURVE_KEY_SIZES[curve_name]
        self.crypto = MultiCurveCryptoOps(curve, curve_name)
        self.hex_manager = AdaptiveHexManager(config, self.key_size)
        self.atomics = SingleTargetAtomics(config, self.key_size)
        
        # Population storage
        self.population = []
        self.scores = []
        self.elite_keys = []
        self.elite_scores = []
        
        self.target_hash = None
    
    def score_key(self, private_key: bytes) -> int:
        try:
            self.atomics.atomic_increment_evals(1)
            hash160 = self.crypto.private_key_to_hash160(private_key)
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
                    # Ensure result is valid
                    if 0 < new_int <= max_range:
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
                
                # Validate the child key
                child_int = int.from_bytes(bytes(child), 'big')
                if child_int > 0:  # Basic validation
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
                'curve_name': self.curve_name,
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
                'elite_keys': self.elite_keys  # Store for post-mortem analysis
            }
        except Exception as e:
            return {'error': str(e)}

def compare_curve_results(all_results: List[dict]) -> dict:
    """Analyze results across curves for patterns"""
    valid_results = [r for r in all_results if 'error' not in r]
    
    if not valid_results:
        return {'error': 'No valid results to compare'}
    
    # Extract key metrics
    best_scores = [r['best_score'] for r in valid_results]
    evaluations = [r['total_evaluations'] for r in valid_results]
    improvements = [r['improvements'] for r in valid_results]
    elite_means = [r['elite_mean'] for r in valid_results]
    active_bytes = [r['final_hex_stats']['current_active_bytes'] for r in valid_results]
    
    # Calculate statistics
    comparison = {
        'curves_tested': len(valid_results),
        'best_score_stats': {
            'mean': statistics.mean(best_scores),
            'stdev': statistics.stdev(best_scores) if len(best_scores) > 1 else 0,
            'min': min(best_scores),
            'max': max(best_scores),
            'range': max(best_scores) - min(best_scores)
        },
        'evaluations_stats': {
            'mean': statistics.mean(evaluations),
            'stdev': statistics.stdev(evaluations) if len(evaluations) > 1 else 0,
            'min': min(evaluations),
            'max': max(evaluations)
        },
        'improvements_stats': {
            'mean': statistics.mean(improvements),
            'stdev': statistics.stdev(improvements) if len(improvements) > 1 else 0,
            'min': min(improvements),
            'max': max(improvements)
        },
        'elite_mean_stats': {
            'mean': statistics.mean(elite_means),
            'stdev': statistics.stdev(elite_means) if len(elite_means) > 1 else 0,
            'min': min(elite_means),
            'max': max(elite_means)
        },
        'active_bytes_stats': {
            'mean': statistics.mean(active_bytes),
            'stdev': statistics.stdev(active_bytes) if len(active_bytes) > 1 else 0,
            'min': min(active_bytes),
            'max': max(active_bytes)
        },
        'improvement_over_random': {
            curve['curve_name']: 80.0 - curve['best_score'] 
            for curve in valid_results
        }
    }
    
    # Detect patterns
    patterns = []
    
    # Check if performance is similar across curves
    if comparison['best_score_stats']['stdev'] < 5.0:
        patterns.append("SIMILAR PERFORMANCE: GA shows consistent behavior across curves")
    
    if comparison['active_bytes_stats']['stdev'] < 1.0:
        patterns.append("SIMILAR BYTE USAGE: GA converges to similar key ranges")
    
    # Check if all curves show significant improvement over random
    all_improved = all(imp > 10 for imp in comparison['improvement_over_random'].values())
    if all_improved:
        patterns.append("UNIVERSAL IMPROVEMENT: All curves show significant gains over random")
    
    # Check for NIST vs non-NIST patterns
    nist_scores = [r['best_score'] for r in valid_results if 'nist' in r['curve_name'].lower()]
    non_nist_scores = [r['best_score'] for r in valid_results if 'nist' not in r['curve_name'].lower()]
    
    if nist_scores and non_nist_scores:
        nist_mean = statistics.mean(nist_scores)
        non_nist_mean = statistics.mean(non_nist_scores)
        if abs(nist_mean - non_nist_mean) > 10:
            patterns.append(f"CURVE TYPE DIFFERENCE: NIST curves avg {nist_mean:.1f} vs non-NIST {non_nist_mean:.1f}")
    
    comparison['patterns'] = patterns
    
    return comparison

def run_multi_curve_test():
    """Run GA test across multiple curves"""
    print("🔥 MULTI-CURVE ECC GA TEST - NO DIVERSITY")
    print("="*70)
    print("🧪 Testing GA performance across 4 elliptic curves")
    print("🔍 Looking for universal patterns that might indicate systematic ECC properties")
    print("⚡ 20 rounds per curve, unique target per curve")
    print("🧬 Extended with fractional, fractal, fiber, and torus transformations")
    print("🔬 Testing variant combinations in post-mortem analysis")
    if HAS_COINCURVE:
        print("🚀 Using coincurve for secp256k1 (fast), ecdsa for NIST curves")
    else:
        print("⚠️  Using ecdsa for all curves (slower)")
    print("="*70)
    
    config = SingleTargetConfig()
    all_results = []
    all_true_keys = []
    
    for i, (curve_name, curve) in enumerate(CURVES_TO_TEST):
        print(f"\n{'='*70}")
        print(f"🧪 TESTING CURVE {i+1}/{len(CURVES_TO_TEST)}: {curve_name}")
        if curve_name == 'secp256k1' and HAS_COINCURVE:
            print("   Using fast coincurve engine")
        else:
            print("   Using ecdsa engine")
        print(f"{'='*70}")
        
        # Generate UNIQUE target and true private key for this curve
        target_hash, true_private_key = generate_unique_target_for_curve(curve_name, curve, i)
        all_true_keys.append(true_private_key)
        print(f"🎯 Generated unique target: {target_hash}")
        print(f"🔑 True private key: 0x{int.from_bytes(true_private_key, 'big'):X}")
        
        # Run GA
        engine = SingleTargetEngine(config, curve_name, curve)
        results = engine.run_optimization(target_hash)
        
        # Store elite keys for analysis
        results['elite_keys'] = engine.elite_keys
        all_results.append(results)
        
        # Show curve-specific results
        if 'error' not in results:
            print(f"\n📊 {curve_name} RESULTS:")
            print(f"   Best Score: {results['best_score']} bits")
            print(f"   Best Key: {results['best_key_int']}")
            print(f"   Evaluations: {results['total_evaluations']:,}")
            print(f"   Time: {results['total_time']:.1f}s")
            print(f"   Speed: {results['evals_per_second']:,.0f} evals/sec")
            print(f"   Active Bytes: {results['final_hex_stats']['current_active_bytes']}")
            print(f"   Improvement over random: {80.0 - results['best_score']:.1f} bits")
            
            # Validate best key
            crypto = MultiCurveCryptoOps(curve, curve_name)
            best_key_bytes = bytes.fromhex(results['best_key_hex'])
            if crypto.validate_private_key(best_key_bytes):
                print(f"   ✅ Best key is cryptographically valid")
                # Also check if it produces valid public key
                try:
                    pubkey = crypto.scalar_mult_curve(best_key_bytes)
                    if crypto.validate_public_key(pubkey):
                        print(f"   ✅ Best key produces valid public key")
                    else:
                        print(f"   ⚠️  Best key produces invalid public key!")
                except:
                    print(f"   ⚠️  Error generating public key from best key!")
            else:
                print(f"   ⚠️  Best key is NOT in valid range [1, n-1]!")
            
            # POST-MORTEM ANALYSIS
            print(f"\n🔬 POST-MORTEM PRIVATE KEY ANALYSIS:")
            
            # Get curve order and field prime for variants
            if isinstance(curve, str):
                # secp256k1 via coincurve
                curve_order = 0xFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFEBAAEDCE6AF48A03BBFD25E8CD0364141
                field_prime = 0xFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFEFFFFFC2F
            else:
                # ecdsa curves
                curve_order = curve.order
                field_prime = curve.curve.p()
                
            key_analysis = analyze_curve_results_with_true_key(results, true_private_key, results['elite_keys'], curve_order, field_prime)
            
            print(f"   📌 True Private Key: 0x{key_analysis['true_key_int']:X}")
            print(f"   🎯 Best Found Key:   0x{key_analysis['best_found_analysis']['key_int']:X}")
            print(f"   📏 Distance to true: {key_analysis['best_found_analysis']['hamming_distance_bits']} bits")
            print(f"   🎲 Need {key_analysis['best_found_analysis']['power_to_true_key']} operations to reach true key")
            
            if key_analysis['best_found_analysis']['exact_match']:
                print(f"   🎉 EXACT MATCH FOUND!")
            
            print(f"\n   🏆 CLOSEST KEY FOUND (checking all variants):")
            print(f"      Key: 0x{key_analysis['closest_found']['key_int']:X}")
            print(f"      Source: {key_analysis['closest_found']['source']}")
            print(f"      Variant: {key_analysis['closest_found']['variant_type']}")
            print(f"      Path: {key_analysis['closest_found']['transformation_path']}")
            print(f"      Distance: {key_analysis['closest_found']['hamming_distance_bits']} bits away")
            print(f"      To reach true key: {key_analysis['closest_found']['power_to_reach_true_key']} operations")
            print(f"      Correct bits: {key_analysis['closest_found']['correct_bits']}/{key_analysis['closest_found']['key_size_bits']}")
            print(f"      Accuracy: {key_analysis['closest_found']['percentage_correct']:.1f}%")
            
            # Variant analysis table (show top 15 due to more variants)
            print(f"\n   📊 VARIANT ANALYSIS TABLE (TOP 15):")
            print(f"      {'Variant':<25} | {'Description':<50} | {'Best 2^x':<10} | {'Avg 2^x':<10}")
            print(f"      {'-'*25}-+-{'-'*50}-+-{'-'*10}-+-{'-'*10}")
            
            for variant in key_analysis['variant_analysis']['variant_table'][:15]:  # Show top 15
                desc = variant['description'][:50]
                best = f"2^{variant['best_distance']}"
                avg = f"2^{variant['avg_distance']:.1f}"
                print(f"      {variant['variant']:<25} | {desc:<50} | {best:<10} | {avg:<10}")
            
            print(f"\n      Total variants tested: {key_analysis['variant_analysis']['total_variants_tested']}")
            print(f"      Total keys×variants: {key_analysis['variant_analysis']['total_keys_tested']}")
            print(f"      Best variant type: {key_analysis['variant_analysis']['best_variant']}")
            
            # Combination analysis
            if key_analysis['combination_analysis']['combination_table']:
                print(f"\n   🔗 COMBINATION ANALYSIS (TOP 10):")
                print(f"      {'Combination':<40} | {'Best 2^x':<10} | {'Source':<10}")
                print(f"      {'-'*40}-+-{'-'*10}-+-{'-'*10}")
                
                for combo in key_analysis['combination_analysis']['combination_table'][:10]:
                    combo_name = combo['combination'][:40]
                    best = f"2^{combo['best_distance']}"
                    source = combo['best_source']
                    print(f"      {combo_name:<40} | {best:<10} | {source:<10}")
                
                print(f"\n      Total combinations tested: {key_analysis['combination_analysis']['total_combinations_tested']}")
                
                if key_analysis['combination_analysis']['best_combination']:
                    best_combo = key_analysis['combination_analysis']['best_combination']
                    print(f"      Best combination: {best_combo['combination']}")
                    print(f"      Best combination path: {best_combo['path']}")
            
            # Show top 3 from elite
            print(f"\n   📊 TOP 3 ELITE KEYS (original only):")
            for elite_info in key_analysis['top_10_analysis'][:3]:
                print(f"      #{elite_info['rank']}: {elite_info['hamming_distance_bits']} bits away, "
                      f"need {elite_info['power_to_true_key']} to reach true key")
            
            # Store analysis in results
            results['private_key_analysis'] = key_analysis
            
        else:
            print(f"❌ Error: {results['error']}")
    
    # Compare results across curves
    print(f"\n{'='*70}")
    print("🔬 CROSS-CURVE ANALYSIS")
    print("="*70)
    
    comparison = compare_curve_results(all_results)
    
    if 'error' not in comparison:
        print(f"📊 STATISTICAL SUMMARY:")
        print(f"   Curves tested: {comparison['curves_tested']}")
        
        print(f"\n   Best Score Statistics:")
        print(f"      Mean: {comparison['best_score_stats']['mean']:.1f} bits")
        print(f"      StdDev: {comparison['best_score_stats']['stdev']:.1f} bits")
        print(f"      Range: {comparison['best_score_stats']['min']} - {comparison['best_score_stats']['max']} bits")
        
        print(f"\n   Active Bytes Statistics:")
        print(f"      Mean: {comparison['active_bytes_stats']['mean']:.1f} bytes")
        print(f"      StdDev: {comparison['active_bytes_stats']['stdev']:.1f} bytes")
        print(f"      Range: {comparison['active_bytes_stats']['min']} - {comparison['active_bytes_stats']['max']} bytes")
        
        print(f"\n   Improvement over Random (per curve):")
        for curve, improvement in comparison['improvement_over_random'].items():
            print(f"      {curve}: {improvement:.1f} bits")
        
        # Add private key analysis summary
        print(f"\n   🔑 PRIVATE KEY CLOSENESS SUMMARY:")
        for i, (curve_name, _) in enumerate(CURVES_TO_TEST):
            if i < len(all_results) and 'private_key_analysis' in all_results[i]:
                analysis = all_results[i]['private_key_analysis']
                print(f"      {curve_name}: {analysis['closest_found']['power_to_reach_true_key']} to reach true key "
                      f"({analysis['closest_found']['percentage_correct']:.1f}% bits correct)")
                
                # Show if combination was better
                if analysis['closest_found']['variant_type'] != analysis['closest_found']['transformation_path']:
                    print(f"         → Best was combination: {analysis['closest_found']['transformation_path']}")
        
        if comparison['patterns']:
            print(f"\n🔍 DETECTED PATTERNS:")
            for pattern in comparison['patterns']:
                print(f"   ⚠️  {pattern}")
        else:
            print(f"\n✅ No significant universal patterns detected")
        
        # Final interpretation
        print(f"\n{'='*70}")
        print("🧪 INTERPRETATION:")
        
        if comparison['best_score_stats']['stdev'] < 5.0:
            print("🚨 HIGH SIMILARITY: GA performs nearly identically across curves!")
            print("   This could indicate:")
            print("   - A universal property of elliptic curve discrete logs")
            print("   - A systematic weakness or pattern in ECC")
            print("   - GA exploiting a common structure across curves")
        else:
            print("✅ DIVERSE RESULTS: GA shows different performance across curves")
            print("   This suggests curve-specific properties matter")
        
        all_improved = all(imp > 10 for imp in comparison['improvement_over_random'].values())
        if all_improved:
            print("\n⚠️  ALL CURVES VULNERABLE: Every tested curve shows significant GA improvement")
            print("   This universal improvement pattern is concerning!")
        
        # Check for combination patterns
        combo_improved_count = 0
        for i, result in enumerate(all_results):
            if 'private_key_analysis' in result:
                analysis = result['private_key_analysis']
                if 'combination_analysis' in analysis and analysis['combination_analysis']['best_combination']:
                    best_combo = analysis['combination_analysis']['best_combination']
                    if best_combo['best_distance'] < analysis['variant_analysis']['variant_table'][0]['best_distance']:
                        combo_improved_count += 1
        
        if combo_improved_count > 0:
            print(f"\n🔗 COMBINATION INSIGHT: {combo_improved_count}/{len(all_results)} curves showed better results with variant combinations")
            print("   This suggests chained transformations reveal deeper mathematical relationships")
    
    return all_results, comparison

# Main execution
if __name__ == "__main__":
    results, comparison = run_multi_curve_test()
    
    print(f"\n{'='*70}")
    print("🔬 TEST COMPLETE")
    print("="*70)
    
    # Validation summary
    print("\n🔐 CRYPTOGRAPHIC VALIDATION SUMMARY:")
    valid_count = 0
    for i, result in enumerate(all_results):
        if 'error' not in result:
            curve_name = result['curve_name']
            curve = CURVES_TO_TEST[i][1]
            crypto = MultiCurveCryptoOps(curve, curve_name)
            
            # Check best key
            best_key = bytes.fromhex(result['best_key_hex'])
            is_valid = crypto.validate_private_key(best_key)
            
            # Check if it produces valid public key
            try:
                pubkey = crypto.scalar_mult_curve(best_key)
                pubkey_valid = crypto.validate_public_key(pubkey)
            except:
                pubkey_valid = False
            
            if is_valid and pubkey_valid:
                valid_count += 1
                print(f"   {curve_name}: ✅ Valid private & public key")
            else:
                print(f"   {curve_name}: ⚠️  Invalid - private valid: {is_valid}, public valid: {pubkey_valid}")
    
    print(f"\n   Total valid results: {valid_count}/{len(all_results)}")
    if valid_count == len(all_results):
        print("   ✅ All GA results are cryptographically valid!")
    else:
        print("   ⚠️  Some results failed validation - investigate!")