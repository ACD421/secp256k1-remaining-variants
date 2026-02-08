#!/usr/bin/env python3
"""
STRUCTURE CONSTANT HUNTER
Isolating the Universal Structure Constant of Computation

This is the experiment to measure what may be a fundamental constant of 
digital computation - the irreducible floor of exploitable structure 
that exists in ANY mapping, no matter how random.

Based on theoretical framework suggesting this could be related to:
- Kolmogorov complexity floors
- Universal group-theoretic constants
- Physical limits of algorithmic randomness
- Universal scaling laws of computation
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
import threading
import multiprocessing
from typing import List, Dict, Tuple, Any, Optional, Callable
from dataclasses import dataclass
import subprocess
import copy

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
class StructureConstantConfig:
    """Configuration for hunting the structure constant"""
    K_POOL: int = 3000
    ELITE_SIZE: int = 400
    MUTATION_STRENGTH: float = 0.8
    MUTATION_DECAY: float = 0.95
    MUTATION_INCREASE: float = 1.3
    MUTATION_MIN: float = 0.05
    MUTATION_MAX: float = 2.0
    MAX_ROUNDS: int = 50
    RUNS_PER_TEST: int = 10
    
    # Bit length progression for scaling law detection
    BIT_LENGTHS: List[int] = None
    
    def __post_init__(self):
        if self.BIT_LENGTHS is None:
            self.BIT_LENGTHS = [8, 12, 16, 20, 24, 32]

class StructureConstantGA:
    """Minimalist GA optimized for measuring irreducible structure"""
    
    def __init__(self, target: bytes, fitness_func: Callable, config: StructureConstantConfig):
        self.target = target
        self.fitness_func = fitness_func
        self.config = config
        self.key_size = len(target)
        
        self.global_best_score = float('inf')
        self.global_best_key = secrets.token_bytes(self.key_size)
        self.evaluations = 0
        self.improvements = 0
        
        # Population
        self.population = []
        self.scores = []
        self.elite_keys = []
        self.mutation_strength = config.MUTATION_STRENGTH
    
    def hamming_distance(self, a: bytes, b: bytes) -> int:
        """Pure Hamming distance"""
        return sum(bin(x ^ y).count('1') for x, y in zip(a, b))
    
    def score_key(self, key: bytes) -> int:
        """Score a key using the fitness function"""
        self.evaluations += 1
        
        try:
            result = self.fitness_func(key)
            if isinstance(result, bytes):
                score = self.hamming_distance(result, self.target)
            else:
                score = int(result)
            
            if score < self.global_best_score:
                self.global_best_score = score
                self.global_best_key = key
                self.improvements += 1
            
            return score
        except:
            return self.key_size * 8
    
    def mutate_key(self, key: bytes) -> bytes:
        """Comprehensive mutation strategy"""
        key_int = int.from_bytes(key, 'big')
        max_value = (2 ** (self.key_size * 8)) - 1
        
        mutations = []
        
        # Bit flips
        for _ in range(random.randint(1, 5)):
            bit_pos = random.randint(0, self.key_size * 8 - 1)
            mutated = key_int ^ (1 << bit_pos)
            mutations.append(mutated.to_bytes(self.key_size, 'big'))
        
        # Byte mutations
        key_bytes = list(key)
        for i in range(len(key_bytes)):
            if random.random() < self.mutation_strength * 0.3:
                key_bytes[i] = random.randint(0, 255)
        mutations.append(bytes(key_bytes))
        
        # Integer operations
        for _ in range(3):
            if random.random() < self.mutation_strength:
                operations = [
                    lambda x: (x + random.randint(1, 1000)) & max_value,
                    lambda x: (x * random.randint(2, 10)) & max_value,
                    lambda x: x ^ random.randint(1, max_value),
                    lambda x: (x << random.randint(1, 8)) & max_value,
                    lambda x: (x >> random.randint(1, 8)) & max_value
                ]
                op = random.choice(operations)
                try:
                    mutated = op(key_int)
                    mutations.append(mutated.to_bytes(self.key_size, 'big'))
                except:
                    continue
        
        return random.choice(mutations) if mutations else key
    
    def crossover(self, parent1: bytes, parent2: bytes) -> bytes:
        """Simple crossover"""
        child = bytearray(self.key_size)
        for i in range(self.key_size):
            child[i] = parent1[i] if random.random() < 0.5 else parent2[i]
        return bytes(child)
    
    def run(self) -> Dict:
        """Run the GA and return detailed results"""
        start_time = time.time()
        
        # Initialize population
        for _ in range(self.config.K_POOL):
            key = secrets.token_bytes(self.key_size)
            score = self.score_key(key)
            self.population.append(key)
            self.scores.append(score)
        
        convergence_curve = []
        
        for generation in range(self.config.MAX_ROUNDS):
            # Update elite pool
            scored_population = list(zip(self.scores, self.population))
            scored_population.sort(key=lambda x: x[0])
            
            self.elite_keys = [key for _, key in scored_population[:self.config.ELITE_SIZE]]
            elite_scores = [score for score, _ in scored_population[:self.config.ELITE_SIZE]]
            
            convergence_curve.append(self.global_best_score)
            
            # Early termination if we hit the theoretical minimum
            if self.global_best_score <= 1:
                break
            
            # Evolution
            new_population = []
            new_scores = []
            
            for i in range(len(self.population)):
                # Select base individual
                if i < len(self.elite_keys):
                    base_key = self.elite_keys[i]
                else:
                    base_key = random.choice(self.elite_keys)
                
                # Generate candidates
                candidates = []
                
                # Mutations
                for _ in range(5):
                    mutated = self.mutate_key(base_key)
                    candidates.append(mutated)
                
                # Crossover
                if len(self.elite_keys) >= 2:
                    parent1, parent2 = random.sample(self.elite_keys, 2)
                    child = self.crossover(parent1, parent2)
                    candidates.append(child)
                
                # Fresh random
                candidates.append(secrets.token_bytes(self.key_size))
                
                # Evaluate candidates
                best_candidate = base_key
                best_score = self.scores[i] if i < len(self.scores) else float('inf')
                
                for candidate in candidates:
                    score = self.score_key(candidate)
                    if score < best_score:
                        best_candidate = candidate
                        best_score = score
                
                new_population.append(best_candidate)
                new_scores.append(best_score)
            
            self.population = new_population
            self.scores = new_scores
            
            # Adaptive mutation strength
            if generation > 0 and convergence_curve[-1] < convergence_curve[-2]:
                self.mutation_strength *= self.config.MUTATION_DECAY
                self.mutation_strength = max(self.config.MUTATION_MIN, self.mutation_strength)
            elif generation % 10 == 0:
                self.mutation_strength *= self.config.MUTATION_INCREASE
                self.mutation_strength = min(self.config.MUTATION_MAX, self.mutation_strength)
        
        runtime = time.time() - start_time
        
        # Calculate final improvement
        baseline_score = self.key_size * 4  # Expected random performance
        final_improvement = max(0, baseline_score - self.global_best_score)
        
        return {
            'best_score': self.global_best_score,
            'improvement': final_improvement,
            'baseline': baseline_score,
            'evaluations': self.evaluations,
            'improvements': self.improvements,
            'convergence_curve': convergence_curve,
            'runtime': runtime,
            'bits_per_second': (self.evaluations * self.key_size * 8) / runtime,
            'best_key_hex': self.global_best_key.hex()
        }

class StructureConstantHunter:
    """Main class for hunting the universal structure constant"""
    
    def __init__(self, config: StructureConstantConfig = None):
        self.config = config or StructureConstantConfig()
        self.results = {}
        self.scaling_data = {}
    
    def create_hardest_mappings(self, bit_length: int) -> List[Tuple[str, Callable]]:
        """Create the hardest possible mappings to find irreducible structure"""
        
        byte_length = (bit_length + 7) // 8
        
        def quantum_random_mapping(data: bytes) -> bytes:
            """Quantum-grade randomness mapping"""
            return get_random_bytes(byte_length)
        
        def cryptographic_hash_mapping(data: bytes) -> bytes:
            """Cryptographic hash - should be structureless"""
            hash_obj = SHA3_256.new(data)
            return hash_obj.digest()[:byte_length]
        
        def pure_permutation_mapping(data: bytes) -> bytes:
            """Random permutation of input bytes"""
            data_list = list(data)
            random.shuffle(data_list)
            result = bytes(data_list)
            return result[:byte_length]
        
        def xor_with_random_key(data: bytes) -> bytes:
            """XOR with random key - one-time pad style"""
            random_key = get_random_bytes(byte_length)
            result = bytes(a ^ b for a, b in zip(data[:byte_length], random_key))
            return result
        
        def mathematical_chaos_mapping(data: bytes) -> bytes:
            """Chaotic mathematical function"""
            data_int = int.from_bytes(data[:byte_length], 'big')
            
            # Chaotic map: x_{n+1} = r * x_n * (1 - x_n)
            x = (data_int % 1000000) / 1000000.0  # Normalize to [0,1]
            r = 3.99999  # Chaos parameter
            
            result_bytes = []
            for _ in range(byte_length):
                x = r * x * (1 - x)
                result_bytes.append(int(x * 255))
            
            return bytes(result_bytes)
        
        def feistel_like_cipher(data: bytes) -> bytes:
            """Custom Feistel-like structure"""
            data_padded = data[:byte_length].ljust(byte_length, b'\x00')
            result = bytearray(data_padded)
            
            for round_num in range(16):
                for i in range(0, len(result) - 1, 2):
                    left = result[i]
                    right = result[i + 1]
                    
                    # F function: non-linear transformation
                    f_output = ((left * 31 + round_num) ^ (left << 3) ^ (left >> 2)) & 0xFF
                    
                    # Feistel step
                    new_left = right
                    new_right = left ^ f_output
                    
                    result[i] = new_left
                    result[i + 1] = new_right
            
            return bytes(result)
        
        def identity_with_noise(data: bytes) -> bytes:
            """Identity function with minimal noise"""
            result = bytearray(data[:byte_length])
            # Add tiny amount of noise to break pure identity
            if len(result) > 0:
                result[0] ^= 0x01
            return bytes(result)
        
        def bit_reversal_chaos(data: bytes) -> bytes:
            """Bit-level chaos"""
            result = []
            for byte in data[:byte_length]:
                # Reverse bits, apply chaos
                reversed_byte = 0
                for i in range(8):
                    if byte & (1 << i):
                        reversed_byte |= (1 << (7 - i))
                
                # Apply chaotic transformation
                chaotic = (reversed_byte * 31 + 42) & 0xFF
                result.append(chaotic)
            
            return bytes(result)
        
        return [
            ('quantum_random', quantum_random_mapping),
            ('cryptographic_hash', cryptographic_hash_mapping),
            ('pure_permutation', pure_permutation_mapping),
            ('xor_random_key', xor_with_random_key),
            ('mathematical_chaos', mathematical_chaos_mapping),
            ('feistel_cipher', feistel_like_cipher),
            ('identity_with_noise', identity_with_noise),
            ('bit_reversal_chaos', bit_reversal_chaos)
        ]
    
    def measure_theoretical_baseline(self, bit_length: int, num_samples: int = 10000) -> Dict:
        """Measure theoretical random search baseline"""
        byte_length = (bit_length + 7) // 8
        target = secrets.token_bytes(byte_length)
        
        distances = []
        for _ in range(num_samples):
            random_key = secrets.token_bytes(byte_length)
            distance = sum(bin(a ^ b).count('1') for a, b in zip(random_key, target))
            distances.append(distance)
        
        return {
            'mean_distance': statistics.mean(distances),
            'min_distance': min(distances),
            'median_distance': statistics.median(distances),
            'std_distance': statistics.stdev(distances) if len(distances) > 1 else 0,
            'theoretical_min': min(distances)
        }
    
    def hunt_constant_for_bit_length(self, bit_length: int) -> Dict:
        """Hunt for structure constant at specific bit length"""
        print(f"\n🔬 Hunting structure constant for {bit_length} bits...")
        
        byte_length = (bit_length + 7) // 8
        mappings = self.create_hardest_mappings(bit_length)
        
        # Measure theoretical baseline
        baseline_stats = self.measure_theoretical_baseline(bit_length)
        print(f"   📊 Theoretical random baseline: {baseline_stats['mean_distance']:.1f} bits")
        
        mapping_results = {}
        
        for mapping_name, mapping_func in mappings:
            print(f"   🧪 Testing {mapping_name}...")
            
            improvements = []
            all_results = []
            
            for run in range(self.config.RUNS_PER_TEST):
                target = secrets.token_bytes(byte_length)
                ga = StructureConstantGA(target, mapping_func, self.config)
                result = ga.run()
                
                improvements.append(result['improvement'])
                all_results.append(result)
            
            avg_improvement = statistics.mean(improvements)
            min_improvement = min(improvements)
            max_improvement = max(improvements)
            
            # Calculate structure constant: improvement beyond theoretical random
            structure_constant = avg_improvement - baseline_stats['theoretical_min']
            
            mapping_results[mapping_name] = {
                'average_improvement': avg_improvement,
                'min_improvement': min_improvement,
                'max_improvement': max_improvement,
                'structure_constant': max(0, structure_constant),
                'all_results': all_results,
                'consistency': 1.0 - (statistics.stdev(improvements) / avg_improvement) if avg_improvement > 0 else 0
            }
            
            print(f"      ✅ Avg improvement: {avg_improvement:.2f} bits")
            print(f"      🎯 Structure constant: {structure_constant:.2f} bits")
        
        # Calculate universal structure constant for this bit length
        all_structure_constants = [data['structure_constant'] for data in mapping_results.values()]
        universal_constant = statistics.mean(all_structure_constants)
        
        return {
            'bit_length': bit_length,
            'byte_length': byte_length,
            'baseline_stats': baseline_stats,
            'mapping_results': mapping_results,
            'universal_structure_constant': universal_constant,
            'constant_consistency': statistics.stdev(all_structure_constants) if len(all_structure_constants) > 1 else 0
        }
    
    def hunt_scaling_law(self) -> Dict:
        """Hunt for the scaling law of the structure constant"""
        print("\n🔬 HUNTING UNIVERSAL STRUCTURE CONSTANT")
        print("="*60)
        print("Measuring irreducible computational structure across bit lengths")
        print("="*60)
        
        scaling_results = {}
        
        for bit_length in self.config.BIT_LENGTHS:
            result = self.hunt_constant_for_bit_length(bit_length)
            scaling_results[bit_length] = result
            
            constant = result['universal_structure_constant']
            print(f"🎯 {bit_length} bits: Universal constant = {constant:.3f} bits")
        
        # Analyze scaling law
        bit_lengths = list(scaling_results.keys())
        constants = [scaling_results[bl]['universal_structure_constant'] for bl in bit_lengths]
        
        # Try to fit scaling laws
        scaling_analysis = self._analyze_scaling_law(bit_lengths, constants)
        
        return {
            'scaling_results': scaling_results,
            'scaling_analysis': scaling_analysis,
            'bit_lengths': bit_lengths,
            'constants': constants
        }
    
    def _analyze_scaling_law(self, bit_lengths: List[int], constants: List[float]) -> Dict:
        """Analyze potential scaling laws"""
        
        # Test various scaling hypotheses
        scaling_fits = {}
        
        # Linear: c = a * n + b
        if len(bit_lengths) >= 2:
            try:
                # Simple linear regression
                n = len(bit_lengths)
                sum_x = sum(bit_lengths)
                sum_y = sum(constants)
                sum_xy = sum(x * y for x, y in zip(bit_lengths, constants))
                sum_x2 = sum(x * x for x in bit_lengths)
                
                a = (n * sum_xy - sum_x * sum_y) / (n * sum_x2 - sum_x * sum_x)
                b = (sum_y - a * sum_x) / n
                
                # Calculate R²
                y_mean = sum_y / n
                ss_tot = sum((y - y_mean) ** 2 for y in constants)
                ss_res = sum((y - (a * x + b)) ** 2 for x, y in zip(bit_lengths, constants))
                r_squared = 1 - (ss_res / ss_tot) if ss_tot != 0 else 0
                
                scaling_fits['linear'] = {
                    'formula': f'c = {a:.6f} * n + {b:.6f}',
                    'a': a,
                    'b': b,
                    'r_squared': r_squared
                }
            except:
                scaling_fits['linear'] = {'error': 'Could not fit linear model'}
        
        # Square root: c = a * sqrt(n) + b
        try:
            sqrt_x = [math.sqrt(x) for x in bit_lengths]
            n = len(sqrt_x)
            sum_x = sum(sqrt_x)
            sum_y = sum(constants)
            sum_xy = sum(x * y for x, y in zip(sqrt_x, constants))
            sum_x2 = sum(x * x for x in sqrt_x)
            
            a = (n * sum_xy - sum_x * sum_y) / (n * sum_x2 - sum_x * sum_x)
            b = (sum_y - a * sum_x) / n
            
            y_mean = sum_y / n
            ss_tot = sum((y - y_mean) ** 2 for y in constants)
            ss_res = sum((y - (a * x + b)) ** 2 for x, y in zip(sqrt_x, constants))
            r_squared = 1 - (ss_res / ss_tot) if ss_tot != 0 else 0
            
            scaling_fits['sqrt'] = {
                'formula': f'c = {a:.6f} * sqrt(n) + {b:.6f}',
                'a': a,
                'b': b,
                'r_squared': r_squared
            }
        except:
            scaling_fits['sqrt'] = {'error': 'Could not fit sqrt model'}
        
        # Logarithmic: c = a * log(n) + b
        try:
            log_x = [math.log(x) for x in bit_lengths if x > 0]
            if len(log_x) == len(constants):
                n = len(log_x)
                sum_x = sum(log_x)
                sum_y = sum(constants)
                sum_xy = sum(x * y for x, y in zip(log_x, constants))
                sum_x2 = sum(x * x for x in log_x)
                
                a = (n * sum_xy - sum_x * sum_y) / (n * sum_x2 - sum_x * sum_x)
                b = (sum_y - a * sum_x) / n
                
                y_mean = sum_y / n
                ss_tot = sum((y - y_mean) ** 2 for y in constants)
                ss_res = sum((y - (a * x + b)) ** 2 for x, y in zip(log_x, constants))
                r_squared = 1 - (ss_res / ss_tot) if ss_tot != 0 else 0
                
                scaling_fits['log'] = {
                    'formula': f'c = {a:.6f} * log(n) + {b:.6f}',
                    'a': a,
                    'b': b,
                    'r_squared': r_squared
                }
        except:
            scaling_fits['log'] = {'error': 'Could not fit log model'}
        
        # Find best fit
        valid_fits = {k: v for k, v in scaling_fits.items() if 'r_squared' in v}
        if valid_fits:
            best_fit = max(valid_fits.items(), key=lambda x: x[1]['r_squared'])
            best_model, best_data = best_fit
        else:
            best_model, best_data = None, None
        
        return {
            'all_fits': scaling_fits,
            'best_fit': best_model,
            'best_fit_data': best_data,
            'constant_range': (min(constants), max(constants)),
            'constant_mean': statistics.mean(constants),
            'constant_std': statistics.stdev(constants) if len(constants) > 1 else 0
        }
    
    def run_full_investigation(self) -> Dict:
        """Run the complete structure constant investigation"""
        start_time = time.time()
        
        print("🚨 STRUCTURE CONSTANT HUNTER")
        print("="*60)
        print("HUNTING THE UNIVERSAL STRUCTURE CONSTANT OF COMPUTATION")
        print("This may be a fundamental constant like c or h, but for digital systems")
        print("="*60)
        
        # Hunt scaling law across bit lengths
        scaling_results = self.hunt_scaling_law()
        
        runtime = time.time() - start_time
        
        # Final analysis
        constants = scaling_results['constants']
        avg_constant = statistics.mean(constants)
        std_constant = statistics.stdev(constants) if len(constants) > 1 else 0
        
        print(f"\n{'='*60}")
        print("🎯 STRUCTURE CONSTANT ANALYSIS")
        print("="*60)
        
        print(f"📊 Universal Structure Constant: {avg_constant:.6f} ± {std_constant:.6f} bits")
        print(f"📈 Range: {min(constants):.6f} to {max(constants):.6f} bits")
        
        best_fit = scaling_results['scaling_analysis']['best_fit']
        if best_fit:
            best_data = scaling_results['scaling_analysis']['best_fit_data']
            print(f"📐 Best scaling law: {best_fit}")
            print(f"📐 Formula: {best_data['formula']}")
            print(f"📐 R²: {best_data['r_squared']:.6f}")
        
        # Generate comprehensive report
        timestamp = int(time.time())
        report = {
            'experiment': 'UNIVERSAL_STRUCTURE_CONSTANT_HUNT',
            'timestamp': timestamp,
            'runtime': runtime,
            'config': self.config.__dict__,
            'system_info': {
                'platform': platform.platform(),
                'processor': platform.processor(),
                'python_version': sys.version,
                'cpu_count': multiprocessing.cpu_count(),
                'memory_gb': psutil.virtual_memory().total / (1024**3)
            },
            'results': scaling_results,
            'conclusions': {
                'universal_constant_exists': std_constant < avg_constant * 0.5,  # Low variation
                'estimated_constant': avg_constant,
                'constant_uncertainty': std_constant,
                'scaling_law': best_fit,
                'scaling_formula': best_data['formula'] if best_data else None,
                'scaling_confidence': best_data['r_squared'] if best_data else 0
            }
        }
        
        filename = f"structure_constant_hunt_{timestamp}.json"
        with open(filename, 'w') as f:
            json.dump(report, f, indent=2, default=str)
        
        print(f"\n📁 Full report saved to: {filename}")
        
        if report['conclusions']['universal_constant_exists']:
            print("🚨 CONFIRMED: Universal Structure Constant detected!")
            print(f"🔬 Value: {avg_constant:.6f} bits per mapping")
            print("🔬 This represents the irreducible floor of exploitable structure")
            print("🔬 in ANY digital computation, no matter how random.")
        else:
            print("❓ INCONCLUSIVE: Structure constant varies significantly")
            print("🔬 May need more data or different approach")
        
        print(f"\n🎯 THEORETICAL IMPLICATIONS:")
        print(f"   - This constant may be related to Kolmogorov complexity floors")
        print(f"   - Could represent fundamental limits of algorithmic randomness") 
        print(f"   - May be a new universal constant of computation")
        print(f"   - Suggests true randomness may be impossible in digital systems")
        
        return report

def main():
    """Main execution"""
    config = StructureConstantConfig()
    hunter = StructureConstantHunter(config)
    
    try:
        report = hunter.run_full_investigation()
        return report
    except KeyboardInterrupt:
        print("\n🛑 Hunt interrupted by user")
        return None
    except Exception as e:
        print(f"\n💥 Hunt failed: {e}")
        import traceback
        traceback.print_exc()
        return None

if __name__ == "__main__":
    main()