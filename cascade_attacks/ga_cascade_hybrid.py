#!/usr/bin/env python3
"""
GA-CASCADE HYBRID ATTACK - FIXED VERSION
Combines the adaptive GA with cascade formulas for maximum effectiveness
Switches to 100% cascade once hamming distance is low enough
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

# Standard imports
try:
    import numpy as np
except ImportError:
    print("Installing numpy...")
    import subprocess
    import sys
    subprocess.check_call([sys.executable, "-m", "pip", "install", "numpy"])
    import numpy as np

# Crypto engine setup
try:
    import coincurve
    CRYPTO_ENGINE = 'coincurve'
    print("✅ Using coincurve crypto engine")
    # We still need SECP256k1 for constants
    try:
        from ecdsa import SECP256k1, SigningKey
    except ImportError:
        print("Installing ecdsa for constants...")
        import subprocess
        import sys
        subprocess.check_call([sys.executable, "-m", "pip", "install", "ecdsa"])
        from ecdsa import SECP256k1, SigningKey
except ImportError:
    try:
        from ecdsa import SECP256k1, SigningKey
        CRYPTO_ENGINE = 'ecdsa'
        print("✅ Using ecdsa crypto engine")
    except ImportError:
        print("Installing ecdsa...")
        import subprocess
        import sys
        subprocess.check_call([sys.executable, "-m", "pip", "install", "ecdsa"])
        from ecdsa import SECP256k1, SigningKey
        CRYPTO_ENGINE = 'ecdsa'
        print("✅ Using ecdsa crypto engine")

# Other required imports
try:
    from Crypto.Hash import RIPEMD160
except ImportError:
    try:
        from Cryptodome.Hash import RIPEMD160
    except ImportError:
        print("Installing pycryptodome...")
        import subprocess
        import sys
        subprocess.check_call([sys.executable, "-m", "pip", "install", "pycryptodome"])
        from Cryptodome.Hash import RIPEMD160

import multiprocessing as mp
from multiprocessing import Value, Array
from queue import SimpleQueue, Empty
import os

print(f"✅ Loaded with {CRYPTO_ENGINE} crypto engine")

# TARGET CONFIGURATION
TARGET_HASH160 = "a24922852051a9002ebf4c864a55acb75bb4cf75"  # ← CHANGE THIS TO YOUR TARGET
CASCADE_ACTIVATION_THRESHOLD = 48  # Switch to cascade when hamming ≤ this value

@dataclass
class HybridConfig:
    """Configuration for GA-Cascade hybrid"""
    # GA Phase Parameters
    K_POOL: int = 8000
    ELITE_SIZE: int = 400
    MUTATION_STRENGTH: float = 0.6
    MUTATION_DECAY: float = 0.97
    MUTATION_INCREASE: float = 1.3
    MUTATION_MIN: float = 0.15
    MUTATION_MAX: float = 1.2
    
    # Adaptive hex parameters
    INITIAL_ACTIVE_BYTES: int = 1
    MAX_ACTIVE_BYTES: int = 32
    EXPANSION_THRESHOLD: float = 0.05
    RANGE_ADAPTATION_FREQ: int = 2
    POSITION_LEARNING_RATE: float = 0.08
    POSITION_DECAY: float = 0.98
    GLOBAL_WEIGHT_DECAY: float = 0.998
    MIN_POSITION_WEIGHT: float = 0.05
    MAX_POSITION_WEIGHT: float = 0.75
    
    # Cascade Phase Parameters
    CASCADE_ACTIVATION_THRESHOLD: int = 48  # Switch when ≤48 bits (need elites in 40s)
    CASCADE_MAX_ITERATIONS: int = 10000
    CASCADE_PRECISION_TARGET: int = 0  # 0 = exact match
    
    # Hybrid parameters
    MAX_ROUNDS: int = 1000
    DETAILED_LOGGING: bool = True

class CascadeEngine:
    """The proven cascade formulas from bang.py"""
    
    def __init__(self):
        self.alpha = 7
        
        # Ensure SECP256k1 is available
        try:
            self.n = SECP256k1.order
            self.p = SECP256k1.curve.p()
        except NameError:
            # Fallback to hardcoded secp256k1 constants if SECP256k1 not available
            self.n = 0xFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFEBAAEDCE6AF48A03BBFD25E8CD0364141
            self.p = 0xFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFEFFFFFC2F
            print("⚠️  Using hardcoded secp256k1 constants")
        
        self.max_precision = 7**16  # 33,232,930,569,601
        
        # Pre-computed constants
        self.n_over_p = self.n // self.p
        self.p_mod_7 = self.p % 7  # = 1 for secp256k1
        self.n_mod_7 = self.n % 7  # = 4 for secp256k1
        
        # Endomorphism constants
        self.lambda_endo = 0x5363ad4cc05c30e0a5261c028812645a122e22ea20816678df02967c1b23bd72
        self.beta_endo = 0x7ae96a2b657c07106e64479eac3434e99cf0497512f58995c1396c28719501ee
        
        print(f"🧮 Cascade Engine loaded: α₁={self.alpha}, max_precision={self.max_precision:,}")
        print(f"   secp256k1 order: 0x{self.n:X}")
        print(f"   secp256k1 prime: 0x{self.p:X}")
    
    def extract_maximum_intelligence(self, address: str) -> Dict[str, int]:
        """Extract every possible bit of information from the address"""
        intel = {}
        
        # All hash functions
        intel['sha256'] = int(hashlib.sha256(address.encode()).hexdigest(), 16)
        intel['sha512'] = int(hashlib.sha512(address.encode()).hexdigest()[:64], 16)
        intel['sha1'] = int(hashlib.sha1(address.encode()).hexdigest(), 16)
        intel['md5'] = int(hashlib.md5(address.encode()).hexdigest(), 16)
        
        # Double hashing
        intel['double_sha256'] = int(hashlib.sha256(hashlib.sha256(address.encode()).digest()).hexdigest(), 16)
        
        # Character analysis
        intel['char_sum'] = sum(ord(c) for c in address)
        intel['char_product'] = 1
        for c in address[:20]:
            if c.isdigit():
                intel['char_product'] = (intel['char_product'] * (int(c) + 1)) % (2**64)
        
        # Positional analysis
        intel['weighted_sum'] = sum(ord(c) * (i + 1) for i, c in enumerate(address))
        intel['alternating_sum'] = sum(ord(c) * ((-1)**i) for i, c in enumerate(address))
        intel['reverse_weighted'] = sum(ord(c) * (len(address) - i) for i, c in enumerate(address))
        
        # Base58 specific analysis
        base58_chars = "123456789ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz"
        intel['base58_sum'] = sum(base58_chars.index(c) if c in base58_chars else 0 for c in address)
        intel['base58_weighted'] = sum((base58_chars.index(c) if c in base58_chars else 0) * (i+1) 
                                     for i, c in enumerate(address))
        
        # Alpha relationships
        intel['alpha_hash'] = (intel['sha256'] * self.alpha) % (2**256)
        intel['alpha_char'] = (intel['char_sum'] * self.alpha) % (2**32)
        
        return intel
    
    def generate_comprehensive_seeds(self, intel: Dict[str, int]) -> List[int]:
        """Generate seeds using every possible method"""
        seeds = set()
        
        # Basic seeds from each intelligence source
        for key, value in intel.items():
            for bits in [8, 16, 24, 32, 40, 48, 56, 64]:
                seeds.add(value % (2**bits))
                seeds.add((value >> bits) % (2**bits))
                seeds.add((value >> (bits//2)) % (2**bits))
        
        # Cross-pollination - CRITICAL
        intel_values = list(intel.values())
        for i in range(len(intel_values)):
            for j in range(i + 1, len(intel_values)):
                v1, v2 = intel_values[i], intel_values[j]
                
                # All combinations
                seeds.add((v1 ^ v2) % (2**32))
                seeds.add((v1 + v2) % (2**32))
                seeds.add(abs(v1 - v2) % (2**32))
                if v1 > 0 and v2 > 0 and v2 < 2**32:
                    seeds.add((v1 * v2) % (2**32))
                    if v2 % 1000 + 1 > 0:
                        seeds.add((v1 // (v2 % 1000 + 1)) % (2**32))
                
                # Alpha combinations
                seeds.add((v1 * self.alpha + v2) % (2**32))
                seeds.add((v1 + v2 * self.alpha) % (2**32))
        
        return list(seeds)
    
    def get_all_cascade_formulas(self):
        """Every formula we've discovered"""
        formulas = {}
        
        # Core lattice formulas - THE BREAKTHROUGH
        formulas['lattice_bridge'] = lambda x, h: (x * self.n // self.p) % self.n
        formulas['lattice_bridge_alpha'] = lambda x, h: (x * self.n // self.p * self.alpha) % self.n
        formulas['double_lattice'] = lambda x, h: ((x * self.n // self.p) + (h * self.n // self.p)) % self.n
        formulas['lattice_inverse'] = lambda x, h: (x * self.p // self.n) % self.n if self.n > 0 else 0
        
        # Matrix operations
        formulas['matrix_det'] = lambda x, h: (x * self.alpha - h * self.alpha + x * h) % self.n
        formulas['matrix_trace'] = lambda x, h: (x * self.alpha + h * self.alpha) % self.n
        formulas['matrix_trace_enhanced'] = lambda x, h: (x * self.alpha + h * self.alpha + x * h) % self.n
        formulas['matrix_eigenvalue'] = lambda x, h: ((x + h) * self.alpha + (x * h) // (2**16 + 1)) % self.n
        
        # Original cascade formulas
        for i, (a, b, c) in enumerate([
            (1, 2, 3),   # TINY verified
            (2, 2, 7),   # SMALL2 verified
            (1, 1, 1),   # Basic
            (3, 2, 1),   # Extended
            (7, 7, 7),   # Pure α
            (1, 7, 49),  # Powers
            (2, 3, 7),   # Mixed
            (7, 1, 7),   # Emphasis
        ]):
            formulas[f'cascade_{i}'] = lambda x, h, a=a, b=b, c=c: (
                a * self.alpha * x * x + b * self.alpha * x + c * self.alpha
            ) % self.n
        
        # Hamming weight operations
        formulas['hamming_weight'] = lambda x, h: (bin(x).count('1') * self.alpha**3 + x) % self.n
        formulas['hamming_squared'] = lambda x, h: (bin(x).count('1')**2 * self.alpha**2 + x) % self.n
        formulas['hamming_xor'] = lambda x, h: ((bin(x).count('1') ^ bin(h).count('1')) * self.alpha + x) % self.n
        
        # Factorial operations
        formulas['factorial_mod'] = lambda x, h: (math.factorial(min(x % 20, 19)) * self.alpha) % self.n
        formulas['factorial_chain'] = lambda x, h: (
            math.factorial(min(x % 15, 14)) * math.factorial(min(h % 10, 9)) * self.alpha
        ) % self.n
        
        # Endomorphism operations
        formulas['endo_lambda'] = lambda x, h: (x * self.lambda_endo) % self.n
        formulas['endo_combined'] = lambda x, h: ((x * self.lambda_endo) + (h * self.beta_endo)) % self.n
        
        # Modular operations
        formulas['mod_7_cascade'] = lambda x, h: (x * 7 + (x % 7) * 49 + (x % 49) * 343) % self.n
        formulas['mod_chain'] = lambda x, h: (x + (x % 7) + (x % 49) + (x % 343)) % self.n
        
        # Powers of alpha
        for power in range(1, 8):
            formulas[f'alpha_power_{power}'] = lambda x, h, p=power: (x * (self.alpha ** p)) % self.n
        
        return formulas
    
    def full_cascade_attack(self, target_hash: bytes, known_keys: List[bytes] = None) -> List[int]:
        """The complete cascade attack with MAXIMUM elite intelligence sharing"""
        all_predictions = set()
        
        # Convert target hash to hex for analysis
        target_hex = target_hash.hex()
        
        # Extract intelligence from target hash160
        intel = self.extract_maximum_intelligence(target_hex)
        
        # CRITICAL: If we have elite keys, extract intelligence from them too
        if known_keys:
            print(f"      🧮 Processing {len(known_keys)} elite keys for cascade intelligence")
            for i, elite_key in enumerate(known_keys[:50]):  # Process more elites
                try:
                    elite_int = int.from_bytes(elite_key, 'big')
                    elite_hex = f"{elite_int:064x}"  # 64-char hex
                    
                    # Extract intelligence from each elite key
                    elite_intel = self.extract_maximum_intelligence(elite_hex)
                    
                    # Merge elite intelligence with target intelligence
                    for key, value in elite_intel.items():
                        combined_key = f"elite_{i}_{key}"
                        intel[combined_key] = value
                        
                        # Create cross-intelligence combinations
                        if key in intel:
                            intel[f"cross_{key}"] = (intel[key] ^ value) % (2**64)
                            intel[f"sum_{key}"] = (intel[key] + value) % (2**64)
                            intel[f"alpha_cross_{key}"] = ((intel[key] ^ value) * self.alpha) % (2**64)
                    
                except Exception as e:
                    continue
        
        # Generate EXPANDED seed array with all intelligence
        seeds = self.generate_comprehensive_seeds(intel)
        
        # Get all formulas
        formulas = self.get_all_cascade_formulas()
        
        # Generate h-values from ALL intelligence sources
        h_values = []
        for key, value in intel.items():
            h_values.extend([
                value % (2**16),
                value % (2**32),
                (value >> 16) % (2**16),
                (value * self.alpha) % (2**16),
            ])
        
        # Limit h_values to reasonable size but keep diversity
        h_values = list(set(h_values))[:100]  # More h-values
        
        print(f"      🧮 Cascade: {len(intel)} intel sources, {len(seeds)} seeds, {len(formulas)} formulas, {len(h_values)} h-values")
        
        # Apply ALL combinations - NO LIMITS
        formula_count = 0
        for seed in seeds:  # Use ALL seeds - no limit
            for formula_name, formula_func in formulas.items():
                for h_val in h_values:
                    try:
                        pred = formula_func(seed, h_val)
                        if 0 < pred < self.n:
                            all_predictions.add(pred)
                            formula_count += 1
                    except:
                        pass
        
        # CRITICAL: Add direct mathematical relationships with known elites
        if known_keys:
            target_int = int.from_bytes(target_hash, 'big')
            
            for elite_key in known_keys:
                try:
                    elite_int = int.from_bytes(elite_key, 'big')
                    
                    # Direct mathematical predictions based on elite-target relationships
                    mathematical_predictions = [
                        # Core alpha relationships
                        (elite_int * self.alpha) % self.n,
                        (elite_int * self.alpha * self.alpha) % self.n,
                        (elite_int * self.alpha * self.alpha * self.alpha) % self.n,
                        (elite_int + self.alpha) % self.n,
                        (elite_int - self.alpha) % self.n,
                        (elite_int ^ self.alpha) % self.n,
                        
                        # Target-based predictions
                        (elite_int ^ target_int) % self.n,
                        (elite_int + target_int) % self.n,
                        abs(elite_int - target_int) % self.n,
                        ((elite_int ^ target_int) * self.alpha) % self.n,
                        
                        # Endomorphism relationships
                        (elite_int * self.lambda_endo) % self.n,
                        (elite_int * self.beta_endo) % self.n,
                        
                        # Bit relationships
                        (elite_int >> 1) % self.n,
                        (elite_int << 1) % self.n,
                        (elite_int >> 7) % self.n,  # Alpha bit shift
                        (elite_int << 7) % self.n,
                        
                        # Modular relationships
                        (elite_int % (self.alpha ** 7)) * self.alpha,
                        (elite_int // self.alpha) * (self.alpha ** 2) if elite_int > self.alpha else elite_int * self.alpha,
                    ]
                    
                    for pred in mathematical_predictions:
                        if 0 < pred < self.n:
                            all_predictions.add(pred)
                    
                except:
                    continue
        
        # Add pure alpha powers (these are often the answer)
        for power in range(1, 25):  # More alpha powers
            try:
                alpha_power = pow(self.alpha, power, self.n)
                all_predictions.add(alpha_power)
                
                # Alpha power variations with target
                if target_hash:
                    target_int = int.from_bytes(target_hash, 'big')
                    all_predictions.add((alpha_power ^ target_int) % self.n)
                    all_predictions.add((alpha_power + target_int) % self.n)
                    
            except:
                pass
        
        print(f"      🧮 Generated {len(all_predictions)} TOTAL cascade predictions with full elite intelligence")
        
        return list(all_predictions)

class FeedForwardIntelligence:
    """Complete feed forward system - every discovery feeds into future generations"""
    
    def __init__(self):
        self.discovered_patterns = {}  # Pattern type -> [successful values]
        self.mathematical_relationships = {}  # Relationship type -> [working formulas]
        self.elite_genealogy = {}  # Key -> parent relationships  
        self.successful_mutations = []  # All successful mutations with context
        self.target_correlations = {}  # What correlates with getting closer to target
        self.cascade_successes = {}  # Which cascade formulas worked
        self.cross_elite_patterns = {}  # Patterns between elite keys
        self.position_success_history = {}  # Which positions led to breakthroughs
        self.range_breakthrough_history = {}  # Which ranges led to major improvements
        self.generation_wisdom = []  # Cumulative learning across all generations
        
        self.lock = threading.RLock()
        
        print("🧠 Feed Forward Intelligence System initialized")
    
    def feed_forward_discovery(self, discovery_type: str, discovery_data: dict):
        """Feed any discovery forward to all future generations"""
        with self.lock:
            if discovery_type not in self.discovered_patterns:
                self.discovered_patterns[discovery_type] = []
            
            self.discovered_patterns[discovery_type].append({
                'timestamp': time.time(),
                'data': discovery_data.copy(),
                'generation': len(self.generation_wisdom)
            })
            
            # Keep only recent discoveries to avoid memory bloat
            if len(self.discovered_patterns[discovery_type]) > 100:
                self.discovered_patterns[discovery_type] = self.discovered_patterns[discovery_type][-50:]
    
    def feed_forward_elite_relationship(self, elite1: bytes, elite2: bytes, relationship_type: str, strength: float):
        """Feed forward discovered relationships between elite keys"""
        with self.lock:
            key = f"{elite1.hex()[:16]}_{elite2.hex()[:16]}_{relationship_type}"
            if key not in self.cross_elite_patterns:
                self.cross_elite_patterns[key] = []
            
            self.cross_elite_patterns[key].append({
                'strength': strength,
                'timestamp': time.time(),
                'elite1_int': int.from_bytes(elite1, 'big'),
                'elite2_int': int.from_bytes(elite2, 'big')
            })
    
    def feed_forward_successful_mutation(self, old_key: bytes, new_key: bytes, 
                                       improvement: float, mutation_method: str, context: dict):
        """Feed forward every successful mutation with full context"""
        with self.lock:
            mutation_record = {
                'old_key_int': int.from_bytes(old_key, 'big'),
                'new_key_int': int.from_bytes(new_key, 'big'),
                'improvement': improvement,
                'method': mutation_method,
                'context': context.copy(),
                'timestamp': time.time(),
                'generation': len(self.generation_wisdom),
                'bit_changes': self._analyze_bit_changes(old_key, new_key),
                'byte_changes': self._analyze_byte_changes(old_key, new_key)
            }
            
            self.successful_mutations.append(mutation_record)
            
            # Keep recent history
            if len(self.successful_mutations) > 200:
                self.successful_mutations = self.successful_mutations[-100:]
    
    def feed_forward_cascade_success(self, formula_name: str, seed: int, h_value: int, 
                                   result: int, improvement: float):
        """Feed forward successful cascade formula applications"""
        with self.lock:
            if formula_name not in self.cascade_successes:
                self.cascade_successes[formula_name] = []
            
            self.cascade_successes[formula_name].append({
                'seed': seed,
                'h_value': h_value,
                'result': result,
                'improvement': improvement,
                'timestamp': time.time()
            })
    
    def feed_forward_generation_wisdom(self, generation_data: dict):
        """Feed forward complete generation learning"""
        with self.lock:
            self.generation_wisdom.append({
                'generation': len(self.generation_wisdom),
                'timestamp': time.time(),
                'best_score': generation_data.get('best_score', 160),
                'elite_count': generation_data.get('elite_count', 0),
                'learning_events': generation_data.get('learning_events', 0),
                'mode': generation_data.get('mode', 'GA'),
                'key_insights': generation_data.get('insights', []),
                'breakthrough_positions': generation_data.get('breakthrough_positions', []),
                'successful_ranges': generation_data.get('successful_ranges', [])
            })
    
    def _analyze_bit_changes(self, old_key: bytes, new_key: bytes) -> dict:
        """Analyze which bit changes led to improvement"""
        old_int = int.from_bytes(old_key, 'big')
        new_int = int.from_bytes(new_key, 'big')
        xor_diff = old_int ^ new_int
        
        changed_bits = []
        bit_pos = 0
        while xor_diff > 0:
            if xor_diff & 1:
                changed_bits.append(bit_pos)
            xor_diff >>= 1
            bit_pos += 1
        
        return {
            'changed_bits': changed_bits,
            'num_changes': len(changed_bits),
            'max_bit_pos': max(changed_bits) if changed_bits else 0
        }
    
    def _analyze_byte_changes(self, old_key: bytes, new_key: bytes) -> dict:
        """Analyze which byte changes led to improvement"""
        changed_bytes = []
        for i in range(32):
            if old_key[i] != new_key[i]:
                changed_bytes.append({
                    'position': i,
                    'old_value': old_key[i],
                    'new_value': new_key[i],
                    'delta': new_key[i] - old_key[i]
                })
        
        return {
            'changed_bytes': changed_bytes,
            'num_changes': len(changed_bytes)
        }
    
    def get_feed_forward_suggestions(self, current_context: dict) -> dict:
        """Get suggestions based on ALL accumulated wisdom"""
        with self.lock:
            suggestions = {
                'preferred_positions': self._get_breakthrough_positions(),
                'successful_patterns': self._get_successful_patterns(),
                'elite_relationships': self._get_proven_relationships(),
                'cascade_recommendations': self._get_cascade_recommendations(),
                'mutation_strategies': self._get_proven_mutations(),
                'range_recommendations': self._get_successful_ranges()
            }
            
            return suggestions
    
    def _get_breakthrough_positions(self) -> List[int]:
        """Get positions that historically led to breakthroughs"""
        position_scores = {}
        
        for mutation in self.successful_mutations:
            improvement = mutation['improvement']
            for byte_change in mutation['byte_changes']['changed_bytes']:
                pos = byte_change['position']
                if pos not in position_scores:
                    position_scores[pos] = 0
                position_scores[pos] += improvement
        
        # Return top positions sorted by breakthrough contribution
        sorted_positions = sorted(position_scores.items(), key=lambda x: x[1], reverse=True)
        return [pos for pos, score in sorted_positions[:10]]
    
    def _get_successful_patterns(self) -> dict:
        """Get patterns that consistently work"""
        patterns = {}
        
        for pattern_type, discoveries in self.discovered_patterns.items():
            if len(discoveries) >= 3:  # At least 3 successes
                patterns[pattern_type] = {
                    'success_count': len(discoveries),
                    'recent_successes': discoveries[-5:],
                    'avg_improvement': sum(d['data'].get('improvement', 0) for d in discoveries) / len(discoveries)
                }
        
        return patterns
    
    def _get_proven_relationships(self) -> dict:
        """Get mathematical relationships that work"""
        relationships = {}
        
        for rel_key, rel_data in self.cross_elite_patterns.items():
            if len(rel_data) >= 2:  # Multiple confirmations
                avg_strength = sum(r['strength'] for r in rel_data) / len(rel_data)
                relationships[rel_key] = {
                    'avg_strength': avg_strength,
                    'confirmations': len(rel_data),
                    'recent_strength': rel_data[-1]['strength'] if rel_data else 0
                }
        
        return relationships
    
    def _get_cascade_recommendations(self) -> dict:
        """Get cascade formulas that consistently work"""
        recommendations = {}
        
        for formula, successes in self.cascade_successes.items():
            if len(successes) >= 2:
                avg_improvement = sum(s['improvement'] for s in successes) / len(successes)
                recommendations[formula] = {
                    'success_count': len(successes),
                    'avg_improvement': avg_improvement,
                    'best_seeds': [s['seed'] for s in sorted(successes, key=lambda x: x['improvement'], reverse=True)[:5]]
                }
        
        return recommendations
    
    def _get_proven_mutations(self) -> dict:
        """Get mutation strategies that consistently work"""
        mutation_strategies = {}
        
        for mutation in self.successful_mutations:
            method = mutation['method']
            if method not in mutation_strategies:
                mutation_strategies[method] = {'count': 0, 'total_improvement': 0}
            
            mutation_strategies[method]['count'] += 1
            mutation_strategies[method]['total_improvement'] += mutation['improvement']
        
        # Calculate success rates
        for method, data in mutation_strategies.items():
            data['avg_improvement'] = data['total_improvement'] / data['count']
        
        return mutation_strategies
    
    def _get_successful_ranges(self) -> dict:
        """Get byte ranges that led to success"""
        range_successes = {}
        
        for mutation in self.successful_mutations:
            key_int = mutation['new_key_int']
            byte_length = (key_int.bit_length() + 7) // 8
            
            if byte_length not in range_successes:
                range_successes[byte_length] = {'count': 0, 'total_improvement': 0}
            
            range_successes[byte_length]['count'] += 1
            range_successes[byte_length]['total_improvement'] += mutation['improvement']
        
        return range_successes

class AdaptiveHexManager:
    """Manages adaptive hex range expansion/contraction and position learning"""

    def __init__(self, config: HybridConfig, feed_forward: FeedForwardIntelligence):
        self.config = config
        self.feed_forward = feed_forward
        self.current_active_bytes = config.INITIAL_ACTIVE_BYTES
        self.max_tested_bytes = config.INITIAL_ACTIVE_BYTES

        # Position importance weights (learned adaptively)
        self.position_weights = np.ones(32, dtype=np.float32)
        self.position_usage_stats = np.zeros(32, dtype=np.float32)
        self.position_performance = np.zeros(32, dtype=np.float32)

        # Range performance tracking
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
            return min((2 ** (self.current_active_bytes * 8)) - 1, 2**256 - 1)

    def generate_adaptive_key(self) -> bytes:
        """Generate key using current active range and ALL FEED FORWARD WISDOM"""
        with self.lock:
            self.generation_count += 1
            max_value = self.get_active_range()

            # Get feed forward suggestions
            ff_suggestions = self.feed_forward.get_feed_forward_suggestions({
                'generation': self.generation_count,
                'active_bytes': self.current_active_bytes,
                'max_value': max_value
            })

            # Use feed forward wisdom 60% of the time, exploration 40%
            if random.random() < 0.6 and ff_suggestions:
                key_value = self._generate_feed_forward_guided_key(max_value, ff_suggestions)
            elif random.random() < 0.8:
                key_value = self._generate_position_focused_key(max_value)
            else:
                key_value = self._generate_exploratory_key(max_value)

            # Ensure key is valid for secp256k1
            curve_order = 0xFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFEBAAEDCE6AF48A03BBFD25E8CD0364141
            if key_value == 0 or key_value >= curve_order:
                key_value = (key_value % (curve_order - 1)) + 1

            return key_value.to_bytes(32, 'big')

    def _generate_position_focused_key(self, max_value: int) -> int:
        """Generate key focusing on learned positions"""
        key_bytes = [0] * 32

        for byte_pos in range(min(self.current_active_bytes, 32)):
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

    def _generate_feed_forward_guided_key(self, max_value: int, suggestions: dict) -> int:
        """Generate key guided by ALL accumulated wisdom"""
        key_bytes = [0] * 32
        
        # Use breakthrough positions from feed forward
        breakthrough_positions = suggestions.get('preferred_positions', [])
        successful_patterns = suggestions.get('successful_patterns', {})
        range_recommendations = suggestions.get('range_recommendations', {})
        
        # Prioritize breakthrough positions
        for byte_pos in range(min(self.current_active_bytes, 32)):
            if byte_pos in breakthrough_positions[:5]:  # Top 5 breakthrough positions
                # Use patterns that worked before
                weight = self.position_weights[byte_pos] * 2.0  # Double weight for proven positions
                
                if random.random() < min(0.95, weight):
                    # Look for successful patterns for this position
                    if 'byte_patterns' in successful_patterns:
                        pattern_data = successful_patterns['byte_patterns']
                        if pattern_data.get('recent_successes'):
                            # Use recently successful byte values
                            recent_bytes = [d['data'].get('byte_value', random.randint(1, 255)) 
                                          for d in pattern_data['recent_successes']]
                            key_bytes[byte_pos] = random.choice(recent_bytes)
                        else:
                            key_bytes[byte_pos] = random.randint(1, 255)
                    else:
                        key_bytes[byte_pos] = random.randint(1, 255)
            else:
                # Standard position weighting
                weight = self.position_weights[byte_pos]
                if random.random() < weight:
                    key_bytes[byte_pos] = random.randint(1, 255)
        
        # Convert to int with preferred range if available
        key_value = 0
        for i, byte_val in enumerate(key_bytes[:self.current_active_bytes]):
            key_value += byte_val * (256 ** i)
        
        # Adjust to successful ranges if feed forward suggests them
        if range_recommendations:
            best_range = max(range_recommendations.items(), 
                           key=lambda x: x[1].get('total_improvement', 0))
            target_bytes, range_data = best_range
            
            if target_bytes != self.current_active_bytes and range_data.get('count', 0) >= 3:
                # Adjust to successful range
                if target_bytes < self.current_active_bytes:
                    key_value = key_value % (2**(target_bytes * 8))
                elif target_bytes > self.current_active_bytes:
                    key_value = key_value * (2**((target_bytes - self.current_active_bytes) * 4))
        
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
            for byte_pos in range(min(self.current_active_bytes, 32)):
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

    def apply_global_weight_decay(self):
        """Apply weight decay to prevent lock-in"""
        with self.lock:
            for byte_pos in range(32):
                self.position_weights[byte_pos] *= self.config.GLOBAL_WEIGHT_DECAY
                self.position_weights[byte_pos] = max(self.config.MIN_POSITION_WEIGHT,
                                                    self.position_weights[byte_pos])

    def reset_position_weights(self):
        """Reset position weights when locked in local optimum"""
        with self.lock:
            self.position_weights = np.full(32, 0.3, dtype=np.float32)

    def analyze_population_ranges(self, population: List[bytes], scores: List[int]):
        """Analyze which key ranges are performing well"""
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

                effective_bytes = max(1, min(effective_bytes, 32))
                improvement = 160 - score

                if effective_bytes not in range_improvements:
                    range_improvements[effective_bytes] = []
                range_improvements[effective_bytes].append(improvement)

            for byte_range, improvements in range_improvements.items():
                if improvements:
                    avg_improvement = statistics.mean(improvements)
                    if byte_range not in self.range_performance:
                        self.range_performance[byte_range] = []
                    self.range_performance[byte_range].append(avg_improvement)

                    if len(self.range_performance[byte_range]) > 10:
                        self.range_performance[byte_range] = self.range_performance[byte_range][-10:]

    def adapt_active_range(self, round_num: int, elite_scores: List[int]):
        """Adaptive range based on performance"""
        if round_num % self.config.RANGE_ADAPTATION_FREQ != 0:
            return

        with self.lock:
            old_range = self.current_active_bytes

            if len(self.range_performance) >= 2:
                current_avg_perf = 0
                if self.current_active_bytes in self.range_performance:
                    recent_perfs = self.range_performance[self.current_active_bytes]
                    current_avg_perf = statistics.mean(recent_perfs) if recent_perfs else 0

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
                    self.current_active_bytes < self.config.MAX_ACTIVE_BYTES):
                    self.current_active_bytes = min(self.current_active_bytes + 1,
                                                  self.config.MAX_ACTIVE_BYTES)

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

class HybridAtomics:
    """Atomics for hybrid GA-Cascade"""
    def __init__(self, config: HybridConfig):
        self.config = config
        self.global_best_score = Value('i', 160, lock=True)
        self.global_improvements = Value('L', 0, lock=True)
        self.global_evaluations = Value('L', 0, lock=True)
        self.best_key_bytes = Array('B', 32, lock=True)
        self.mutation_strength = Value('f', config.MUTATION_STRENGTH, lock=True)
        self.cascade_mode = Value('i', 0, lock=True)  # 0 = GA, 1 = Cascade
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

    def set_cascade_mode(self, enabled: bool):
        with self.cascade_mode.get_lock():
            self.cascade_mode.value = 1 if enabled else 0

    def is_cascade_mode(self) -> bool:
        with self.cascade_mode.get_lock():
            return self.cascade_mode.value == 1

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
        with self.cascade_mode.get_lock():
            cascade_mode = self.cascade_mode.value

        return {
            'best_score': best_score,
            'improvements': improvements,
            'evaluations': evaluations,
            'mutation_strength': mutation_strength,
            'cascade_mode': cascade_mode == 1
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
        
        # Ensure we have secp256k1 constants available
        try:
            self.curve_order = SECP256k1.order
            self.curve_p = SECP256k1.curve.p()
        except NameError:
            # Hardcoded secp256k1 constants
            self.curve_order = 0xFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFEBAAEDCE6AF48A03BBFD25E8CD0364141
            self.curve_p = 0xFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFEFFFFFC2F
            print("⚠️  CryptoOps using hardcoded secp256k1 constants")

    def scalar_mult_secp256k1(self, private_key: bytes) -> bytes:
        if len(private_key) != 32:
            raise ValueError("Private key must be 32 bytes")

        try:
            # Convert to integer and ensure it's in valid range
            priv_int = int.from_bytes(private_key, 'big')
            
            # Ensure private key is in valid range [1, n-1]
            if priv_int == 0 or priv_int >= self.curve_order:
                # Use modulo to bring into range, but ensure never 0
                priv_int = (priv_int % (self.curve_order - 1)) + 1
            
            # Convert back to bytes
            private_key = priv_int.to_bytes(32, 'big')
            
            if self.engine == 'coincurve':
                # Coincurve should now accept the validated key
                privkey = coincurve.PrivateKey(private_key)
                return privkey.public_key.format(compressed=True)
            else:
                # ecdsa should also work with validated key
                sk = SigningKey.from_string(private_key, curve=SECP256k1)
                vk = sk.verifying_key
                point = vk.pubkey.point

                x = point.x()
                y = point.y()
                prefix = 0x02 if (y % 2 == 0) else 0x03
                x_bytes = x.to_bytes(32, 'big')
                return bytes([prefix]) + x_bytes
        except Exception as e:
            # If still fails, return a safe default rather than crashing
            # This uses private key = 1 as fallback
            try:
                fallback_key = (1).to_bytes(32, 'big')
                if self.engine == 'coincurve':
                    privkey = coincurve.PrivateKey(fallback_key)
                    return privkey.public_key.format(compressed=True)
                else:
                    sk = SigningKey.from_string(fallback_key, curve=SECP256k1)
                    vk = sk.verifying_key
                    point = vk.pubkey.point
                    x = point.x()
                    y = point.y()
                    prefix = 0x02 if (y % 2 == 0) else 0x03
                    x_bytes = x.to_bytes(32, 'big')
                    return bytes([prefix]) + x_bytes
            except:
                # Ultimate fallback - return the generator point
                return b'\x02' + b'\x79\xbe\x66\x7e\xf9\xdc\xbb\xac\x55\xa0\x62\x95\xce\x87\x0b\x07\x02\x9b\xfc\xdb\x2d\xce\x28\xd9\x59\xf2\x81\x5b\x16\xf8\x17\x98'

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

def enhanced_fitness(hash160: bytes, target_hash: bytes) -> float:
    """Enhanced fitness with hex match weighting"""
    hd = hamming_distance_160(hash160, target_hash)
    hex_matches = sum(a == b for a, b in zip(hash160.hex(), target_hash.hex()))
    return hd - (hex_matches * 0.1)

class GAHybridEngine:
    """GA-Cascade Hybrid Engine"""

    def __init__(self, config: HybridConfig):
        self.config = config
        self.crypto = CryptoOps()
        self.feed_forward = FeedForwardIntelligence()  # INITIALIZE FEED FORWARD FIRST
        self.hex_manager = AdaptiveHexManager(config, self.feed_forward)  # Pass feed forward
        self.cascade_engine = CascadeEngine()
        self.atomics = HybridAtomics(config)

        # Population storage
        self.population = []
        self.scores = []
        self.elite_keys = []
        self.elite_scores = []

        self.target_hash = None

        print(f"🔥 GA-CASCADE HYBRID ENGINE with FULL FEED FORWARD initialized")
        print(f"🧬 GA Phase: Population {self.config.K_POOL}, Elite {self.config.ELITE_SIZE}")
        print(f"🧮 Cascade activation threshold: {self.config.CASCADE_ACTIVATION_THRESHOLD} bits")
        print(f"🧠 Feed Forward: ALL discoveries flow into future generations")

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
                
                # Check if we should switch to cascade mode
                if distance_int <= self.config.CASCADE_ACTIVATION_THRESHOLD and not self.atomics.is_cascade_mode():
                    print(f"      🧮 ACTIVATING CASCADE MODE at {distance_int} bits!")
                    self.atomics.set_cascade_mode(True)

            return distance_int
        except Exception:
            return 160

    def adaptive_mutate_key(self, key: bytes, strength: float) -> bytes:
        """Adaptive mutation for GA phase"""
        try:
            active_bytes = self.hex_manager.current_active_bytes
            max_range = self.hex_manager.get_active_range()

            key_int = int.from_bytes(key, 'big')
            
            # Ensure key is in valid range for secp256k1
            if key_int >= self.crypto.curve_order:
                key_int = (key_int % (self.crypto.curve_order - 1)) + 1
            
            if key_int > max_range:
                key_int = key_int % max_range
            key_int = max(1, key_int)

            mutations = []

            # Position-weighted byte mutations
            key_bytes = list(key)
            for byte_pos in range(min(active_bytes, 32)):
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

            # Ensure mutated key is valid
            mutated = bytes(key_bytes)
            mutated_int = int.from_bytes(mutated, 'big')
            if mutated_int == 0 or mutated_int >= self.crypto.curve_order:
                mutated_int = (mutated_int % (self.crypto.curve_order - 1)) + 1
                mutated = mutated_int.to_bytes(32, 'big')
            mutations.append(mutated)

            # Integer-level mutations
            for i in range(4):
                if random.random() < strength:
                    delta_range = max(1000, int(max_range * strength * 0.1))
                    delta = random.randint(-delta_range, delta_range)
                    new_int = max(1, min(key_int + delta, max_range))
                    
                    # Ensure valid for secp256k1
                    if new_int >= self.crypto.curve_order:
                        new_int = (new_int % (self.crypto.curve_order - 1)) + 1
                    
                    mutations.append(new_int.to_bytes(32, 'big'))

            # Bit flips
            if random.random() < strength:
                max_bit = min(255, active_bytes * 8 - 1)
                for _ in range(random.randint(1, 3)):
                    bit_pos = random.randint(0, max_bit)
                    new_int = key_int ^ (1 << bit_pos)
                    new_int = max(1, min(new_int, max_range))
                    
                    # Ensure valid for secp256k1
                    if new_int >= self.crypto.curve_order:
                        new_int = (new_int % (self.crypto.curve_order - 1)) + 1
                    
                    mutations.append(new_int.to_bytes(32, 'big'))

            return random.choice(mutations) if mutations else key

        except Exception:
            return key

    def cascade_evolve(self, base_keys: List[bytes]) -> List[bytes]:
        """Pure cascade evolution using ALL elite intelligence"""
        print(f"      🧮 Cascade evolution with {len(base_keys)} base keys...")
        
        # Use ALL elite keys for maximum intelligence sharing
        all_elite_keys = self.elite_keys[:] if self.elite_keys else base_keys
        print(f"      🧮 Using {len(all_elite_keys)} elite keys for intelligence")
        
        # Get cascade predictions from target hash AND all elite relationships
        cascade_predictions = self.cascade_engine.full_cascade_attack(self.target_hash, all_elite_keys)
        
        # Convert predictions to keys
        cascade_keys = []
        for pred_int in cascade_predictions:  # Don't limit - use ALL predictions
            try:
                if 0 < pred_int < self.cascade_engine.n:
                    # Ensure valid for secp256k1
                    if pred_int >= self.crypto.curve_order:
                        pred_int = (pred_int % (self.crypto.curve_order - 1)) + 1
                    key_bytes = pred_int.to_bytes(32, 'big')
                    cascade_keys.append(key_bytes)
            except:
                continue
        
        # CRITICAL: Apply mathematical relationships between ALL elites
        alpha = self.cascade_engine.alpha
        lambda_endo = self.cascade_engine.lambda_endo
        
        # Process ALL elite keys for maximum relationship discovery
        for elite_key in all_elite_keys:
            try:
                elite_int = int.from_bytes(elite_key, 'big')
                
                # Core mathematical relationships with target
                target_int = int.from_bytes(self.target_hash, 'big')
                
                # Direct mathematical variations - EXPANDED SET
                variations = [
                    (elite_int * alpha) % self.cascade_engine.n,
                    (elite_int * alpha * alpha) % self.cascade_engine.n,
                    (elite_int * alpha * alpha * alpha) % self.cascade_engine.n,
                    (elite_int + alpha) % self.cascade_engine.n,
                    (elite_int - alpha) % self.cascade_engine.n,
                    (elite_int ^ alpha) % self.cascade_engine.n,
                    (elite_int * lambda_endo) % self.cascade_engine.n,
                    (elite_int * 2) % self.cascade_engine.n,
                    (elite_int * 3) % self.cascade_engine.n,
                    (elite_int * 7) % self.cascade_engine.n,  # Alpha again
                    (elite_int * 49) % self.cascade_engine.n,  # Alpha^2
                    (elite_int * 343) % self.cascade_engine.n,  # Alpha^3
                    (elite_int // alpha) % self.cascade_engine.n if elite_int > alpha else elite_int,
                    (elite_int >> 1) % self.cascade_engine.n,  # Bit shifts
                    (elite_int << 1) % self.cascade_engine.n,
                    (elite_int >> 7) % self.cascade_engine.n,  # Alpha bit shift
                    (elite_int << 7) % self.cascade_engine.n,
                ]
                
                # Cross-elite relationships - EVERY elite relates to every other elite
                for other_elite in all_elite_keys[:20]:  # Top 20 for performance
                    try:
                        other_int = int.from_bytes(other_elite, 'big')
                        if other_int != elite_int:
                            cross_variations = [
                                (elite_int ^ other_int) % self.cascade_engine.n,
                                (elite_int + other_int) % self.cascade_engine.n,
                                abs(elite_int - other_int) % self.cascade_engine.n,
                                (elite_int * other_int) % self.cascade_engine.n if other_int < 2**32 else (elite_int ^ other_int),
                                ((elite_int + other_int) * alpha) % self.cascade_engine.n,
                                ((elite_int ^ other_int) * alpha) % self.cascade_engine.n,
                            ]
                            variations.extend(cross_variations)
                    except:
                        continue
                
                # Target-elite relationship exploration
                target_relationships = [
                    (elite_int ^ target_int) % self.cascade_engine.n,
                    (elite_int + target_int) % self.cascade_engine.n,
                    abs(elite_int - target_int) % self.cascade_engine.n,
                    ((elite_int ^ target_int) * alpha) % self.cascade_engine.n,
                    ((elite_int + target_int) * alpha) % self.cascade_engine.n,
                ]
                variations.extend(target_relationships)
                
                # Add all valid variations
                for var_int in variations:
                    try:
                        if 0 < var_int < self.cascade_engine.n:
                            # Ensure valid for secp256k1
                            if var_int >= self.crypto.curve_order:
                                var_int = (var_int % (self.crypto.curve_order - 1)) + 1
                            cascade_keys.append(var_int.to_bytes(32, 'big'))
                    except:
                        continue
                        
            except:
                continue
        
        # Mathematical bridge using hash160 intelligence
        target_hash_int = int.from_bytes(self.target_hash, 'big')
        for elite_key in all_elite_keys[:10]:  # Top 10 for bridge
            try:
                elite_int = int.from_bytes(elite_key, 'big')
                
                # Bridge calculations using hash160 as mathematical seed
                bridge_variations = [
                    (elite_int * target_hash_int) % self.cascade_engine.n,
                    (elite_int ^ target_hash_int) % self.cascade_engine.n,
                    ((elite_int + target_hash_int) * alpha) % self.cascade_engine.n,
                    ((elite_int - target_hash_int) * alpha) % self.cascade_engine.n,
                    (target_hash_int * alpha * alpha + elite_int) % self.cascade_engine.n,
                ]
                
                for bridge_int in bridge_variations:
                    try:
                        if 0 < bridge_int < self.cascade_engine.n:
                            # Ensure valid for secp256k1
                            if bridge_int >= self.crypto.curve_order:
                                bridge_int = (bridge_int % (self.crypto.curve_order - 1)) + 1
                            cascade_keys.append(bridge_int.to_bytes(32, 'big'))
                    except:
                        continue
            except:
                continue
        
        print(f"      🧮 Generated {len(cascade_keys)} cascade candidates from ALL elite intelligence")
        return cascade_keys

    def evolve_individual(self, base_key: bytes) -> List[bytes]:
        """Generate candidates using GA or Cascade"""
        if self.atomics.is_cascade_mode():
            # Use cascade evolution
            return self.cascade_evolve([base_key])
        else:
            # Use GA evolution
            candidates = []
            current_strength = self.atomics.atomic_get_all_stats()['mutation_strength']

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
                    child = bytearray(32)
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
        """Update elite pool"""
        if not self.population:
            return

        scored_individuals = list(zip(self.scores, self.population))
        scored_individuals.sort(key=lambda x: x[0])

        selected_elite = []
        used_keys = set()

        for score, key in scored_individuals:
            if score >= 160:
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

    def _analyze_and_feed_forward_elite_relationships(self):
        """Analyze and feed forward elite relationships"""
        if len(self.elite_keys) < 2:
            return
            
        # Analyze relationships between top elites
        for i in range(min(10, len(self.elite_keys))):
            for j in range(i + 1, min(10, len(self.elite_keys))):
                elite1 = self.elite_keys[i]
                elite2 = self.elite_keys[j]
                score1 = self.elite_scores[i]
                score2 = self.elite_scores[j]
                
                # Calculate relationship strength based on scores
                strength = (320 - score1 - score2) / 320.0
                
                # Feed forward different relationship types
                elite1_int = int.from_bytes(elite1, 'big')
                elite2_int = int.from_bytes(elite2, 'big')
                
                # XOR relationship
                if (elite1_int ^ elite2_int) % 7 == 0:
                    self.feed_forward.feed_forward_elite_relationship(
                        elite1, elite2, 'xor_alpha_mod', strength * 2.0
                    )
                
                # Addition relationship  
                if (elite1_int + elite2_int) % 7 == 0:
                    self.feed_forward.feed_forward_elite_relationship(
                        elite1, elite2, 'sum_alpha_mod', strength * 2.0
                    )
                
                # General mathematical relationship
                self.feed_forward.feed_forward_elite_relationship(
                    elite1, elite2, 'mathematical', strength
                )

    def inject_diversity(self):
        """Inject diversity based on current mode with FULL elite intelligence"""
        if not self.population:
            return

        num_to_replace = max(1, int(len(self.population) * 0.4))
        scored_individuals = list(zip(self.scores, range(len(self.population))))
        scored_individuals.sort(key=lambda x: x[0], reverse=True)

        fresh_count = 0
        for score, idx in scored_individuals[:num_to_replace]:
            try:
                if self.atomics.is_cascade_mode():
                    # In cascade mode, use ALL elite intelligence for generation
                    cascade_keys = self.cascade_evolve(self.elite_keys)  # Use ALL elites
                    if cascade_keys:
                        fresh_key = random.choice(cascade_keys)
                    else:
                        # Fallback: generate using mathematical relationships
                        if self.elite_keys:
                            base_elite = random.choice(self.elite_keys[:10])
                            base_int = int.from_bytes(base_elite, 'big')
                            alpha = self.cascade_engine.alpha
                            variations = [
                                (base_int * alpha) % self.cascade_engine.n,
                                (base_int + alpha) % self.cascade_engine.n,
                                (base_int ^ alpha) % self.cascade_engine.n,
                            ]
                            var_int = random.choice(variations)
                            fresh_key = var_int.to_bytes(32, 'big')
                        else:
                            fresh_key = self.hex_manager.generate_adaptive_key()
                else:
                    # In GA mode, use adaptive generation
                    fresh_key = self.hex_manager.generate_adaptive_key()
                
                fresh_score = self.score_key(fresh_key)
                self.population[idx] = fresh_key
                self.scores[idx] = fresh_score
                fresh_count += 1
            except Exception:
                continue

        mode = "cascade" if self.atomics.is_cascade_mode() else "GA"
        print(f"    💉 Injected {fresh_count} fresh {mode} keys using ALL elite intelligence")

    def run_optimization(self, target_hash_hex: str) -> dict:
        """Run hybrid GA-Cascade optimization"""

        # Parse target
        try:
            self.target_hash = bytes.fromhex(target_hash_hex.replace('0x', ''))
            if len(self.target_hash) != 20:
                raise ValueError(f"Target hash must be 40 hex characters (20 bytes)")
        except Exception as e:
            return {'error': f"Invalid target hash: {e}"}

        print(f"\n🎯 TARGET: {target_hash_hex}")
        print(f"🔥 Starting GA-CASCADE HYBRID optimization...")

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

        self.update_elite_pool()
        initial_stats = self.atomics.atomic_get_all_stats()
        print(f"🎯 Initial best: {initial_stats['best_score']} bits")

        # Main optimization loop
        for round_num in range(self.config.MAX_ROUNDS):
            try:
                round_start_stats = self.atomics.atomic_get_all_stats()
                round_start_time = time.time()
                mode = "CASCADE" if round_start_stats['cascade_mode'] else "GA"

                print(f"\n🔄 Round {round_num + 1}/{self.config.MAX_ROUNDS} [{mode} MODE]")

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
                                    
                                    # FEED FORWARD: Record this improvement
                                    if not self.atomics.is_cascade_mode():
                                        self.hex_manager.learn_from_mutation(base_key, candidate, improvement)
                                        learning_events += 1
                                    else:
                                        # Even in cascade mode, feed forward the success
                                        self.feed_forward.feed_forward_successful_mutation(
                                            base_key, candidate, improvement, 'cascade_evolution', 
                                            {'mode': 'cascade', 'generation': round_num}
                                        )
                                    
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

                # Update elite pool and FEED FORWARD elite relationships
                self.update_elite_pool()
                
                # FEED FORWARD: Analyze and record elite relationships
                if len(self.elite_keys) >= 2:
                    self._analyze_and_feed_forward_elite_relationships()

                round_end_stats = self.atomics.atomic_get_all_stats()

                # Only do GA-specific adaptive operations if in GA mode
                if not self.atomics.is_cascade_mode():
                    # CRITICAL: Keep ALL adaptive feedback mechanisms active
                    self.hex_manager.analyze_population_ranges(self.population, self.scores)
                    self.hex_manager.adapt_active_range(round_num, self.elite_scores)
                    self.hex_manager.apply_global_weight_decay()
                    
                    # Adaptive mutation strength adjustment
                    improved = round_end_stats['best_score'] < round_start_stats['best_score']
                    if improved:
                        new_strength = self.atomics.atomic_update_mutation_strength(self.config.MUTATION_DECAY)
                        if self.config.DETAILED_LOGGING and round_num % 5 == 0:
                            print(f"   🔧 Mutation strength decreased to {new_strength:.3f} (improvement)")
                    elif round_num % 5 == 0:
                        new_strength = self.atomics.atomic_update_mutation_strength(self.config.MUTATION_INCREASE)
                        if self.config.DETAILED_LOGGING:
                            print(f"   🔧 Mutation strength increased to {new_strength:.3f} (stagnation)")
                
                else:
                    # In cascade mode, still apply some adaptive feedback for diversity
                    if round_num % 10 == 0:
                        # Light weight decay to prevent total lock-in even in cascade
                        self.hex_manager.apply_global_weight_decay()
                        print(f"   🧮 Cascade mode: Applied light adaptive decay")

                # FEED FORWARD: Record generation wisdom
                generation_wisdom = {
                    'best_score': round_end_stats['best_score'],
                    'elite_count': len(self.elite_keys),
                    'learning_events': learning_events,
                    'mode': 'CASCADE' if round_end_stats['cascade_mode'] else 'GA',
                    'insights': [],
                    'breakthrough_positions': [],
                    'successful_ranges': []
                }
                
                # Add insights based on performance
                if round_end_stats['best_score'] < round_start_stats['best_score']:
                    generation_wisdom['insights'].append('improvement_achieved')
                if len(self.elite_keys) > 10:
                    generation_wisdom['insights'].append('strong_elite_pool')
                if self.atomics.is_cascade_mode():
                    generation_wisdom['insights'].append('cascade_mode_active')
                
                self.feed_forward.feed_forward_generation_wisdom(generation_wisdom)
                round_time = time.time() - round_start_time

                elite_mean = statistics.mean(self.elite_scores) if self.elite_scores else 160
                print(f"   Best: {round_end_stats['best_score']} bits")
                print(f"   Elite: {elite_mean:.1f} bits avg ({len(self.elite_scores)} individuals)")
                if not self.atomics.is_cascade_mode():
                    print(f"   Learning events: {learning_events}")
                print(f"   Round time: {round_time:.1f}s")

                # Diversity injection
                if round_num % 8 == 0:
                    self.inject_diversity()

                # Early termination for excellent results
                if round_end_stats['best_score'] <= 5:
                    print(f"\n🎉 EXCELLENT RESULT! Terminating at round {round_num + 1}")
                    break

            except Exception as e:
                print(f"   ❌ Round {round_num + 1} error: {e}")
                continue

        # Final results
        try:
            with self.atomics.start_time.get_lock():
                total_time = time.time() - self.atomics.start_time.value

            final_stats = self.atomics.atomic_get_all_stats()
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
                'cascade_activated': final_stats['cascade_mode'],
                'elite_mean': statistics.mean(self.elite_scores) if self.elite_scores else 160,
                'rounds_completed': min(round_num + 1, self.config.MAX_ROUNDS),
                'evals_per_second': final_stats['evaluations'] / total_time if total_time > 0 else 0,
                'final_mutation_strength': final_stats['mutation_strength'],
                'adaptive_hex_stats': self.hex_manager.get_detailed_stats()
            }
        except Exception as e:
            return {'error': str(e)}

def print_hybrid_analysis(results: dict):
    """Print comprehensive hybrid analysis"""
    print("\n" + "="*100)
    print("🔥 GA-CASCADE HYBRID ANALYSIS")
    print("="*100)

    if 'error' in results:
        print(f"❌ Analysis failed: {results['error']}")
        return

    print(f"🎯 Target:            {results['target_hash']}")
    print(f"🏆 Best Score:        {results['best_score']} bits")
    print(f"🔑 Best Key:          {results['best_key_int']}")
    print(f"⚡ Total Evals:       {results['total_evaluations']:,}")
    print(f"📈 Improvements:      {results['improvements']}")
    print(f"⏱️  Total Time:        {results['total_time']:.1f} seconds")
    print(f"🚀 Speed:             {results['evals_per_second']:,.0f} evals/second")
    print(f"🔄 Rounds:            {results['rounds_completed']}")
    print(f"🧮 Cascade Activated: {'YES' if results['cascade_activated'] else 'NO'}")
    print(f"🎛️  Final Mut Strength: {results.get('final_mutation_strength', 'N/A'):.3f}")

    # Show adaptive learning results if available
    if results.get('adaptive_hex_stats'):
        hex_stats = results['adaptive_hex_stats']
        print(f"\n🧠 ADAPTIVE LEARNING RESULTS:")
        print(f"   Final Active Bytes:     {hex_stats['current_active_bytes']}")
        print(f"   Final Max Value:        {hex_stats['max_value']}")
        print(f"   Active Positions:       {hex_stats['active_positions']}")
        print(f"   Learning Events:        {hex_stats['learning_events']}")
        print(f"   Avg Position Weight:    {hex_stats['avg_position_weight']:.3f}")

        if hex_stats.get('top_positions'):
            print(f"   🏆 Top Learned Positions:")
            for i, pos_info in enumerate(hex_stats['top_positions'][:3]):
                print(f"      pos{pos_info['position']}: weight={pos_info['weight']:.3f}, "
                      f"usage={pos_info['usage_count']:.0f}")

        if hex_stats.get('range_performance_summary'):
            print(f"   📊 Range Performance:")
            for byte_range, avg_perf in sorted(hex_stats['range_performance_summary'].items()):
                if avg_perf > 0:
                    print(f"      {byte_range} bytes: {avg_perf:.1f} avg improvement")

    # Performance analysis
    improvement_over_random = 80.0 - results['best_score']
    print(f"\n🔬 HYBRID PERFORMANCE ANALYSIS:")
    print(f"   vs Random Baseline:     {improvement_over_random:.1f} bits better")

    if results['cascade_activated']:
        print(f"   🧮 CASCADE MODE SUCCESS!")
        print(f"   🚨 GA successfully reduced hamming to cascade threshold")
        print(f"   🎯 Cascade formulas applied for final precision attack")
    
    if improvement_over_random > 20:
        print("   🚨 HYBRID BREAKTHROUGH - GA+Cascade combination is devastating!")
    elif improvement_over_random > 15:
        print("   🔥 MAJOR HYBRID SUCCESS - Significant algorithmic advantage!")
    elif improvement_over_random > 10:
        print("   ⚠️  STRONG HYBRID PATTERN - Notable improvement")
    else:
        print("   📊 MODERATE HYBRID IMPROVEMENT")

    print("="*100)

def run_hybrid_test():
    """Run the hybrid GA-Cascade test"""
    if not TARGET_HASH160 or len(TARGET_HASH160.replace('0x', '')) != 40:
        print("❌ Please set a valid 40-character hex TARGET_HASH160")
        return

    config = HybridConfig()
    config.CASCADE_ACTIVATION_THRESHOLD = CASCADE_ACTIVATION_THRESHOLD
    engine = GAHybridEngine(config)

    print(f"🔥 GA-CASCADE HYBRID ATTACK")
    print(f"🎯 Target: {TARGET_HASH160}")
    print(f"🧮 Cascade activation: ≤{CASCADE_ACTIVATION_THRESHOLD} bits")

    results = engine.run_optimization(TARGET_HASH160)
    print_hybrid_analysis(results)

    return results

# Main execution
if __name__ == "__main__":
    print("🔥 GA-CASCADE HYBRID ATTACK SYSTEM")
    print("="*70)
    print("🧬 Phase 1: Adaptive GA reduces hamming distance")
    print("🧮 Phase 2: Cascade formulas complete the attack")
    print("🎯 Automatic switching based on hamming threshold")
    print("🔧 CHANGE TARGET_HASH160 and CASCADE_ACTIVATION_THRESHOLD")
    print("="*70)

    run_hybrid_test()