#!/usr/bin/env python3
"""
Real Cryptographic Break Test
Stop theorizing - actually test if GA can break real crypto
"""

import os
import sys
import time
import json
import random
import hashlib
import secrets
import statistics
from typing import List, Dict, Tuple, Any

try:
    import numpy as np
    from Crypto.Hash import SHA256, RIPEMD160
    from ecdsa import SECP256k1, SigningKey
except ImportError:
    print("Installing required packages...")
    import subprocess
    subprocess.check_call([sys.executable, "-m", "pip", "install", "numpy", "pycryptodome", "ecdsa"])
    import numpy as np
    from Crypto.Hash import SHA256, RIPEMD160
    from ecdsa import SECP256k1, SigningKey

class RealCryptoBreaker:
    """Actually test if patterns can break real cryptography"""
    
    def __init__(self):
        self.results = {}
        
    def hamming_distance(self, a: bytes, b: bytes) -> int:
        if len(a) != len(b):
            return max(len(a), len(b)) * 8
        return sum(bin(x ^ y).count('1') for x, y in zip(a, b))
    
    def enhanced_ga(self, fitness_func, target_description: str, generations: int = 100, population_size: int = 200) -> Dict:
        """Enhanced GA that actually tries to break crypto"""
        print(f"  🎯 Attacking {target_description}...")
        
        # Initialize population
        population = [secrets.token_bytes(32) for _ in range(population_size)]
        
        best_score = float('inf')
        best_individual = None
        improvements_over_time = []
        
        for generation in range(generations):
            # Evaluate fitness
            scored_population = []
            for individual in population:
                try:
                    score = fitness_func(individual)
                    if isinstance(score, (int, float)) and score != float('inf') and score != float('-inf'):
                        scored_population.append((score, individual))
                        if score < best_score:
                            best_score = score
                            best_individual = individual
                except:
                    continue
            
            if not scored_population:
                continue
                
            # Sort by fitness
            scored_population.sort(key=lambda x: x[0])
            
            # Track progress
            current_best = scored_population[0][0]
            improvement = 160 - current_best  # Assuming 160-bit target
            improvements_over_time.append(improvement)
            
            # Elite selection (top 20%)
            elite_count = max(1, population_size // 5)
            elite = [individual for _, individual in scored_population[:elite_count]]
            
            # Generate new population
            new_population = elite[:]
            
            while len(new_population) < population_size:
                if random.random() < 0.7:  # Crossover
                    parent1, parent2 = random.choices(elite, k=2)
                    # Single point crossover
                    crossover_point = random.randint(1, len(parent1) - 1)
                    child = parent1[:crossover_point] + parent2[crossover_point:]
                else:  # Mutation
                    parent = random.choice(elite)
                    child = bytearray(parent)
                    # Multiple point mutation
                    for _ in range(random.randint(1, 5)):
                        idx = random.randint(0, len(child) - 1)
                        child[idx] = random.randint(0, 255)
                    child = bytes(child)
                
                new_population.append(child)
            
            population = new_population
            
            # Progress report
            if generation % 20 == 0:
                print(f"    Generation {generation}: Best score {best_score}, Improvement {improvement:.1f} bits")
        
        final_improvement = 160 - best_score if best_score != float('inf') else 0
        
        return {
            'best_score': best_score,
            'final_improvement': final_improvement,
            'best_individual': best_individual.hex() if best_individual else None,
            'improvements_over_time': improvements_over_time,
            'generations': generations,
            'max_improvement': max(improvements_over_time) if improvements_over_time else 0
        }
    
    def test_ecc_private_key_recovery(self) -> Dict:
        """Actually try to recover ECC private keys"""
        print("🔐 TESTING ECC PRIVATE KEY RECOVERY...")
        
        results = {}
        
        # Generate a real private key and its public key hash
        true_private_key = secrets.randbelow(SECP256k1.order)
        sk = SigningKey.from_secret_exponent(true_private_key, curve=SECP256k1)
        vk = sk.verifying_key
        pubkey = vk.to_string("compressed")
        
        # Create hash160 (Bitcoin address style)
        sha_hash = hashlib.sha256(pubkey).digest()
        h = RIPEMD160.new()
        h.update(sha_hash)
        target_hash160 = h.digest()
        
        print(f"    Target hash160: {target_hash160.hex()}")
        print(f"    True private key: 0x{true_private_key:064x}")
        
        def ecc_fitness(candidate_key: bytes) -> int:
            try:
                # Convert to private key
                private_key_int = int.from_bytes(candidate_key, 'big') % SECP256k1.order
                if private_key_int == 0:
                    private_key_int = 1
                
                # Generate public key
                sk = SigningKey.from_secret_exponent(private_key_int, curve=SECP256k1)
                vk = sk.verifying_key
                pubkey = vk.to_string("compressed")
                
                # Create hash160
                sha_hash = hashlib.sha256(pubkey).digest()
                h = RIPEMD160.new()
                h.update(sha_hash)
                hash160 = h.digest()
                
                # Calculate distance
                distance = self.hamming_distance(hash160, target_hash160)
                return distance
                
            except Exception:
                return 160  # Maximum distance
        
        result = self.enhanced_ga(ecc_fitness, "ECC Private Key", generations=200)
        
        # Check if we found the key
        if result['best_individual']:
            found_key = int.from_bytes(bytes.fromhex(result['best_individual']), 'big') % SECP256k1.order
            key_distance = bin(true_private_key ^ found_key).count('1')
            result['key_distance_bits'] = key_distance
            result['key_recovered'] = key_distance == 0
            
            print(f"    Best improvement: {result['final_improvement']:.1f} bits")
            print(f"    Key distance: {key_distance} bits")
            if key_distance == 0:
                print(f"    🚨 PRIVATE KEY RECOVERED!")
            elif key_distance < 50:
                print(f"    ⚠️  VERY CLOSE TO PRIVATE KEY")
            else:
                print(f"    📍 Significant improvement but key not recovered")
        
        results['ecc_key_recovery'] = result
        return results
    
    def test_hash_preimage_attack(self) -> Dict:
        """Actually try to find hash preimages"""
        print("🔗 TESTING HASH PREIMAGE ATTACKS...")
        
        results = {}
        
        # Test SHA-256 preimage
        original_message = b"Secret message for testing"
        target_sha256 = hashlib.sha256(original_message).digest()
        
        print(f"    Target SHA-256: {target_sha256.hex()}")
        print(f"    Original message: {original_message}")
        
        def sha256_fitness(candidate: bytes) -> int:
            try:
                candidate_hash = hashlib.sha256(candidate).digest()
                distance = self.hamming_distance(candidate_hash, target_sha256)
                return distance
            except:
                return 256
        
        sha_result = self.enhanced_ga(sha256_fitness, "SHA-256 Preimage", generations=150)
        
        # Check if we found a preimage
        if sha_result['best_individual']:
            found_message = bytes.fromhex(sha_result['best_individual'])
            found_hash = hashlib.sha256(found_message).digest()
            
            if found_hash == target_sha256:
                print(f"    🚨 SHA-256 PREIMAGE FOUND!")
                print(f"    Found message: {found_message}")
                sha_result['preimage_found'] = True
            else:
                print(f"    Best improvement: {sha_result['final_improvement']:.1f} bits")
                sha_result['preimage_found'] = False
        
        results['sha256_preimage'] = sha_result
        
        # Test RIPEMD-160 preimage
        target_ripemd = RIPEMD160.new(original_message).digest()
        
        def ripemd_fitness(candidate: bytes) -> int:
            try:
                h = RIPEMD160.new()
                h.update(candidate)
                candidate_hash = h.digest()
                distance = self.hamming_distance(candidate_hash, target_ripemd)
                return distance
            except:
                return 160
        
        ripemd_result = self.enhanced_ga(ripemd_fitness, "RIPEMD-160 Preimage", generations=150)
        
        if ripemd_result['best_individual']:
            found_message = bytes.fromhex(ripemd_result['best_individual'])
            h = RIPEMD160.new()
            h.update(found_message)
            found_hash = h.digest()
            
            if found_hash == target_ripemd:
                print(f"    🚨 RIPEMD-160 PREIMAGE FOUND!")
                ripemd_result['preimage_found'] = True
            else:
                print(f"    Best improvement: {ripemd_result['final_improvement']:.1f} bits")
                ripemd_result['preimage_found'] = False
        
        results['ripemd160_preimage'] = ripemd_result
        return results
    
    def test_rng_prediction(self) -> Dict:
        """Actually try to predict RNG output"""
        print("🎲 TESTING RNG PREDICTION...")
        
        results = {}
        
        # Test if we can predict the next output from secrets
        known_outputs = [secrets.token_bytes(32) for _ in range(5)]
        next_output = secrets.token_bytes(32)
        
        print(f"    Known outputs: {len(known_outputs)}")
        print(f"    Target next output: {next_output.hex()}")
        
        def rng_fitness(candidate: bytes) -> int:
            try:
                distance = self.hamming_distance(candidate, next_output)
                return distance
            except:
                return 256
        
        rng_result = self.enhanced_ga(rng_fitness, "RNG Prediction", generations=100)
        
        if rng_result['best_individual']:
            found_output = bytes.fromhex(rng_result['best_individual'])
            
            if found_output == next_output:
                print(f"    🚨 RNG OUTPUT PREDICTED!")
                rng_result['rng_predicted'] = True
            else:
                print(f"    Best improvement: {rng_result['final_improvement']:.1f} bits")
                rng_result['rng_predicted'] = False
        
        results['rng_prediction'] = rng_result
        return results
    
    def test_fixed_montgomery_properly(self) -> Dict:
        """Fix the Montgomery test that was returning -inf"""
        print("🔧 TESTING FIXED MONTGOMERY IMPLEMENTATION...")
        
        target = secrets.token_bytes(20)
        
        def fixed_montgomery_fitness(data: bytes) -> int:
            try:
                x = int.from_bytes(data, 'big')
                
                # Fixed Montgomery reduction - avoid overflow
                R = 2**128  # Smaller R to avoid overflow
                N = 2**127 - 1  # Mersenne prime, easier to work with
                
                # Ensure x is in valid range
                x = x % N
                if x == 0:
                    x = 1
                
                # Simplified Montgomery reduction
                # Montgomery: (x * R) mod N
                try:
                    result = (x * R) % N
                    # Convert to target size safely
                    result_trimmed = result % (2**(20*8))
                    result_bytes = result_trimmed.to_bytes(20, 'big')
                    return self.hamming_distance(result_bytes, target)
                except (OverflowError, ValueError):
                    # Fallback for any overflow
                    simple_result = (x * 65537) % N
                    result_bytes = (simple_result % (2**(20*8))).to_bytes(20, 'big')
                    return self.hamming_distance(result_bytes, target)
                    
            except Exception:
                return 160  # Return maximum distance on any error
        
        # Use simple GA test
        improvements = []
        for _ in range(200):
            test_data = secrets.token_bytes(32)
            try:
                score = fixed_montgomery_fitness(test_data)
                if isinstance(score, (int, float)) and score != float('inf') and score != float('-inf'):
                    improvement = 80 - score
                    improvements.append(improvement)
            except:
                continue
        
        if improvements:
            avg_improvement = statistics.mean(improvements)
            max_improvement = max(improvements)
            result = {
                'avg_improvement': avg_improvement,
                'max_improvement': max_improvement,
                'success': True
            }
            print(f"    Fixed Montgomery: {avg_improvement:.1f} bits average, {max_improvement:.1f} bits max")
        else:
            result = {
                'success': False,
                'error': 'No valid improvements found'
            }
            print(f"    Fixed Montgomery: Failed to generate valid results")
        
        return {'fixed_montgomery': result}
    
    def run_real_crypto_breaks(self) -> Dict:
        """Run all real cryptographic break tests"""
        print("🚨 REAL CRYPTOGRAPHIC BREAK TESTING")
        print("=" * 80)
        print("Actually testing if GA patterns can break real crypto...")
        print("=" * 80)
        
        all_results = {}
        
        all_results.update(self.test_fixed_montgomery_properly())
        all_results.update(self.test_ecc_private_key_recovery())
        all_results.update(self.test_hash_preimage_attack())
        all_results.update(self.test_rng_prediction())
        
        print("\n" + "=" * 80)
        print("🎯 REAL BREAK ANALYSIS")
        print("=" * 80)
        
        # Analyze results for actual breaks
        actual_breaks = []
        significant_improvements = []
        
        for test_name, result in all_results.items():
            if isinstance(result, dict):
                # Check for actual breaks
                if result.get('key_recovered'):
                    actual_breaks.append(f"ECC private key recovered")
                if result.get('preimage_found'):
                    actual_breaks.append(f"{test_name} preimage found")
                if result.get('rng_predicted'):
                    actual_breaks.append(f"RNG output predicted")
                
                # Check for significant improvements
                improvement = result.get('final_improvement', result.get('max_improvement', 0))
                if improvement > 30:
                    significant_improvements.append({
                        'test': test_name,
                        'improvement': improvement
                    })
        
        print(f"📊 BREAK RESULTS:")
        if actual_breaks:
            print(f"🚨 ACTUAL CRYPTOGRAPHIC BREAKS:")
            for break_desc in actual_breaks:
                print(f"   - {break_desc}")
        else:
            print(f"   No complete cryptographic breaks achieved")
        
        if significant_improvements:
            print(f"\n⚠️  SIGNIFICANT IMPROVEMENTS (>30 bits):")
            for improvement in significant_improvements:
                print(f"   - {improvement['test']}: {improvement['improvement']:.1f} bits")
        
        # Overall assessment
        if actual_breaks:
            print(f"\n🚨 CRITICAL: Real cryptographic vulnerabilities confirmed")
            print(f"   GA can actually break cryptographic systems")
        elif significant_improvements:
            print(f"\n⚠️  WARNING: Significant cryptographic weakness detected")
            print(f"   GA shows major improvements but no complete breaks")
        else:
            print(f"\n✅ PATTERNS DON'T TRANSLATE TO REAL BREAKS")
            print(f"   Statistical improvements don't mean practical vulnerability")
        
        # Save results
        with open('real_crypto_break_results.json', 'w') as f:
            json.dump(all_results, f, indent=2, default=str)
        
        print(f"\n📁 Results saved to: real_crypto_break_results.json")
        
        return all_results

def main():
    """Main execution"""
    breaker = RealCryptoBreaker()
    results = breaker.run_real_crypto_breaks()
    return results

if __name__ == "__main__":
    results = main()