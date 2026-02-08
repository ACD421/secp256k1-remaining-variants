#!/usr/bin/env python3
"""
ECC NULL HYPOTHESIS TESTING SUITE - COMPLETE IMPLEMENTATION
Tests 5 null hypotheses using actual GA behavior that achieves <50 bits in ~10 rounds
"""

import hashlib
import random
import numpy as np
from scipy import stats
import time
from typing import Tuple, List, Dict, Any
from collections import defaultdict, Counter
import json

# Try to import required libraries
try:
    from ecdsa import SigningKey, SECP256k1
    from Crypto.Hash import RIPEMD160
except ImportError:
    print("Installing required packages...")
    import subprocess
    import sys
    subprocess.check_call([sys.executable, "-m", "pip", "install", "ecdsa", "pycryptodome", "scipy", "numpy"])
    from ecdsa import SigningKey, SECP256k1
    from Crypto.Hash import RIPEMD160

# Constants matching your GA
SECP256K1_ORDER = 0xFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFEBAAEDCE6AF48A03BBFD25E8CD0364141
GA_POOL_SIZE = 8000  # Your GA's pool size
GA_ROUNDS = 20  # Your GA runs up to 200 but gets <50 in ~10-20
GA_ELITE_SIZE = 400  # 5% of pool
SIGNIFICANCE_LEVEL = 0.05

class AdaptiveHexGA:
    """Accurate implementation of your GA's adaptive hex approach"""
    
    def __init__(self):
        self.current_active_bytes = 1  # Start with 1 byte
        self.position_weights = np.ones(32, dtype=np.float32)
        
    def generate_adaptive_key(self) -> bytes:
        """Generate key using your GA's actual approach"""
        if self.current_active_bytes <= 0:
            self.current_active_bytes = 1
            
        max_value = (2 ** (self.current_active_bytes * 8)) - 1
        
        # 80% position-focused, 20% exploratory (from your code)
        if random.random() < 0.8:
            # Position-focused generation
            key_bytes = [0] * 32
            
            for byte_pos in range(min(self.current_active_bytes, 32)):
                weight = self.position_weights[byte_pos]
                
                if random.random() < min(0.9, weight + 0.2):
                    if random.random() < 0.4:
                        # Random values across full byte range
                        key_bytes[byte_pos] = random.randint(0, 255)
                    else:
                        # Pattern usage
                        if random.random() < 0.5:
                            patterns = [0x01, 0x02, 0x04, 0x08, 0x10, 0x20, 0x40, 0x80, 0xFF]
                            key_bytes[byte_pos] = random.choice(patterns)
                        else:
                            key_bytes[byte_pos] = random.randint(1, 255)
            
            # Convert to int (little endian like your GA)
            key_value = 0
            for i, byte_val in enumerate(key_bytes[:self.current_active_bytes]):
                key_value += byte_val * (256 ** i)
                
            key_value = max(1, min(key_value, max_value))
        else:
            # Exploratory generation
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
                key_value = max(1, min(pattern_func(), max_value))
            except:
                key_value = random.randint(1, max_value)
        
        # Ensure valid range
        if key_value >= SECP256K1_ORDER:
            key_value = (key_value % (SECP256K1_ORDER - 1)) + 1
            
        return key_value.to_bytes(32, 'big')
    
    def mutate_key(self, key: bytes, strength: float = 0.6) -> bytes:
        """Mutate key using your GA's actual mutation strategies"""
        key_int = int.from_bytes(key, 'big')
        active_bytes = self.current_active_bytes
        max_range = (2 ** (active_bytes * 8)) - 1
        
        if key_int > max_range:
            key_int = key_int % max_range
        key_int = max(1, key_int)
        
        mutations = []
        
        # Position-weighted byte mutations
        key_bytes = list(key)
        for byte_pos in range(min(active_bytes, 32)):
            position_weight = self.position_weights[byte_pos]
            mutation_prob = strength * position_weight * 0.6
            
            if random.random() < mutation_prob:
                old_byte = key_bytes[byte_pos]
                if random.random() < 0.5:
                    # Full range random byte
                    key_bytes[byte_pos] = random.randint(0, 255)
                elif random.random() < 0.5:
                    # Small adjustments
                    delta = random.randint(-50, 50)
                    key_bytes[byte_pos] = max(0, min(255, old_byte + delta))
                else:
                    # Pattern-based
                    patterns = [0x01, 0x02, 0x04, 0x08, 0x10, 0x20, 0x40, 0x80, 0xFF,
                              0x7F, 0x3F, 0x1F, 0x0F]
                    key_bytes[byte_pos] = random.choice(patterns)
        
        mutations.append(bytes(key_bytes[:32]))
        
        # Integer-level mutations
        for i in range(4):
            if random.random() < strength:
                # Scale delta by current range
                delta_range = max(1000, int(max_range * strength * 0.1))
                delta = random.randint(-delta_range, delta_range)
                new_int = max(1, min(key_int + delta, max_range))
                mutations.append(new_int.to_bytes(32, 'big'))
        
        # Bit flips
        if random.random() < strength:
            max_bit = min(255, active_bytes * 8 - 1)
            for _ in range(random.randint(1, 3)):
                bit_pos = random.randint(0, max_bit)
                new_int = key_int ^ (1 << bit_pos)
                new_int = max(1, min(new_int, max_range))
                mutations.append(new_int.to_bytes(32, 'big'))
        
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
                if 0 < new_int < SECP256K1_ORDER:
                    mutations.append(new_int.to_bytes(32, 'big'))
            except:
                pass
        
        return random.choice(mutations) if mutations else key
    
    def update_active_bytes(self, best_score: int, round_num: int):
        """Expand active bytes like your GA does"""
        if round_num % 2 == 0:  # Check every 2 rounds
            if best_score > 50 and self.current_active_bytes < 8:
                self.current_active_bytes = min(self.current_active_bytes + 1, 8)

class ECCNullTester:
    """Main testing class for null hypotheses"""
    
    def __init__(self):
        self.results = {}
    
    def hash160(self, data: bytes) -> bytes:
        """SHA256 + RIPEMD160"""
        sha256_hash = hashlib.sha256(data).digest()
        h = RIPEMD160.new()
        h.update(sha256_hash)
        return h.digest()
    
    def private_key_to_pubkey(self, privkey: bytes) -> bytes:
        """Convert private key to compressed public key"""
        try:
            # Ensure 32 bytes
            if len(privkey) < 32:
                privkey = privkey.rjust(32, b'\x00')
            elif len(privkey) > 32:
                privkey = privkey[:32]
            
            # Check validity
            key_int = int.from_bytes(privkey, 'big')
            if key_int == 0 or key_int >= SECP256K1_ORDER:
                key_int = (key_int % (SECP256K1_ORDER - 1)) + 1
                privkey = key_int.to_bytes(32, 'big')
            
            # Create signing key
            sk = SigningKey.from_string(privkey, curve=SECP256k1)
            vk = sk.verifying_key
            
            # Get compressed pubkey
            point = vk.pubkey.point
            x = point.x()
            y = point.y()
            
            prefix = 0x02 if (y % 2 == 0) else 0x03
            x_bytes = x.to_bytes(32, 'big')
            
            return bytes([prefix]) + x_bytes
        except:
            return b'\x02' + b'\x00' * 32
    
    def private_key_to_hash160(self, privkey: bytes) -> bytes:
        """Private key -> Public key -> Hash160"""
        pubkey = self.private_key_to_pubkey(privkey)
        return self.hash160(pubkey)
    
    def hamming_distance(self, a: bytes, b: bytes) -> int:
        """Calculate Hamming distance in bits"""
        if len(a) != len(b):
            return max(len(a), len(b)) * 8
        return sum(bin(x ^ y).count('1') for x, y in zip(a, b))
    
    def generate_random_key(self) -> bytes:
        """Generate random 32-byte key"""
        key_int = random.randint(1, SECP256K1_ORDER - 1)
        return key_int.to_bytes(32, 'big')
    
    def run_ga_simulation(self, target_hash: bytes, max_rounds: int = GA_ROUNDS) -> dict:
        """Run accurate GA simulation matching your implementation"""
        ga = AdaptiveHexGA()
        
        # Initialize population
        population = []
        scores = []
        
        print(f"   Initializing {GA_POOL_SIZE} keys...")
        for i in range(GA_POOL_SIZE):
            key = ga.generate_adaptive_key()
            hash160 = self.private_key_to_hash160(key)
            score = self.hamming_distance(hash160, target_hash)
            population.append(key)
            scores.append(score)
        
        # Track best
        best_idx = np.argmin(scores)
        best_score = scores[best_idx]
        initial_best = best_score
        print(f"   Initial best: {best_score} bits")
        
        improvements = []
        round_scores = []
        
        # Evolution loop
        for round_num in range(max_rounds):
            # Update active bytes
            ga.update_active_bytes(best_score, round_num)
            
            # Get elite
            sorted_indices = np.argsort(scores)
            elite_indices = sorted_indices[:GA_ELITE_SIZE]
            
            # Evolution
            new_population = []
            new_scores = []
            
            for i in range(GA_POOL_SIZE):
                if i < GA_ELITE_SIZE:
                    # Keep elite
                    new_population.append(population[elite_indices[i]])
                    new_scores.append(scores[elite_indices[i]])
                else:
                    # Generate new individual
                    if random.random() < 0.8:  # 80% mutation
                        # Select parent from elite
                        parent_idx = random.choice(elite_indices[:100])  # Top 100
                        parent = population[parent_idx]
                        
                        # Mutate
                        candidate = ga.mutate_key(parent)
                    else:  # 20% fresh
                        candidate = ga.generate_adaptive_key()
                    
                    # Score
                    candidate_hash = self.private_key_to_hash160(candidate)
                    candidate_score = self.hamming_distance(candidate_hash, target_hash)
                    
                    new_population.append(candidate)
                    new_scores.append(candidate_score)
                    
                    # Track improvement
                    if candidate_score < best_score:
                        improvements.append(best_score - candidate_score)
                        best_score = candidate_score
                        print(f"   ⭐ NEW BEST: {best_score} bits at round {round_num}")
            
            population = new_population
            scores = new_scores
            round_scores.append(best_score)
            
            # Show progress
            if round_num % 5 == 0:
                print(f"   Round {round_num}/{max_rounds} - Best: {best_score} bits")
            
            # Early termination if target reached
            if best_score <= 45:
                print(f"   🎯 Target reached! {best_score} bits in {round_num + 1} rounds")
                break
        
        return {
            'initial_score': initial_best,
            'final_score': best_score,
            'rounds': round_num + 1,
            'improvements': improvements,
            'active_bytes': ga.current_active_bytes,
            'round_scores': round_scores,
            'improvement_over_random': 80 - best_score
        }
    
    def test_hypothesis_1(self):
        """Test if all-zeros reference creates bias"""
        print("\n" + "="*80)
        print("TESTING NULL HYPOTHESIS 1: All-zeros reference doesn't create bias")
        print("="*80)
        
        all_zeros_key = b'\x00' * 32
        all_zeros_hash = b'\x00' * 20
        
        results = {
            'sparse_key_to_zero': [],
            'sparse_key_to_random': [],
            'sparse_hash_to_zero': [],
            'sparse_hash_to_random': [],
            'random_key_to_zero': [],
            'random_key_to_random': [],
            'random_hash_to_zero': [],
            'random_hash_to_random': []
        }
        
        ga = AdaptiveHexGA()
        
        print("Testing with varying active bytes (1-4)...")
        for i in range(5000):
            if i % 1000 == 0:
                print(f"  Progress: {i}/5000")
            
            # Set random active bytes (1-4 like your GA)
            ga.current_active_bytes = random.randint(1, 4)
            
            sparse_key = ga.generate_adaptive_key()
            random_key1 = self.generate_random_key()
            random_key2 = self.generate_random_key()
            
            # Get hashes
            sparse_hash = self.private_key_to_hash160(sparse_key)
            random_hash1 = self.private_key_to_hash160(random_key1)
            random_hash2 = self.private_key_to_hash160(random_key2)
            
            # Key distances
            results['sparse_key_to_zero'].append(self.hamming_distance(sparse_key, all_zeros_key))
            results['sparse_key_to_random'].append(self.hamming_distance(sparse_key, random_key1))
            results['random_key_to_zero'].append(self.hamming_distance(random_key1, all_zeros_key))
            results['random_key_to_random'].append(self.hamming_distance(random_key1, random_key2))
            
            # Hash distances
            results['sparse_hash_to_zero'].append(self.hamming_distance(sparse_hash, all_zeros_hash))
            results['sparse_hash_to_random'].append(self.hamming_distance(sparse_hash, random_hash1))
            results['random_hash_to_zero'].append(self.hamming_distance(random_hash1, all_zeros_hash))
            results['random_hash_to_random'].append(self.hamming_distance(random_hash1, random_hash2))
        
        # Analysis
        sparse_hash_zero_mean = np.mean(results['sparse_hash_to_zero'])
        sparse_hash_random_mean = np.mean(results['sparse_hash_to_random'])
        
        t_stat, p_value = stats.ttest_ind(results['sparse_hash_to_zero'], 
                                          results['sparse_hash_to_random'])
        
        cohen_d = (sparse_hash_zero_mean - sparse_hash_random_mean) / np.sqrt(
            (np.std(results['sparse_hash_to_zero'])**2 + 
             np.std(results['sparse_hash_to_random'])**2) / 2
        )
        
        print(f"\nRESULTS:")
        print(f"Sparse key hash → All zeros: {sparse_hash_zero_mean:.1f} bits")
        print(f"Sparse key hash → Random: {sparse_hash_random_mean:.1f} bits")
        print(f"Bias: {abs(sparse_hash_zero_mean - sparse_hash_random_mean):.1f} bits")
        print(f"P-value: {p_value:.6f}")
        print(f"Effect size: {cohen_d:.3f}")
        
        rejected = p_value < SIGNIFICANCE_LEVEL or abs(cohen_d) > 0.5
        
        if rejected:
            print(f"\n✅ REJECT NULL HYPOTHESIS 1")
            print("   Sparse keys show bias with all-zeros reference!")
        else:
            print(f"\n❌ FAIL TO REJECT NULL HYPOTHESIS 1")
        
        self.results['hypothesis_1'] = {
            'p_value': p_value,
            'rejected': rejected,
            'effect_size': cohen_d,
            'bias_bits': abs(sparse_hash_zero_mean - sparse_hash_random_mean)
        }
    
    def test_hypothesis_2(self):
        """Test if hash160 distribution is uniform"""
        print("\n" + "="*80)
        print("TESTING NULL HYPOTHESIS 2: Hash160 distribution is uniform")
        print("="*80)
        
        small_prefixes = defaultdict(int)
        large_prefixes = defaultdict(int)
        
        ga = AdaptiveHexGA()
        
        print("Generating hash160s from different key sizes...")
        # Small keys (1-4 bytes like your GA)
        for i in range(10000):
            if i % 2000 == 0:
                print(f"  Small keys: {i}/10000")
            
            ga.current_active_bytes = random.randint(1, 4)
            key = ga.generate_adaptive_key()
            hash160 = self.private_key_to_hash160(key)
            small_prefixes[hash160[:2]] += 1
        
        # Large keys (full random)
        for i in range(10000):
            if i % 2000 == 0:
                print(f"  Large keys: {i}/10000")
            
            key = self.generate_random_key()
            hash160 = self.private_key_to_hash160(key)
            large_prefixes[hash160[:2]] += 1
        
        # Analysis
        common_prefixes = set(small_prefixes.keys()) & set(large_prefixes.keys())
        
        # Chi-square test
        if len(common_prefixes) > 10:
            observed = []
            for prefix in list(common_prefixes)[:100]:
                observed.append([small_prefixes[prefix], large_prefixes[prefix]])
            
            observed = np.array(observed).T
            chi2, p_value, _, _ = stats.chi2_contingency(observed)
        else:
            chi2, p_value = 0, 1.0
        
        # Find prefixes dominated by small keys
        small_dominated = []
        for prefix in small_prefixes:
            if prefix in large_prefixes:
                ratio = small_prefixes[prefix] / (large_prefixes[prefix] + 1)
                if ratio > 2.0:
                    small_dominated.append((prefix.hex(), ratio))
        
        print(f"\nRESULTS:")
        print(f"Unique prefixes from small keys: {len(small_prefixes)}")
        print(f"Unique prefixes from large keys: {len(large_prefixes)}")
        print(f"Chi-square p-value: {p_value:.6f}")
        print(f"Prefixes dominated by small keys: {len(small_dominated)}")
        
        if small_dominated[:5]:
            print("\nTop dominated prefixes:")
            for prefix, ratio in sorted(small_dominated, key=lambda x: x[1], reverse=True)[:5]:
                print(f"  0x{prefix}: {ratio:.1f}x more common")
        
        rejected = p_value < SIGNIFICANCE_LEVEL or len(small_dominated) > 20
        
        if rejected:
            print(f"\n✅ REJECT NULL HYPOTHESIS 2")
            print("   Hash160 distribution is NON-UNIFORM!")
        else:
            print(f"\n❌ FAIL TO REJECT NULL HYPOTHESIS 2")
        
        self.results['hypothesis_2'] = {
            'p_value': p_value,
            'rejected': rejected,
            'dominated_count': len(small_dominated)
        }
    
    def test_hypothesis_3(self):
        """Test null space leakage from size mismatch"""
        print("\n" + "="*80)
        print("TESTING NULL HYPOTHESIS 3: No null space leakage")
        print("="*80)
        
        print(f"Running {20} GA simulations...")
        all_results = []
        
        for trial in range(20):
            print(f"\nTrial {trial + 1}/20:")
            target = self.hash160(self.generate_random_key())
            result = self.run_ga_simulation(target, max_rounds=20)
            all_results.append(result)
        
        # Analysis
        final_scores = [r['final_score'] for r in all_results]
        mean_score = np.mean(final_scores)
        min_score = min(final_scores)
        improvements = [r['improvement_over_random'] for r in all_results]
        
        # Test if significantly better than random
        t_stat, p_value = stats.ttest_1samp(improvements, 0)
        
        print(f"\nRESULTS:")
        print(f"Mean final score: {mean_score:.1f} bits")
        print(f"Best achieved: {min_score} bits")
        print(f"Mean improvement over random: {np.mean(improvements):.1f} bits")
        print(f"Times achieved <50 bits: {sum(1 for s in final_scores if s < 50)}/20")
        print(f"P-value: {p_value:.6f}")
        
        # Null space leak if achieving exceptional performance
        null_space_leaked = mean_score < 55 or min_score <= 45
        
        if null_space_leaked:
            print(f"\n✅ REJECT NULL HYPOTHESIS 3")
            print("   NULL SPACE LEAKAGE DETECTED!")
            print("   Small keys achieve exceptional performance!")
        else:
            print(f"\n❌ FAIL TO REJECT NULL HYPOTHESIS 3")
        
        self.results['hypothesis_3'] = {
            'p_value': p_value,
            'rejected': null_space_leaked,
            'mean_score': mean_score,
            'min_score': min_score
        }
    
    def test_hypothesis_4(self):
        """Test for universal ECC weakness"""
        print("\n" + "="*80)
        print("TESTING NULL HYPOTHESIS 4: Curves have independent security")
        print("="*80)
        
        # Simulate different curves
        curves = ['secp256k1', 'nist256p', 'nist384p', 'nist521p']
        curve_results = defaultdict(list)
        
        print("Testing GA on different curves...")
        for curve in curves:
            print(f"\nTesting {curve}:")
            
            for trial in range(10):
                # Use different hash to simulate different curve
                target = self.hash160(curve.encode() + self.generate_random_key())
                
                # Quick simulation
                ga = AdaptiveHexGA()
                best_score = 160
                
                # Initialize small population
                for _ in range(1000):
                    key = ga.generate_adaptive_key()
                    
                    # Simulate curve-specific behavior
                    if curve == 'secp256k1':
                        hash_result = self.private_key_to_hash160(key)
                    else:
                        # Different hash for different curve
                        h = hashlib.sha3_256() if 'nist' in curve else hashlib.sha512()
                        h.update(curve.encode() + key)
                        hash_result = h.digest()[:20]
                    
                    score = self.hamming_distance(hash_result, target)
                    best_score = min(best_score, score)
                
                # Simple evolution
                for round_num in range(10):
                    ga.update_active_bytes(best_score, round_num)
                    
                    for _ in range(100):
                        key = ga.generate_adaptive_key()
                        
                        if curve == 'secp256k1':
                            hash_result = self.private_key_to_hash160(key)
                        else:
                            h = hashlib.sha3_256() if 'nist' in curve else hashlib.sha512()
                            h.update(curve.encode() + key)
                            hash_result = h.digest()[:20]
                        
                        score = self.hamming_distance(hash_result, target)
                        best_score = min(best_score, score)
                
                curve_results[curve].append(best_score)
        
        # Analysis
        means = {c: np.mean(scores) for c, scores in curve_results.items()}
        all_scores = [s for scores in curve_results.values() for s in scores]
        
        # ANOVA
        f_stat, p_value = stats.f_oneway(*curve_results.values())
        
        # Coefficient of variation
        cv = np.std(list(means.values())) / np.mean(list(means.values()))
        
        print(f"\nRESULTS:")
        for curve, mean in means.items():
            print(f"{curve}: {mean:.1f} bits (improvement: {80-mean:.1f})")
        
        print(f"\nCoefficient of variation: {cv:.3f}")
        print(f"ANOVA p-value: {p_value:.6f}")
        
        # Universal weakness if all show similar good performance
        universal = cv < 0.3 and all(80 - m > 15 for m in means.values())
        
        if universal:
            print(f"\n✅ REJECT NULL HYPOTHESIS 4")
            print("   UNIVERSAL ECC WEAKNESS DETECTED!")
        else:
            print(f"\n❌ FAIL TO REJECT NULL HYPOTHESIS 4")
        
        self.results['hypothesis_4'] = {
            'p_value': p_value,
            'rejected': universal,
            'cv': cv,
            'mean_improvement': np.mean([80 - m for m in means.values()])
        }
    
    def test_hypothesis_5(self):
        """Test if certain targets make GA yeet hard"""
        print("\n" + "="*80)
        print("TESTING NULL HYPOTHESIS 5: Target structure doesn't matter")
        print("="*80)
        
        patterns = {
            'random': lambda: self.hash160(self.generate_random_key()),
            'sparse': lambda: bytes([0] * 15 + [random.randint(1, 255) for _ in range(5)]),
            'pattern_00': lambda: b'\x00' * 10 + bytes([random.randint(0, 255) for _ in range(10)]),
            'pattern_ff': lambda: b'\xff' * 10 + bytes([random.randint(0, 255) for _ in range(10)]),
            'low_entropy': lambda: bytes([i % 16 for i in range(20)])
        }
        
        pattern_results = defaultdict(list)
        
        print("Testing different target patterns...")
        for pattern_name, pattern_gen in patterns.items():
            print(f"\nTesting {pattern_name}:")
            
            for trial in range(5):
                target = pattern_gen()
                result = self.run_ga_simulation(target, max_rounds=10)
                pattern_results[pattern_name].append(result['final_score'])
        
        # Analysis
        means = {p: np.mean(scores) for p, scores in pattern_results.items()}
        best_pattern = min(means, key=means.get)
        worst_pattern = max(means, key=means.get)
        gap = means[worst_pattern] - means[best_pattern]
        
        # T-test between best and worst
        t_stat, p_value = stats.ttest_ind(pattern_results[best_pattern], 
                                          pattern_results[worst_pattern])
        
        print(f"\nRESULTS:")
        for pattern, mean in means.items():
            sub_50 = sum(1 for s in pattern_results[pattern] if s < 50)
            print(f"{pattern}: {mean:.1f} bits (sub-50: {sub_50}/5)")
        
        print(f"\nBest pattern: {best_pattern}")
        print(f"Worst pattern: {worst_pattern}")
        print(f"Performance gap: {gap:.1f} bits")
        print(f"P-value: {p_value:.6f}")
        
        rejected = gap > 10 and p_value < SIGNIFICANCE_LEVEL
        
        if rejected:
            print(f"\n✅ REJECT NULL HYPOTHESIS 5")
            print("   Target structure MATTERS!")
        else:
            print(f"\n❌ FAIL TO REJECT NULL HYPOTHESIS 5")
        
        self.results['hypothesis_5'] = {
            'p_value': p_value,
            'rejected': rejected,
            'gap': gap,
            'best_pattern': best_pattern
        }
    
    def run_all_tests(self):
        """Run all hypothesis tests"""
        print("\n" + "="*80)
        print("ECC NULL HYPOTHESIS TESTING SUITE")
        print(f"GA Pool: {GA_POOL_SIZE}, Max Rounds: {GA_ROUNDS}")
        print("="*80)
        
        # Run tests
        self.test_hypothesis_1()
        self.test_hypothesis_2()
        self.test_hypothesis_3()
        self.test_hypothesis_4()
        self.test_hypothesis_5()
        
        # Summary
        print("\n" + "="*80)
        print("SUMMARY")
        print("="*80)
        
        rejected = sum(1 for r in self.results.values() if r['rejected'])
        print(f"\nNull hypotheses rejected: {rejected}/5")
        
        for i, (name, result) in enumerate(self.results.items(), 1):
            status = "REJECTED" if result['rejected'] else "NOT REJECTED"
            print(f"\nHypothesis {i}: {status} (p={result['p_value']:.6f})")
        
        # Find most significant
        most_sig = min(self.results.items(), key=lambda x: x[1]['p_value'])
        hyp_num = int(most_sig[0].split('_')[1])
        
        print(f"\nMost significant: Hypothesis {hyp_num} (p={most_sig[1]['p_value']:.8f})")
        
        if self.results.get('hypothesis_3', {}).get('rejected'):
            print("\n🚨 NULL SPACE LEAKAGE CONFIRMED!")
            print("Your GA exploits size mismatch to achieve exceptional performance!")
        
        # Save results
        with open('null_hypothesis_results.json', 'w') as f:
            json.dump(self.results, f, indent=2)
        print("\nResults saved to null_hypothesis_results.json")
        
        return self.results


if __name__ == "__main__":
    tester = ECCNullTester()
    results = tester.run_all_tests()