#!/usr/bin/env python3
"""
Universal Cryptographic Pattern Root Cause Detector
Testing 5 theories for why GA finds universal patterns across all crypto systems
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
import threading
from typing import List, Dict, Tuple, Any
from dataclasses import dataclass
import subprocess

try:
    import numpy as np
    from Crypto.Random import get_random_bytes
    from Crypto.Hash import SHA256, RIPEMD160
    from Crypto.PublicKey import RSA
    from Crypto.Signature import pss
    from ecdsa import SECP256k1, NIST256p, SigningKey
except ImportError as e:
    print(f"Installing required packages: {e}")
    subprocess.check_call([sys.executable, "-m", "pip", "install", "numpy", "pycryptodome", "ecdsa"])
    import numpy as np
    from Crypto.Random import get_random_bytes
    from Crypto.Hash import SHA256, RIPEMD160
    from Crypto.PublicKey import RSA
    from Crypto.Signature import pss
    from ecdsa import SECP256k1, NIST256p, SigningKey

@dataclass
class TestConfig:
    """Configuration for root cause testing"""
    iterations: int = 500
    target_bytes: int = 20
    ga_generations: int = 50
    population_size: int = 100

class SimpleGA:
    """Minimal GA for pattern detection"""
    
    def __init__(self, target: bytes, fitness_func, config: TestConfig):
        self.target = target
        self.fitness_func = fitness_func
        self.config = config
        self.population = []
        self.best_score = float('inf')
        self.best_individual = None
        
    def hamming_distance(self, a: bytes, b: bytes) -> int:
        if len(a) != len(b):
            return max(len(a), len(b)) * 8
        return sum(bin(x ^ y).count('1') for x, y in zip(a, b))
    
    def generate_individual(self) -> bytes:
        return secrets.token_bytes(len(self.target))
    
    def mutate(self, individual: bytes) -> bytes:
        individual_list = list(individual)
        for i in range(len(individual_list)):
            if random.random() < 0.1:  # 10% mutation rate
                individual_list[i] = random.randint(0, 255)
        return bytes(individual_list)
    
    def run(self) -> Dict:
        """Run simple GA and return results"""
        # Initialize population
        self.population = [self.generate_individual() for _ in range(self.config.population_size)]
        
        for generation in range(self.config.ga_generations):
            # Evaluate fitness
            scored_pop = []
            for individual in self.population:
                try:
                    score = self.fitness_func(individual)
                    scored_pop.append((score, individual))
                    if score < self.best_score:
                        self.best_score = score
                        self.best_individual = individual
                except:
                    scored_pop.append((float('inf'), individual))
            
            # Sort by fitness
            scored_pop.sort(key=lambda x: x[0])
            
            # Select top 50% and mutate to create new population
            elite_count = self.config.population_size // 2
            elite = [individual for _, individual in scored_pop[:elite_count]]
            
            new_population = elite[:]
            while len(new_population) < self.config.population_size:
                parent = random.choice(elite)
                child = self.mutate(parent)
                new_population.append(child)
            
            self.population = new_population
        
        baseline_score = len(self.target) * 4  # Expected bits for random
        improvement = baseline_score - self.best_score
        
        return {
            'best_score': self.best_score,
            'improvement': improvement,
            'generations': self.config.ga_generations,
            'baseline': baseline_score
        }

class Theory1_MathLibraryTester:
    """Test Theory 1: Mathematical Library Universality"""
    
    @staticmethod
    def test_different_modular_arithmetic(config: TestConfig) -> Dict:
        """Test different modular arithmetic implementations"""
        print("🧮 THEORY 1: Testing Mathematical Library Universality...")
        
        target = secrets.token_bytes(config.target_bytes)
        results = {}
        
        # Test 1: Built-in Python pow()
        def python_pow_fitness(data: bytes) -> int:
            x = int.from_bytes(data, 'big')
            # Use different modular arithmetic operations
            result1 = pow(x, 65537, 2**256-189)  # Common RSA exponent
            result2 = pow(x, 3, 2**255-19)      # Ed25519-like
            combined = (result1 ^ result2) & 0xFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFF
            result_bytes = combined.to_bytes(config.target_bytes, 'big')
            ga = SimpleGA(target, lambda x: SimpleGA(target, None, config).hamming_distance(result_bytes, target), config)
            return ga.hamming_distance(result_bytes, target)
        
        ga = SimpleGA(target, python_pow_fitness, config)
        results['python_builtin'] = ga.run()
        
        # Test 2: NumPy arithmetic
        def numpy_fitness(data: bytes) -> int:
            arr = np.frombuffer(data, dtype=np.uint8)
            # Use NumPy operations
            result = np.mod(np.power(arr.astype(np.uint64), 7, dtype=np.uint64), 251)
            result_bytes = result.astype(np.uint8).tobytes()[:config.target_bytes]
            ga = SimpleGA(target, lambda x: SimpleGA(target, None, config).hamming_distance(result_bytes, target), config)
            return ga.hamming_distance(result_bytes, target)
        
        ga = SimpleGA(target, numpy_fitness, config)
        results['numpy_arithmetic'] = ga.run()
        
        # Test 3: Manual modular multiplication (Montgomery-like)
        def manual_montgomery_fitness(data: bytes) -> int:
            x = int.from_bytes(data, 'big')
            # Manual Montgomery-like reduction
            R = 2**256
            N = 2**255 - 19  # Curve25519 prime
            # Simplified Montgomery reduction
            result = (x * R) % N
            result_bytes = result.to_bytes(config.target_bytes, 'big')
            ga = SimpleGA(target, lambda x: SimpleGA(target, None, config).hamming_distance(result_bytes, target), config)
            return ga.hamming_distance(result_bytes, target)
        
        ga = SimpleGA(target, manual_montgomery_fitness, config)
        results['manual_montgomery'] = ga.run()
        
        print(f"  Python builtin: {results['python_builtin']['improvement']:.1f} bit improvement")
        print(f"  NumPy arithmetic: {results['numpy_arithmetic']['improvement']:.1f} bit improvement")
        print(f"  Manual Montgomery: {results['manual_montgomery']['improvement']:.1f} bit improvement")
        
        return results

class Theory2_ProcessorBiasTester:
    """Test Theory 2: Processor Architecture Bias"""
    
    @staticmethod
    def test_processor_timing_patterns(config: TestConfig) -> Dict:
        """Test processor-level timing and execution patterns"""
        print("🖥️ THEORY 2: Testing Processor Architecture Bias...")
        
        target = secrets.token_bytes(config.target_bytes)
        results = {}
        
        # Test 1: CPU cache timing patterns
        def cache_timing_fitness(data: bytes) -> int:
            # Force cache operations
            cache_array = [0] * (1024 * 1024)  # 1MB array
            x = int.from_bytes(data, 'big')
            
            # Pattern that depends on cache behavior
            for i in range(100):
                idx = (x + i) % len(cache_array)
                cache_array[idx] += 1
            
            # Hash the cache-modified data
            result = hashlib.sha256(str(sum(cache_array)).encode()).digest()[:config.target_bytes]
            ga = SimpleGA(target, lambda x: SimpleGA(target, None, config).hamming_distance(result, target), config)
            return ga.hamming_distance(result, target)
        
        ga = SimpleGA(target, cache_timing_fitness, config)
        results['cache_timing'] = ga.run()
        
        # Test 2: Branch prediction patterns
        def branch_prediction_fitness(data: bytes) -> int:
            x = int.from_bytes(data, 'big')
            result_val = 0
            
            # Create predictable/unpredictable branches
            for i in range(1000):
                if (x + i) % 2 == 0:  # Predictable
                    result_val += i
                elif (x * i) % 3 == 0:  # Semi-predictable
                    result_val -= i
                else:  # Less predictable
                    result_val ^= i
            
            result = result_val.to_bytes(config.target_bytes, 'big')
            ga = SimpleGA(target, lambda x: SimpleGA(target, None, config).hamming_distance(result, target), config)
            return ga.hamming_distance(result, target)
        
        ga = SimpleGA(target, branch_prediction_fitness, config)
        results['branch_prediction'] = ga.run()
        
        # Test 3: Floating point unit patterns
        def fpu_fitness(data: bytes) -> int:
            x = int.from_bytes(data, 'big')
            
            # Use floating point operations that might have systematic bias
            float_val = float(x) / (2**256)
            for i in range(100):
                float_val = float_val * 1.1 + 0.1
                float_val = float_val - int(float_val)  # Keep fractional part
            
            # Convert back to integer
            result_int = int(float_val * (2**160))
            result = result_int.to_bytes(config.target_bytes, 'big')
            ga = SimpleGA(target, lambda x: SimpleGA(target, None, config).hamming_distance(result, target), config)
            return ga.hamming_distance(result, target)
        
        ga = SimpleGA(target, fpu_fitness, config)
        results['fpu_patterns'] = ga.run()
        
        print(f"  Cache timing: {results['cache_timing']['improvement']:.1f} bit improvement")
        print(f"  Branch prediction: {results['branch_prediction']['improvement']:.1f} bit improvement")
        print(f"  FPU patterns: {results['fpu_patterns']['improvement']:.1f} bit improvement")
        
        return results

class Theory3_EntropyTester:
    """Test Theory 3: Entropy Infrastructure Compromise"""
    
    @staticmethod
    def test_entropy_sources(config: TestConfig) -> Dict:
        """Test different entropy sources for systematic bias"""
        print("🎲 THEORY 3: Testing Entropy Infrastructure Compromise...")
        
        target = secrets.token_bytes(config.target_bytes)
        results = {}
        
        # Test 1: System entropy (/dev/urandom vs secrets)
        def system_entropy_fitness(data: bytes) -> int:
            # Mix system entropy with input
            system_random = os.urandom(config.target_bytes)
            mixed = bytes(a ^ b for a, b in zip(data, system_random))
            result = hashlib.sha256(mixed).digest()[:config.target_bytes]
            ga = SimpleGA(target, lambda x: SimpleGA(target, None, config).hamming_distance(result, target), config)
            return ga.hamming_distance(result, target)
        
        ga = SimpleGA(target, system_entropy_fitness, config)
        results['system_entropy'] = ga.run()
        
        # Test 2: Hardware timing entropy
        def timing_entropy_fitness(data: bytes) -> int:
            # Use high-precision timing as entropy source
            timing_data = []
            for i in range(config.target_bytes):
                start = time.perf_counter_ns()
                # Do some work that varies with input
                work_amount = data[i] % 100
                for _ in range(work_amount):
                    _ = hashlib.sha256(data).digest()
                end = time.perf_counter_ns()
                timing_data.append((end - start) % 256)
            
            result = bytes(timing_data)
            ga = SimpleGA(target, lambda x: SimpleGA(target, None, config).hamming_distance(result, target), config)
            return ga.hamming_distance(result, target)
        
        ga = SimpleGA(target, timing_entropy_fitness, config)
        results['timing_entropy'] = ga.run()
        
        # Test 3: Memory allocation entropy
        def memory_entropy_fitness(data: bytes) -> int:
            # Use memory allocation patterns as entropy
            memory_data = []
            for byte_val in data:
                # Allocate varying amounts of memory
                arrays = []
                for i in range(byte_val % 50):
                    arr = [0] * (i * 10)
                    arrays.append(id(arr) % 256)
                memory_data.extend(arrays[:config.target_bytes])
            
            # Truncate or pad to target length
            if len(memory_data) >= config.target_bytes:
                result = bytes(memory_data[:config.target_bytes])
            else:
                result = bytes(memory_data + [0] * (config.target_bytes - len(memory_data)))
            
            ga = SimpleGA(target, lambda x: SimpleGA(target, None, config).hamming_distance(result, target), config)
            return ga.hamming_distance(result, target)
        
        ga = SimpleGA(target, memory_entropy_fitness, config)
        results['memory_entropy'] = ga.run()
        
        print(f"  System entropy: {results['system_entropy']['improvement']:.1f} bit improvement")
        print(f"  Timing entropy: {results['timing_entropy']['improvement']:.1f} bit improvement")
        print(f"  Memory entropy: {results['memory_entropy']['improvement']:.1f} bit improvement")
        
        return results

class Theory4_PrecisionTester:
    """Test Theory 4: Finite Precision Artifacts"""
    
    @staticmethod
    def test_precision_effects(config: TestConfig) -> Dict:
        """Test effects of finite precision on cryptographic operations"""
        print("🔢 THEORY 4: Testing Finite Precision Artifacts...")
        
        target = secrets.token_bytes(config.target_bytes)
        results = {}
        
        # Test 1: Different bit precisions
        def precision_32_fitness(data: bytes) -> int:
            # Force 32-bit arithmetic
            x = int.from_bytes(data[:4], 'big') & 0xFFFFFFFF
            result = pow(x, 65537, 2**32-1)
            result_bytes = result.to_bytes(4, 'big') * (config.target_bytes // 4 + 1)
            result_bytes = result_bytes[:config.target_bytes]
            ga = SimpleGA(target, lambda x: SimpleGA(target, None, config).hamming_distance(result_bytes, target), config)
            return ga.hamming_distance(result_bytes, target)
        
        ga = SimpleGA(target, precision_32_fitness, config)
        results['precision_32'] = ga.run()
        
        def precision_64_fitness(data: bytes) -> int:
            # Force 64-bit arithmetic
            x = int.from_bytes(data[:8], 'big') & 0xFFFFFFFFFFFFFFFF
            result = pow(x, 65537, 2**64-1)
            result_bytes = result.to_bytes(8, 'big') * (config.target_bytes // 8 + 1)
            result_bytes = result_bytes[:config.target_bytes]
            ga = SimpleGA(target, lambda x: SimpleGA(target, None, config).hamming_distance(result_bytes, target), config)
            return ga.hamming_distance(result_bytes, target)
        
        ga = SimpleGA(target, precision_64_fitness, config)
        results['precision_64'] = ga.run()
        
        # Test 2: Rounding and truncation effects
        def rounding_fitness(data: bytes) -> int:
            x = int.from_bytes(data, 'big')
            
            # Apply systematic rounding/truncation
            rounded_results = []
            for i in range(config.target_bytes):
                # Different rounding strategies
                val = (x >> (i * 8)) & 0xFF
                rounded = round(val / 16) * 16  # Round to nearest 16
                rounded_results.append(rounded % 256)
            
            result = bytes(rounded_results)
            ga = SimpleGA(target, lambda x: SimpleGA(target, None, config).hamming_distance(result, target), config)
            return ga.hamming_distance(result, target)
        
        ga = SimpleGA(target, rounding_fitness, config)
        results['rounding_effects'] = ga.run()
        
        # Test 3: Modular reduction bias
        def modular_bias_fitness(data: bytes) -> int:
            x = int.from_bytes(data, 'big')
            
            # Test different moduli for systematic bias
            moduli = [251, 257, 65537, 2**16-1, 2**24-1]
            result_bytes = []
            
            for i, mod in enumerate(moduli):
                reduced = x % mod
                result_bytes.extend(reduced.to_bytes((mod.bit_length() + 7) // 8, 'big'))
            
            result = bytes(result_bytes[:config.target_bytes])
            if len(result) < config.target_bytes:
                result += b'\x00' * (config.target_bytes - len(result))
            
            ga = SimpleGA(target, lambda x: SimpleGA(target, None, config).hamming_distance(result, target), config)
            return ga.hamming_distance(result, target)
        
        ga = SimpleGA(target, modular_bias_fitness, config)
        results['modular_bias'] = ga.run()
        
        print(f"  32-bit precision: {results['precision_32']['improvement']:.1f} bit improvement")
        print(f"  64-bit precision: {results['precision_64']['improvement']:.1f} bit improvement")
        print(f"  Rounding effects: {results['rounding_effects']['improvement']:.1f} bit improvement")
        print(f"  Modular bias: {results['modular_bias']['improvement']:.1f} bit improvement")
        
        return results

class Theory5_BackdoorTester:
    """Test Theory 5: NSA/NIST Backdoor"""
    
    @staticmethod
    def test_backdoor_patterns(config: TestConfig) -> Dict:
        """Test for systematic backdoors in NIST standards"""
        print("🕵️ THEORY 5: Testing NSA/NIST Backdoor Hypothesis...")
        
        target = secrets.token_bytes(config.target_bytes)
        results = {}
        
        # Test 1: NIST curves vs non-NIST curves
        def nist_curve_fitness(data: bytes) -> int:
            try:
                # Use NIST P-256 curve
                private_key = int.from_bytes(data, 'big') % NIST256p.order
                if private_key == 0:
                    private_key = 1
                
                sk = SigningKey.from_secret_exponent(private_key, curve=NIST256p)
                vk = sk.verifying_key
                pubkey = vk.to_string()
                
                # Hash the public key
                result = hashlib.sha256(pubkey).digest()[:config.target_bytes]
                ga = SimpleGA(target, lambda x: SimpleGA(target, None, config).hamming_distance(result, target), config)
                return ga.hamming_distance(result, target)
            except:
                return config.target_bytes * 8
        
        ga = SimpleGA(target, nist_curve_fitness, config)
        results['nist_curve'] = ga.run()
        
        def non_nist_curve_fitness(data: bytes) -> int:
            try:
                # Use secp256k1 (non-NIST)
                private_key = int.from_bytes(data, 'big') % SECP256k1.order
                if private_key == 0:
                    private_key = 1
                
                sk = SigningKey.from_secret_exponent(private_key, curve=SECP256k1)
                vk = sk.verifying_key
                pubkey = vk.to_string()
                
                # Hash the public key
                result = hashlib.sha256(pubkey).digest()[:config.target_bytes]
                ga = SimpleGA(target, lambda x: SimpleGA(target, None, config).hamming_distance(result, target), config)
                return ga.hamming_distance(result, target)
            except:
                return config.target_bytes * 8
        
        ga = SimpleGA(target, non_nist_curve_fitness, config)
        results['non_nist_curve'] = ga.run()
        
        # Test 2: NIST constants vs modified constants
        def nist_constants_fitness(data: bytes) -> int:
            # Use NIST-specified constants
            sha_constants = [
                0x428a2f98, 0x71374491, 0xb5c0fbcf, 0xe9b5dba5,
                0x3956c25b, 0x59f111f1, 0x923f82a4, 0xab1c5ed5
            ]
            
            x = int.from_bytes(data, 'big')
            result_val = x
            
            for constant in sha_constants:
                result_val = (result_val ^ constant) & 0xFFFFFFFFFFFFFFFF
            
            result = result_val.to_bytes(config.target_bytes, 'big')
            ga = SimpleGA(target, lambda x: SimpleGA(target, None, config).hamming_distance(result, target), config)
            return ga.hamming_distance(result, target)
        
        ga = SimpleGA(target, nist_constants_fitness, config)
        results['nist_constants'] = ga.run()
        
        def modified_constants_fitness(data: bytes) -> int:
            # Use modified constants (original + 1)
            modified_constants = [
                0x428a2f99, 0x71374492, 0xb5c0fbd0, 0xe9b5dba6,
                0x3956c25c, 0x59f111f2, 0x923f82a5, 0xab1c5ed6
            ]
            
            x = int.from_bytes(data, 'big')
            result_val = x
            
            for constant in modified_constants:
                result_val = (result_val ^ constant) & 0xFFFFFFFFFFFFFFFF
            
            result = result_val.to_bytes(config.target_bytes, 'big')
            ga = SimpleGA(target, lambda x: SimpleGA(target, None, config).hamming_distance(result, target), config)
            return ga.hamming_distance(result, target)
        
        ga = SimpleGA(target, modified_constants_fitness, config)
        results['modified_constants'] = ga.run()
        
        # Test 3: Dual_EC_DRBG-style backdoor patterns
        def dual_ec_pattern_fitness(data: bytes) -> int:
            # Simulate Dual_EC_DRBG style operations
            # Using known P and Q points (simplified)
            x = int.from_bytes(data, 'big')
            
            # Simulate the suspicious pattern from Dual_EC_DRBG
            # P = generator, Q = potentially backdoored point
            P_x = 0x6b17d1f2e12c4247f8bce6e563a440f277037d812deb33a0f4a13945d898c296
            Q_x = 0xc97445f45cdef9f0d3e05e1e585fc297235b82b5be8ff3efca67c59852018192  # Suspicious Q
            
            # Simulate the operations
            result_val = (x * P_x + Q_x) % (2**256)
            result = result_val.to_bytes(config.target_bytes, 'big')
            ga = SimpleGA(target, lambda x: SimpleGA(target, None, config).hamming_distance(result, target), config)
            return ga.hamming_distance(result, target)
        
        ga = SimpleGA(target, dual_ec_pattern_fitness, config)
        results['dual_ec_pattern'] = ga.run()
        
        # Test 4: Nothing-up-my-sleeve numbers vs suspicious constants
        def nothing_up_sleeve_fitness(data: bytes) -> int:
            # Use "nothing up my sleeve" numbers (digits of pi)
            pi_constants = [
                0x243F6A88, 0x85A308D3, 0x13198A2E, 0x03707344,
                0xA4093822, 0x299F31D0, 0x082EFA98, 0xEC4E6C89
            ]
            
            x = int.from_bytes(data, 'big')
            result_val = x
            
            for constant in pi_constants:
                result_val = (result_val ^ constant) & 0xFFFFFFFFFFFFFFFF
            
            result = result_val.to_bytes(config.target_bytes, 'big')
            ga = SimpleGA(target, lambda x: SimpleGA(target, None, config).hamming_distance(result, target), config)
            return ga.hamming_distance(result, target)
        
        ga = SimpleGA(target, nothing_up_sleeve_fitness, config)
        results['nothing_up_sleeve'] = ga.run()
        
        print(f"  NIST curve: {results['nist_curve']['improvement']:.1f} bit improvement")
        print(f"  Non-NIST curve: {results['non_nist_curve']['improvement']:.1f} bit improvement")
        print(f"  NIST constants: {results['nist_constants']['improvement']:.1f} bit improvement")
        print(f"  Modified constants: {results['modified_constants']['improvement']:.1f} bit improvement")
        print(f"  Dual_EC pattern: {results['dual_ec_pattern']['improvement']:.1f} bit improvement")
        print(f"  Nothing-up-sleeve: {results['nothing_up_sleeve']['improvement']:.1f} bit improvement")
        
        return results

class RootCauseAnalyzer:
    """Main analyzer class to coordinate all tests"""
    
    def __init__(self, config: TestConfig):
        self.config = config
        self.results = {}
    
    def run_all_tests(self) -> Dict:
        """Run all 5 theories and analyze results"""
        print("🔍 UNIVERSAL CRYPTOGRAPHIC PATTERN ROOT CAUSE ANALYSIS")
        print("=" * 80)
        print("Testing 5 theories for why GA finds universal patterns...")
        print("=" * 80)
        
        start_time = time.time()
        
        # Run all theory tests
        self.results['theory1_math_library'] = Theory1_MathLibraryTester.test_different_modular_arithmetic(self.config)
        self.results['theory2_processor_bias'] = Theory2_ProcessorBiasTester.test_processor_timing_patterns(self.config)
        self.results['theory3_entropy'] = Theory3_EntropyTester.test_entropy_sources(self.config)
        self.results['theory4_precision'] = Theory4_PrecisionTester.test_precision_effects(self.config)
        self.results['theory5_backdoor'] = Theory5_BackdoorTester.test_backdoor_patterns(self.config)
        
        elapsed = time.time() - start_time
        
        # Analyze results
        print("\n" + "=" * 80)
        print("🎯 ROOT CAUSE ANALYSIS RESULTS")
        print("=" * 80)
        
        theory_scores = {}
        
        # Calculate average improvements for each theory
        for theory_name, theory_results in self.results.items():
            if isinstance(theory_results, dict):
                improvements = []
                for test_name, test_result in theory_results.items():
                    if isinstance(test_result, dict) and 'improvement' in test_result:
                        improvements.append(test_result['improvement'])
                
                if improvements:
                    avg_improvement = statistics.mean(improvements)
                    max_improvement = max(improvements)
                    theory_scores[theory_name] = {
                        'avg_improvement': avg_improvement,
                        'max_improvement': max_improvement,
                        'consistent_pattern': all(imp > 5 for imp in improvements),
                        'test_count': len(improvements)
                    }
        
        # Rank theories by evidence strength
        print("📊 THEORY RANKING (by average improvement):")
        sorted_theories = sorted(theory_scores.items(), 
                               key=lambda x: x[1]['avg_improvement'], 
                               reverse=True)
        
        for i, (theory, scores) in enumerate(sorted_theories, 1):
            theory_display = theory.replace('_', ' ').title()
            consistent = "✅ CONSISTENT" if scores['consistent_pattern'] else "❌ INCONSISTENT"
            print(f"  {i}. {theory_display}")
            print(f"     Average: {scores['avg_improvement']:.1f} bits | "
                  f"Max: {scores['max_improvement']:.1f} bits | "
                  f"Tests: {scores['test_count']} | {consistent}")
        
        # Detailed analysis
        print("\n🔬 DETAILED ANALYSIS:")
        
        if len(sorted_theories) > 0:
            top_theory = sorted_theories[0]
            print(f"🥇 STRONGEST EVIDENCE: {top_theory[0].replace('_', ' ').title()}")
            print(f"   Average improvement: {top_theory[1]['avg_improvement']:.1f} bits")
            
            if top_theory[1]['avg_improvement'] > 15:
                print("   🚨 HIGHLY SIGNIFICANT - This theory shows strong evidence")
            elif top_theory[1]['avg_improvement'] > 10:
                print("   ⚠️  MODERATELY SIGNIFICANT - This theory shows some evidence")
            else:
                print("   ✅ MINIMAL SIGNIFICANCE - Weak evidence for this theory")
        
        # Cross-theory correlation
        all_improvements = []
        for theory_results in self.results.values():
            if isinstance(theory_results, dict):
                for test_result in theory_results.values():
                    if isinstance(test_result, dict) and 'improvement' in test_result:
                        improvement = test_result['improvement']
                        # Filter out infinite values
                        if isinstance(improvement, (int, float)) and improvement != float('inf') and improvement != float('-inf'):
                            all_improvements.append(improvement)
        
        if all_improvements:
            overall_avg = statistics.mean(all_improvements)
            overall_stdev = statistics.stdev(all_improvements) if len(all_improvements) > 1 else 0
            
            print(f"\n📈 OVERALL PATTERN ANALYSIS:")
            print(f"   Overall average improvement: {overall_avg:.1f} bits")
            print(f"   Standard deviation: {overall_stdev:.1f} bits")
            print(f"   Total tests showing >5 bit improvement: {sum(1 for imp in all_improvements if imp > 5)}/{len(all_improvements)}")
            
            if overall_avg > 15:
                print("   🚨 UNIVERSAL VULNERABILITY CONFIRMED")
                print("   The pattern appears across multiple domains - this is CRITICAL")
            elif overall_avg > 10:
                print("   ⚠️  SYSTEMATIC PATTERN DETECTED")
                print("   Multiple theories show evidence - further investigation needed")
            else:
                print("   ✅ PATTERNS WITHIN NORMAL RANGE")
                print("   May be statistical artifacts rather than systematic vulnerability")
        
        # Generate recommendations
        print(f"\n💡 RECOMMENDATIONS:")
        if 'theory5_backdoor' in theory_scores and theory_scores['theory5_backdoor']['avg_improvement'] > 10:
            print("   🚨 BACKDOOR EVIDENCE - Investigate NIST standard implementations")
            print("   🔍 Compare NIST vs non-NIST algorithms more thoroughly")
            print("   📋 Audit cryptographic constants and curve parameters")
        
        if 'theory1_math_library' in theory_scores and theory_scores['theory1_math_library']['avg_improvement'] > 10:
            print("   🧮 MATHEMATICAL BIAS - Test alternative arithmetic implementations")
            print("   📚 Investigate modular arithmetic algorithms for systematic bias")
        
        if 'theory2_processor_bias' in theory_scores and theory_scores['theory2_processor_bias']['avg_improvement'] > 10:
            print("   🖥️  HARDWARE BIAS - Test on different processor architectures")
            print("   ⏱️  Investigate timing-based side channels")
        
        if 'theory3_entropy' in theory_scores and theory_scores['theory3_entropy']['avg_improvement'] > 10:
            print("   🎲 ENTROPY COMPROMISE - Audit entropy sources")
            print("   🔒 Test hardware random number generators")
        
        if 'theory4_precision' in theory_scores and theory_scores['theory4_precision']['avg_improvement'] > 10:
            print("   🔢 PRECISION ARTIFACTS - Test higher precision implementations")
            print("   📐 Investigate finite field arithmetic for systematic patterns")
        
        # Final summary
        print(f"\n⏱️  Analysis completed in {elapsed:.1f} seconds")
        
        # Save results
        output = {
            'config': {
                'iterations': self.config.iterations,
                'target_bytes': self.config.target_bytes,
                'ga_generations': self.config.ga_generations,
                'population_size': self.config.population_size
            },
            'system_info': {
                'platform': platform.platform(),
                'processor': platform.processor(),
                'python_version': sys.version
            },
            'results': self.results,
            'analysis': {
                'theory_scores': theory_scores,
                'overall_average': overall_avg if all_improvements else 0,
                'overall_stdev': overall_stdev if all_improvements else 0,
                'elapsed_time': elapsed
            }
        }
        
        with open('root_cause_analysis.json', 'w') as f:
            json.dump(output, f, indent=2, default=str)
        
        print(f"📁 Results saved to: root_cause_analysis.json")
        
        return output

def main():
    """Main execution function"""
    config = TestConfig(
        iterations=500,     # Reduced for faster execution
        target_bytes=20,    # Standard hash size
        ga_generations=50,  # Enough to see patterns
        population_size=100 # Reasonable for quick testing
    )
    
    analyzer = RootCauseAnalyzer(config)
    results = analyzer.run_all_tests()
    
    return results

if __name__ == "__main__":
    results = main()