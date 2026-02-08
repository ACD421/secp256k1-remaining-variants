#!/usr/bin/env python3
"""
ULTIMATE MATHEMATICAL STRUCTURE INVESTIGATION
==========================================
Scientifically rigorous investigation of exploitable structure in mathematical/cryptographic systems.
Uses proper statistical baselines, controls, and significance testing.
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
import multiprocessing
from typing import List, Dict, Tuple, Any, Optional, Callable
from dataclasses import dataclass
import subprocess

# Advanced imports for deep testing
try:
    import numpy as np
    import psutil
    from scipy import stats
    from Crypto.Random import get_random_bytes
    from Crypto.Hash import SHA256, RIPEMD160, MD5, SHA1, SHA3_256
    from Crypto.PublicKey import RSA, ECC
    from Crypto.Signature import pss
    from ecdsa import SECP256k1, NIST256p, SigningKey
    import decimal
    import fractions
    HAS_ADVANCED = True
except ImportError as e:
    print(f"Installing required packages: {e}")
    subprocess.check_call([sys.executable, "-m", "pip", "install", "numpy", "scipy", "pycryptodome", "ecdsa", "psutil"])
    import numpy as np
    import psutil
    from scipy import stats
    from Crypto.Random import get_random_bytes
    from Crypto.Hash import SHA256, RIPEMD160, MD5, SHA1, SHA3_256
    from Crypto.PublicKey import RSA, ECC
    from Crypto.Signature import pss
    from ecdsa import SECP256k1, NIST256p, SigningKey
    import decimal
    import fractions
    HAS_ADVANCED = True

@dataclass
class RigorousTestConfig:
    """Configuration for rigorous structure investigation"""
    ga_population_size: int = 4000        # Large enough for statistical significance
    ga_generations: int = 50              # Sufficient exploration
    control_iterations: int = 10000       # Controls for statistical baselines
    significance_level: float = 0.001     # Very strict significance (p < 0.001)
    target_bytes: int = 20                # Standard hash size
    monte_carlo_samples: int = 100000     # For expected minimum calculations

@dataclass
class TestResult:
    test_name: str
    ga_best_distance: float
    ga_mean_distance: float
    control_best_distance: float
    control_mean_distance: float
    expected_minimum: float
    statistical_significance: float
    effect_size: float
    is_significant: bool
    exploitable_structure: bool
    raw_data: Dict[str, Any]

class MathematicalGradientGA:
    """GA specifically designed to find mathematical gradients and structure"""
    
    def __init__(self, fitness_func: Callable, target_size: int, config: RigorousTestConfig):
        self.fitness_func = fitness_func
        self.target_size = target_size
        self.config = config
        self.population = []
        self.best_score = float('inf')
        self.best_individual = None
        self.score_history = []
        
    def run_optimization(self) -> Dict[str, Any]:
        """Run GA optimization with detailed tracking"""
        
        # Initialize population with diverse strategies
        self.population = []
        for _ in range(self.config.ga_population_size):
            strategy = random.choice([
                lambda: secrets.token_bytes(self.target_size),
                lambda: os.urandom(self.target_size),
                lambda: bytes([random.randint(0, 255) for _ in range(self.target_size)]),
                lambda: bytes(np.random.randint(0, 256, self.target_size, dtype=np.uint8))
            ])
            individual = strategy()
            self.population.append(individual)
        
        generation_best_scores = []
        generation_mean_scores = []
        
        # Evolution loop
        for generation in range(self.config.ga_generations):
            # Evaluate fitness
            scored_population = []
            for individual in self.population:
                try:
                    score = self.fitness_func(individual)
                    if isinstance(score, (int, float)) and not math.isinf(score) and not math.isnan(score):
                        scored_population.append((score, individual))
                        if score < self.best_score:
                            self.best_score = score
                            self.best_individual = individual
                except Exception:
                    scored_population.append((float('inf'), individual))
            
            if not scored_population:
                continue
            
            # Track statistics
            scores = [score for score, _ in scored_population]
            generation_best_scores.append(min(scores))
            generation_mean_scores.append(statistics.mean(scores))
            
            # Selection and reproduction
            scored_population.sort(key=lambda x: x[0])
            elite_size = max(10, self.config.ga_population_size // 4)
            elite = [individual for _, individual in scored_population[:elite_size]]
            
            # Generate new population
            new_population = elite[:]
            while len(new_population) < self.config.ga_population_size:
                if len(elite) >= 2:
                    parent1, parent2 = random.sample(elite, 2)
                    # Multiple crossover strategies
                    if random.random() < 0.5:
                        # Single point crossover
                        point = random.randint(1, self.target_size - 1)
                        child = parent1[:point] + parent2[point:]
                    else:
                        # Uniform crossover
                        child = bytes([p1 if random.random() < 0.5 else p2 
                                     for p1, p2 in zip(parent1, parent2)])
                    
                    # Advanced mutation
                    child = self._mutate_with_multiple_strategies(child)
                else:
                    child = self._mutate_with_multiple_strategies(random.choice(elite) if elite else secrets.token_bytes(self.target_size))
                
                new_population.append(child)
            
            self.population = new_population
        
        return {
            'best_score': self.best_score,
            'best_individual': self.best_individual,
            'final_mean': statistics.mean([self.fitness_func(ind) for ind in self.population[:100]]),
            'generation_best_scores': generation_best_scores,
            'generation_mean_scores': generation_mean_scores,
            'total_evaluations': self.config.ga_population_size * self.config.ga_generations
        }
    
    def _mutate_with_multiple_strategies(self, individual: bytes) -> bytes:
        """Apply multiple mutation strategies with adaptive strength"""
        individual_list = list(individual)
        mutation_strength = 0.1  # Start conservative
        
        # Multiple mutation types
        for i in range(len(individual_list)):
            if random.random() < mutation_strength:
                mutation_type = random.choice([
                    'random_byte',      # Complete random replacement
                    'bit_flip',         # Single bit flip
                    'arithmetic_add',   # Small arithmetic change
                    'arithmetic_sub',   # Small arithmetic change
                    'xor_pattern',      # XOR with pattern
                    'pattern_replace',  # Replace with known pattern
                    'gradient_step'     # Small gradient-like step
                ])
                
                if mutation_type == 'random_byte':
                    individual_list[i] = random.randint(0, 255)
                elif mutation_type == 'bit_flip':
                    bit_pos = random.randint(0, 7)
                    individual_list[i] ^= (1 << bit_pos)
                elif mutation_type == 'arithmetic_add':
                    delta = random.randint(1, 50)
                    individual_list[i] = (individual_list[i] + delta) % 256
                elif mutation_type == 'arithmetic_sub':
                    delta = random.randint(1, 50)
                    individual_list[i] = (individual_list[i] - delta) % 256
                elif mutation_type == 'xor_pattern':
                    patterns = [0x55, 0xAA, 0x0F, 0xF0, 0x33, 0xCC]
                    individual_list[i] ^= random.choice(patterns)
                elif mutation_type == 'pattern_replace':
                    patterns = [0x00, 0xFF, 0x01, 0x02, 0x04, 0x08, 0x10, 0x20, 0x40, 0x80]
                    individual_list[i] = random.choice(patterns)
                elif mutation_type == 'gradient_step':
                    # Small steps that might follow gradients
                    steps = [-3, -2, -1, 1, 2, 3]
                    individual_list[i] = (individual_list[i] + random.choice(steps)) % 256
        
        return bytes(individual_list)

class RigorousStructureProbe:
    """Base class for rigorous structure probing"""
    
    def __init__(self, config: RigorousTestConfig):
        self.config = config
    
    def calculate_expected_minimum(self, distribution_size: int, sample_count: int) -> float:
        """Calculate expected minimum for given distribution and sample count"""
        # For uniform distribution over [0, distribution_size-1]
        # Expected minimum of n samples ≈ distribution_size / (sample_count + 1)
        return distribution_size / (sample_count + 1)
    
    def run_control_experiment(self, fitness_func: Callable, target_size: int) -> Dict[str, float]:
        """Run pure random control experiment"""
        best_scores = []
        all_scores = []
        
        for _ in range(self.config.control_iterations):
            test_input = secrets.token_bytes(target_size)
            try:
                score = fitness_func(test_input)
                if isinstance(score, (int, float)) and not math.isinf(score) and not math.isnan(score):
                    best_scores.append(score)
                    all_scores.append(score)
            except Exception:
                continue
        
        if not best_scores:
            return {'best': float('inf'), 'mean': float('inf'), 'std': 0}
        
        return {
            'best': min(best_scores),
            'mean': statistics.mean(all_scores),
            'std': statistics.stdev(all_scores) if len(all_scores) > 1 else 0,
            'all_scores': best_scores[:1000]  # Store sample for analysis
        }
    
    def test_function_with_rigorous_controls(self, test_name: str, fitness_func: Callable, 
                                           target_size: int = None) -> TestResult:
        """Test a function with full statistical rigor"""
        if target_size is None:
            target_size = self.config.target_bytes
        
        print(f"   Testing {test_name}...")
        
        # Run GA optimization
        ga = MathematicalGradientGA(fitness_func, target_size, self.config)
        ga_results = ga.run_optimization()
        
        # Run control experiment
        control_results = self.run_control_experiment(fitness_func, target_size)
        
        # Calculate expected minimum using theoretical prediction
        total_ga_evaluations = ga_results['total_evaluations']
        expected_min = self.calculate_expected_minimum(target_size * 8 * 8, total_ga_evaluations)  # Rough estimate
        
        # Statistical significance testing
        if len(control_results['all_scores']) > 30:  # Need sufficient sample
            # Mann-Whitney U test comparing GA vs control
            ga_final_scores = [fitness_func(ind) for ind in ga.population[:100]]
            control_sample = control_results['all_scores'][:100]
            
            try:
                statistic, p_value = stats.mannwhitneyu(
                    ga_final_scores, control_sample, alternative='less'
                )
            except Exception:
                p_value = 1.0
                statistic = 0
        else:
            p_value = 1.0
            statistic = 0
        
        # Effect size (Cohen's d equivalent)
        if control_results['std'] > 0:
            effect_size = (control_results['mean'] - ga_results['final_mean']) / control_results['std']
        else:
            effect_size = 0
        
        # Determine significance
        is_significant = (p_value < self.config.significance_level and 
                         effect_size > 0.5 and  # Medium effect size
                         ga_results['best_score'] < control_results['best'] * 0.8)  # Substantial improvement
        
        # Determine if there's exploitable structure
        exploitable_structure = (is_significant and 
                                ga_results['best_score'] < expected_min * 0.5 and  # Much better than expected
                                effect_size > 1.0)  # Large effect size
        
        return TestResult(
            test_name=test_name,
            ga_best_distance=ga_results['best_score'],
            ga_mean_distance=ga_results['final_mean'],
            control_best_distance=control_results['best'],
            control_mean_distance=control_results['mean'],
            expected_minimum=expected_min,
            statistical_significance=p_value,
            effect_size=effect_size,
            is_significant=is_significant,
            exploitable_structure=exploitable_structure,
            raw_data={
                'ga_results': ga_results,
                'control_results': control_results,
                'ga_convergence': ga_results['generation_best_scores']
            }
        )

class CryptographicStructureProbe(RigorousStructureProbe):
    """Rigorous testing of cryptographic function structure"""
    
    def test_hash_functions(self) -> Dict[str, TestResult]:
        """Test hash functions for exploitable structure"""
        print("🔐 TESTING CRYPTOGRAPHIC HASH FUNCTIONS...")
        results = {}
        
        # Test target for all hash functions
        target_hash = secrets.token_bytes(self.config.target_bytes)
        
        hash_functions = {
            'SHA256': lambda data: hashlib.sha256(data).digest()[:self.config.target_bytes],
            'SHA1': lambda data: hashlib.sha1(data).digest()[:self.config.target_bytes], 
            'MD5': lambda data: hashlib.md5(data).digest()[:self.config.target_bytes],
            'BLAKE2b': lambda data: hashlib.blake2b(data, digest_size=self.config.target_bytes).digest(),
            'SHA3_256': lambda data: hashlib.sha3_256(data).digest()[:self.config.target_bytes],
        }
        
        for name, hash_func in hash_functions.items():
            def make_fitness(func, target):
                def fitness(data: bytes) -> int:
                    try:
                        result = func(data)
                        return sum(bin(a ^ b).count('1') for a, b in zip(result, target))
                    except Exception:
                        return self.config.target_bytes * 8
                return fitness
            
            fitness_func = make_fitness(hash_func, target_hash)
            results[name] = self.test_function_with_rigorous_controls(f"Hash_{name}", fitness_func)
        
        return results
    
    def test_ecc_hash160_structure(self) -> TestResult:
        """Test the full ECC->HASH160 transformation chain"""
        print("🔑 TESTING ECC HASH160 STRUCTURE...")
        
        # Generate target
        target_hash = secrets.token_bytes(20)  # HASH160 is 20 bytes
        
        def ecc_hash160_fitness(private_key: bytes) -> int:
            """Full ECC private key -> HASH160 fitness function"""
            try:
                # Ensure private key is valid length
                if len(private_key) != 32:
                    private_key = private_key[:32].ljust(32, b'\x00')
                
                # Generate public key using ECC
                sk = SigningKey.from_string(private_key, curve=SECP256k1)
                public_key = sk.verifying_key.to_string("compressed")
                
                # Generate HASH160: RIPEMD160(SHA256(pubkey))
                sha256_hash = hashlib.sha256(public_key).digest()
                h = RIPEMD160.new()
                h.update(sha256_hash)
                hash160 = h.digest()
                
                # Calculate Hamming distance
                return sum(bin(a ^ b).count('1') for a, b in zip(hash160, target_hash))
                
            except Exception:
                return 160  # Max possible distance for 20-byte hash
        
        return self.test_function_with_rigorous_controls("ECC_HASH160_Full_Chain", ecc_hash160_fitness, 32)

class InformationTheoryProbe(RigorousStructureProbe):
    """Test information theory for systematic structure"""
    
    def test_entropy_based_functions(self) -> Dict[str, TestResult]:
        """Test entropy-based transformations"""
        print("📊 TESTING INFORMATION THEORY FUNCTIONS...")
        results = {}
        
        target = secrets.token_bytes(self.config.target_bytes)
        
        # Test 1: Shannon entropy bias
        def entropy_fitness(data: bytes) -> int:
            """Test entropy calculation for bias"""
            if len(data) < 8:
                return self.config.target_bytes * 8
            
            # Calculate Shannon entropy
            counts = [0] * 256
            for byte_val in data:
                counts[byte_val] += 1
            
            total = len(data)
            entropy = 0
            for count in counts:
                if count > 0:
                    p = count / total
                    entropy -= p * math.log2(p)
            
            # Use entropy to transform data
            entropy_int = int(entropy * 1000) % 256
            transformed = bytes([(b + entropy_int) % 256 for b in data[:self.config.target_bytes]])
            
            return sum(bin(a ^ b).count('1') for a, b in zip(transformed, target))
        
        results['Shannon_Entropy'] = self.test_function_with_rigorous_controls(
            "Shannon_Entropy", entropy_fitness)
        
        # Test 2: Compression ratio structure
        def compression_fitness(data: bytes) -> int:
            """Test compression for structure"""
            import zlib
            try:
                compressed = zlib.compress(data)
                ratio = len(compressed) / len(data) if len(data) > 0 else 1.0
                
                # Use compression ratio to modify data
                ratio_byte = int(ratio * 255) % 256
                transformed = bytes([b ^ ratio_byte for b in data[:self.config.target_bytes]])
                
                return sum(bin(a ^ b).count('1') for a, b in zip(transformed, target))
            except Exception:
                return self.config.target_bytes * 8
        
        results['Compression_Structure'] = self.test_function_with_rigorous_controls(
            "Compression_Structure", compression_fitness)
        
        return results

class MathematicalFundamentalsProbe(RigorousStructureProbe):
    """Test mathematical operations for structure"""
    
    def test_mathematical_operations(self) -> Dict[str, TestResult]:
        """Test various mathematical operations"""
        print("🔢 TESTING MATHEMATICAL FUNDAMENTALS...")
        results = {}
        
        target = secrets.token_bytes(self.config.target_bytes)
        
        # Test 1: Number theory operations
        def number_theory_fitness(data: bytes) -> int:
            """Test number theory operations for structure"""
            result_bytes = []
            
            for i, byte_val in enumerate(data[:self.config.target_bytes]):
                num = byte_val + 1  # Avoid zero
                
                # Various number theory operations
                # Primality (simplified)
                is_prime_like = all(num % p != 0 for p in [2, 3, 5, 7, 11, 13] if p < num and p != num)
                
                # Modular arithmetic
                mod_result = pow(num, 3, 257) % 256  # Use prime modulus
                
                # Perfect square check
                sqrt_val = int(math.sqrt(num))
                is_perfect_square = sqrt_val * sqrt_val == num
                
                # Combine results with weighting
                combined = (mod_result + 
                           (50 if is_prime_like else 0) + 
                           (25 if is_perfect_square else 0) + 
                           (i * 3)) % 256
                
                result_bytes.append(combined)
            
            result = bytes(result_bytes)
            return sum(bin(a ^ b).count('1') for a, b in zip(result, target))
        
        results['Number_Theory'] = self.test_function_with_rigorous_controls(
            "Number_Theory", number_theory_fitness)
        
        # Test 2: Geometric transformations
        def geometry_fitness(data: bytes) -> int:
            """Test geometric operations for structure"""
            result_bytes = []
            
            for i in range(0, len(data[:self.config.target_bytes]), 2):
                if i + 1 < len(data):
                    x, y = data[i], data[i + 1]
                    
                    # Geometric operations
                    distance = int(math.sqrt(x*x + y*y)) % 256
                    angle = int(math.atan2(y, x) * 40.74) % 256  # Scale angle
                    
                    result_bytes.extend([distance, angle])
                else:
                    result_bytes.append(data[i])
            
            result = bytes(result_bytes[:self.config.target_bytes])
            return sum(bin(a ^ b).count('1') for a, b in zip(result, target))
        
        results['Geometric_Ops'] = self.test_function_with_rigorous_controls(
            "Geometric_Ops", geometry_fitness)
        
        # Test 3: Transcendental number incorporation
        def transcendental_fitness(data: bytes) -> int:
            """Test transcendental numbers for structure"""
            # Mathematical constants
            pi_digits = "31415926535897932384626433832795028841971693993751"
            e_digits = "27182818284590452353602874713526624977572470936999"
            
            result_bytes = []
            for i, byte_val in enumerate(data[:self.config.target_bytes]):
                pi_digit = int(pi_digits[i % len(pi_digits)])
                e_digit = int(e_digits[i % len(e_digits)])
                
                # Combine with mathematical constants
                combined = (byte_val + pi_digit + e_digit + i) % 256
                result_bytes.append(combined)
            
            result = bytes(result_bytes)
            return sum(bin(a ^ b).count('1') for a, b in zip(result, target))
        
        results['Transcendental_Numbers'] = self.test_function_with_rigorous_controls(
            "Transcendental_Numbers", transcendental_fitness)
        
        return results

class HardwareEffectsProbe(RigorousStructureProbe):
    """Test hardware-related computational effects"""
    
    def test_hardware_effects(self) -> Dict[str, TestResult]:
        """Test hardware-related computational patterns"""
        print("💻 TESTING HARDWARE COMPUTATIONAL EFFECTS...")
        results = {}
        
        target = secrets.token_bytes(self.config.target_bytes)
        
        # Test 1: Cache line simulation
        def cache_line_fitness(data: bytes) -> int:
            """Test cache line effects simulation"""
            cache_line_size = 64
            cache_lines = []
            
            # Simulate cache line processing
            for i in range(0, len(data), cache_line_size):
                line = data[i:i+cache_line_size]
                if len(line) < cache_line_size:
                    line += b'\x00' * (cache_line_size - len(line))
                
                # Simulate cache operations
                line_hash = sum(line) % 256
                cache_lines.append(line_hash)
            
            result = bytes(cache_lines[:self.config.target_bytes])
            if len(result) < self.config.target_bytes:
                result += b'\x00' * (self.config.target_bytes - len(result))
            
            return sum(bin(a ^ b).count('1') for a, b in zip(result, target))
        
        results['Cache_Line_Effects'] = self.test_function_with_rigorous_controls(
            "Cache_Line_Effects", cache_line_fitness)
        
        # Test 2: Memory alignment simulation
        def memory_alignment_fitness(data: bytes) -> int:
            """Test memory alignment effects"""
            aligned_result = []
            
            # Simulate 8-byte alignment effects
            for i in range(0, len(data), 8):
                chunk = data[i:i+8]
                if len(chunk) == 8:
                    # Simulate aligned memory operations
                    aligned_value = struct.unpack('<Q', chunk)[0]
                    # Apply alignment-based transformation
                    transformed = aligned_value ^ 0x5555555555555555
                    aligned_result.extend(struct.pack('<Q', transformed))
                else:
                    aligned_result.extend(chunk)
            
            result = bytes(aligned_result[:self.config.target_bytes])
            return sum(bin(a ^ b).count('1') for a, b in zip(result, target))
        
        results['Memory_Alignment'] = self.test_function_with_rigorous_controls(
            "Memory_Alignment", memory_alignment_fitness)
        
        return results

class ControlValidationProbe(RigorousStructureProbe):
    """Control experiments that should show NO exploitable structure"""
    
    def test_control_functions(self) -> Dict[str, TestResult]:
        """Test functions that should be immune to GA optimization"""
        print("🧪 TESTING CONTROL FUNCTIONS (should show NO structure)...")
        results = {}
        
        target = secrets.token_bytes(self.config.target_bytes)
        
        # Control 1: Pure random number generation
        def pure_random_fitness(data: bytes) -> int:
            """Pure random - should show no structure"""
            random_result = secrets.token_bytes(self.config.target_bytes)
            return sum(bin(a ^ b).count('1') for a, b in zip(random_result, target))
        
        results['Pure_Random_Control'] = self.test_function_with_rigorous_controls(
            "Pure_Random_Control", pure_random_fitness)
        
        # Control 2: Cryptographically secure random
        def csprng_fitness(data: bytes) -> int:
            """CSPRNG-based - should show no structure"""
            # Use data as seed, but output should still be random
            random.seed(int.from_bytes(data[:8], 'big'))
            csprng_result = os.urandom(self.config.target_bytes)
            random.seed()  # Reset seed
            return sum(bin(a ^ b).count('1') for a, b in zip(csprng_result, target))
        
        results['CSPRNG_Control'] = self.test_function_with_rigorous_controls(
            "CSPRNG_Control", csprng_fitness)
        
        # Control 3: Simple mathematical function (known to have no bias)
        def simple_math_fitness(data: bytes) -> int:
            """Simple math that shouldn't have structure"""
            result_bytes = []
            for i, byte_val in enumerate(data[:self.config.target_bytes]):
                # Simple operations that shouldn't create bias
                simple_result = (byte_val * 7 + i * 11) % 256
                result_bytes.append(simple_result)
            
            result = bytes(result_bytes)
            return sum(bin(a ^ b).count('1') for a, b in zip(result, target))
        
        results['Simple_Math_Control'] = self.test_function_with_rigorous_controls(
            "Simple_Math_Control", simple_math_fitness)
        
        return results

class UltimateStructureAnalyzer:
    """Main analyzer coordinating all rigorous tests"""
    
    def __init__(self, config: RigorousTestConfig):
        self.config = config
        self.system_info = self._gather_system_info()
    
    def _gather_system_info(self) -> Dict:
        """Gather system information"""
        return {
            'platform': platform.platform(),
            'processor': platform.processor(),
            'python_version': sys.version,
            'cpu_count': multiprocessing.cpu_count(),
            'memory_gb': psutil.virtual_memory().total / (1024**3),
            'timestamp': time.time()
        }
    
    def run_ultimate_investigation(self) -> Dict:
        """Run the complete rigorous investigation"""
        print("🔬 ULTIMATE MATHEMATICAL STRUCTURE INVESTIGATION")
        print("=" * 80)
        print("Rigorous scientific investigation of exploitable mathematical structure")
        print("Using proper statistical controls, significance testing, and baselines")
        print("=" * 80)
        
        start_time = time.time()
        all_results = {}
        
        # Run all test suites
        print("\n1. CRYPTOGRAPHIC STRUCTURE ANALYSIS")
        crypto_probe = CryptographicStructureProbe(self.config)
        all_results['cryptographic'] = crypto_probe.test_hash_functions()
        
        # The big test - ECC HASH160 full chain
        print("\n2. ECC HASH160 FULL CHAIN ANALYSIS")
        all_results['ecc_hash160'] = crypto_probe.test_ecc_hash160_structure()
        
        print("\n3. INFORMATION THEORY ANALYSIS")
        info_probe = InformationTheoryProbe(self.config)
        all_results['information_theory'] = info_probe.test_entropy_based_functions()
        
        print("\n4. MATHEMATICAL FUNDAMENTALS ANALYSIS")
        math_probe = MathematicalFundamentalsProbe(self.config)
        all_results['mathematical'] = math_probe.test_mathematical_operations()
        
        print("\n5. HARDWARE EFFECTS ANALYSIS")
        hardware_probe = HardwareEffectsProbe(self.config)
        all_results['hardware'] = hardware_probe.test_hardware_effects()
        
        print("\n6. CONTROL VALIDATION (should show NO structure)")
        control_probe = ControlValidationProbe(self.config)
        all_results['controls'] = control_probe.test_control_functions()
        
        elapsed_time = time.time() - start_time
        
        # Comprehensive analysis
        analysis = self._analyze_results(all_results)
        
        print("\n" + "=" * 80)
        print("🎯 RIGOROUS INVESTIGATION RESULTS")
        print("=" * 80)
        
        self._print_analysis(analysis)
        
        # Save results
        final_results = {
            'system_info': self.system_info,
            'config': self.config.__dict__,
            'results': self._serialize_results(all_results),
            'analysis': analysis,
            'elapsed_time': elapsed_time,
            'timestamp': time.time()
        }
        
        filename = f"ultimate_structure_investigation_rigorous_{int(time.time())}.json"
        with open(filename, 'w') as f:
            json.dump(final_results, f, indent=2, default=str)
        
        print(f"\n📁 Investigation saved to: {filename}")
        return final_results
    
    def _serialize_results(self, results: Dict) -> Dict:
        """Convert results to JSON-serializable format"""
        serialized = {}
        for category, tests in results.items():
            if isinstance(tests, dict):
                serialized[category] = {}
                for test_name, result in tests.items():
                    if isinstance(result, TestResult):
                        serialized[category][test_name] = {
                            'test_name': result.test_name,
                            'ga_best_distance': result.ga_best_distance,
                            'ga_mean_distance': result.ga_mean_distance,
                            'control_best_distance': result.control_best_distance,
                            'control_mean_distance': result.control_mean_distance,
                            'expected_minimum': result.expected_minimum,
                            'statistical_significance': result.statistical_significance,
                            'effect_size': result.effect_size,
                            'is_significant': result.is_significant,
                            'exploitable_structure': result.exploitable_structure
                        }
            elif isinstance(tests, TestResult):
                serialized[category] = {
                    'test_name': tests.test_name,
                    'ga_best_distance': tests.ga_best_distance,
                    'ga_mean_distance': tests.ga_mean_distance,
                    'control_best_distance': tests.control_best_distance,
                    'control_mean_distance': tests.control_mean_distance,
                    'expected_minimum': tests.expected_minimum,
                    'statistical_significance': tests.statistical_significance,
                    'effect_size': tests.effect_size,
                    'is_significant': tests.is_significant,
                    'exploitable_structure': tests.exploitable_structure
                }
        return serialized
    
    def _analyze_results(self, results: Dict) -> Dict:
        """Analyze all results for patterns and significance"""
        analysis = {
            'significant_tests': [],
            'exploitable_structure_tests': [],
            'control_validation': {},
            'effect_sizes': {},
            'statistical_summary': {},
            'critical_findings': []
        }
        
        all_tests = []
        
        # Flatten all test results
        for category, tests in results.items():
            if isinstance(tests, dict):
                for test_name, result in tests.items():
                    if isinstance(result, TestResult):
                        all_tests.append((f"{category}.{test_name}", result))
            elif isinstance(tests, TestResult):
                all_tests.append((category, tests))
        
        # Analyze each test
        for test_full_name, result in all_tests:
            # Track significant results
            if result.is_significant:
                analysis['significant_tests'].append({
                    'test': test_full_name,
                    'p_value': result.statistical_significance,
                    'effect_size': result.effect_size,
                    'ga_improvement': result.control_best_distance - result.ga_best_distance
                })
            
            # Track exploitable structure
            if result.exploitable_structure:
                analysis['exploitable_structure_tests'].append({
                    'test': test_full_name,
                    'p_value': result.statistical_significance,
                    'effect_size': result.effect_size,
                    'ga_best': result.ga_best_distance,
                    'control_best': result.control_best_distance,
                    'improvement_factor': result.control_best_distance / result.ga_best_distance if result.ga_best_distance > 0 else float('inf')
                })
            
            # Track effect sizes
            analysis['effect_sizes'][test_full_name] = result.effect_size
            
            # Special analysis for controls
            if 'control' in test_full_name.lower():
                analysis['control_validation'][test_full_name] = {
                    'should_be_random': True,
                    'is_significant': result.is_significant,
                    'effect_size': result.effect_size,
                    'passes_control': not result.is_significant and abs(result.effect_size) < 0.2
                }
        
        # Critical findings analysis
        crypto_exploitable = len([t for t in analysis['exploitable_structure_tests'] 
                                if 'cryptographic' in t['test'] or 'ecc_hash160' in t['test']])
        
        if crypto_exploitable > 0:
            analysis['critical_findings'].append(
                f"🚨 CRITICAL: {crypto_exploitable} cryptographic functions show exploitable structure!"
            )
        
        # Check if controls pass
        control_failures = [name for name, result in analysis['control_validation'].items() 
                          if not result['passes_control']]
        
        if control_failures:
            analysis['critical_findings'].append(
                f"⚠️ WARNING: Control tests failed: {', '.join(control_failures)}"
            )
        else:
            analysis['critical_findings'].append(
                "✅ All control tests passed (showing no false positives)"
            )
        
        # Statistical summary
        if analysis['exploitable_structure_tests']:
            effect_sizes = [t['effect_size'] for t in analysis['exploitable_structure_tests']]
            p_values = [t['p_value'] for t in analysis['exploitable_structure_tests']]
            
            analysis['statistical_summary'] = {
                'total_exploitable_tests': len(analysis['exploitable_structure_tests']),
                'mean_effect_size': statistics.mean(effect_sizes),
                'min_p_value': min(p_values),
                'max_effect_size': max(effect_sizes)
            }
        
        return analysis
    
    def _print_analysis(self, analysis: Dict):
        """Print comprehensive analysis"""
        print("📊 STATISTICAL ANALYSIS RESULTS:")
        print(f"   Total significant tests: {len(analysis['significant_tests'])}")
        print(f"   Tests with exploitable structure: {len(analysis['exploitable_structure_tests'])}")
        
        # Show exploitable structure tests
        if analysis['exploitable_structure_tests']:
            print(f"\n🚨 TESTS SHOWING EXPLOITABLE STRUCTURE:")
            for test in analysis['exploitable_structure_tests']:
                improvement = (1 - test['ga_best'] / test['control_best']) * 100
                print(f"   • {test['test']}")
                print(f"     GA: {test['ga_best']:.1f} bits | Control: {test['control_best']:.1f} bits")
                print(f"     Improvement: {improvement:.1f}% | Effect size: {test['effect_size']:.2f}")
                print(f"     p-value: {test['p_value']:.2e}")
        
        # Control validation
        print(f"\n🧪 CONTROL VALIDATION:")
        control_passes = 0
        for name, result in analysis['control_validation'].items():
            status = "✅ PASS" if result['passes_control'] else "❌ FAIL"
            print(f"   {name}: {status} (effect size: {result['effect_size']:.3f})")
            if result['passes_control']:
                control_passes += 1
        
        print(f"   Controls passed: {control_passes}/{len(analysis['control_validation'])}")
        
        # Critical findings
        if analysis['critical_findings']:
            print(f"\n🎯 CRITICAL FINDINGS:")
            for finding in analysis['critical_findings']:
                print(f"   {finding}")
        
        # Overall assessment
        print(f"\n🔬 OVERALL ASSESSMENT:")
        if len(analysis['exploitable_structure_tests']) > 0:
            if len([t for t in analysis['exploitable_structure_tests'] 
                   if 'cryptographic' in t['test'] or 'ecc_hash160' in t['test']]) > 0:
                print("   🚨 CRITICAL: Cryptographic functions show exploitable mathematical structure!")
                print("   📈 This suggests fundamental vulnerabilities in cryptographic implementations")
                print("   🔍 RECOMMENDATION: Immediate cryptographic review required")
            else:
                print("   ⚠️ SIGNIFICANT: Non-cryptographic mathematical structure detected")
                print("   📋 RECOMMENDATION: Further investigation of mathematical foundations")
        else:
            print("   ✅ NO EXPLOITABLE STRUCTURE: All tests within expected statistical bounds")
            print("   📝 Mathematical functions appear to behave as expected")

def main():
    """Main execution function"""
    print("Initializing Ultimate Mathematical Structure Investigation...")
    print("Using rigorous statistical methodology with proper controls...")
    
    config = RigorousTestConfig(
        ga_population_size=4000,
        ga_generations=50, 
        control_iterations=10000,
        significance_level=0.001,
        target_bytes=20,
        monte_carlo_samples=100000
    )
    
    analyzer = UltimateStructureAnalyzer(config)
    results = analyzer.run_ultimate_investigation()
    
    return results

if __name__ == "__main__":
    results = main()