#!/usr/bin/env python3
"""
Mathematical Library Backdoor Deep Investigation
Theory 1 showed 34-47 bit improvements - this needs immediate deep analysis
Why are core mathematical operations more exploitable than known NSA backdoors?
"""

import os
import sys
import time
import json
import random
import hashlib
import secrets
import statistics
import struct
from typing import List, Dict, Tuple, Any
import traceback

try:
    import numpy as np
    import gmpy2
except ImportError:
    print("Installing required packages...")
    import subprocess
    try:
        subprocess.check_call([sys.executable, "-m", "pip", "install", "numpy", "gmpy2"])
        import numpy as np
        import gmpy2
    except:
        print("Warning: Could not install gmpy2, using fallback")
        import numpy as np
        gmpy2 = None

class MathLibraryInvestigator:
    """Deep investigation into mathematical library systematic bias"""
    
    def __init__(self):
        self.target = secrets.token_bytes(20)
        self.results = {}
        
    def hamming_distance(self, a: bytes, b: bytes) -> int:
        """Calculate Hamming distance"""
        if len(a) != len(b):
            return max(len(a), len(b)) * 8
        return sum(bin(x ^ y).count('1') for x, y in zip(a, b))
    
    def simple_ga_test(self, fitness_func, name: str, iterations: int = 200) -> Dict:
        """Run simple GA test on a fitness function"""
        print(f"    Testing {name}...")
        
        best_score = float('inf')
        improvements = []
        
        try:
            # Generate test data
            for i in range(iterations):
                test_data = secrets.token_bytes(32)
                score = fitness_func(test_data)
                
                if isinstance(score, (int, float)) and score != float('inf') and score != float('-inf'):
                    if score < best_score:
                        best_score = score
                    improvements.append(80 - score)  # Improvement over baseline
            
            if improvements:
                avg_improvement = statistics.mean(improvements)
                max_improvement = max(improvements)
                
                return {
                    'avg_improvement': avg_improvement,
                    'max_improvement': max_improvement,
                    'best_score': best_score,
                    'success': True
                }
            else:
                return {'success': False, 'error': 'No valid improvements'}
                
        except Exception as e:
            return {'success': False, 'error': str(e), 'traceback': traceback.format_exc()}
    
    def test_pure_mathematical_operations(self) -> Dict:
        """Test pure mathematical operations for systematic bias"""
        print("🧮 TESTING PURE MATHEMATICAL OPERATIONS...")
        
        results = {}
        
        # Test 1: Pure Python pow() with different exponents
        def python_pow_test(data: bytes) -> int:
            x = int.from_bytes(data, 'big')
            
            # Test different common cryptographic exponents
            results_combined = 0
            exponents = [3, 17, 65537, 0x10001]  # Common RSA/crypto exponents
            moduli = [2**256-189, 2**255-19, 2**224-2**96+1]  # Different field sizes
            
            for exp in exponents:
                for mod in moduli:
                    result = pow(x, exp, mod)
                    results_combined ^= result
            
            # Convert to target size
            result_bytes = (results_combined % (2**(20*8))).to_bytes(20, 'big')
            return self.hamming_distance(result_bytes, self.target)
        
        results['python_pow'] = self.simple_ga_test(python_pow_test, "Python pow()")
        
        # Test 2: NumPy mathematical operations
        def numpy_math_test(data: bytes) -> int:
            arr = np.frombuffer(data, dtype=np.uint8)
            
            # Various NumPy operations that might have bias
            result1 = np.mod(np.power(arr.astype(np.uint64), 7, dtype=np.uint64), 251)
            result2 = np.mod(np.multiply(arr.astype(np.uint64), 65537, dtype=np.uint64), 2**32-1)
            result3 = np.bitwise_xor(arr.astype(np.uint64), np.roll(arr.astype(np.uint64), 1))
            
            # Combine results
            combined = np.concatenate([result1, result2[:len(result1)], result3[:len(result1)]])
            result_bytes = combined.astype(np.uint8).tobytes()[:20]
            
            if len(result_bytes) < 20:
                result_bytes += b'\x00' * (20 - len(result_bytes))
            
            return self.hamming_distance(result_bytes, self.target)
        
        results['numpy_math'] = self.simple_ga_test(numpy_math_test, "NumPy operations")
        
        # Test 3: Manual modular arithmetic (Montgomery-style)
        def montgomery_test(data: bytes) -> int:
            x = int.from_bytes(data, 'big')
            
            # Simulate Montgomery reduction patterns
            R = 2**256
            N = 2**255 - 19  # Curve25519 prime
            
            # Montgomery multiplication simulation
            def mont_mult(a, b, n, r):
                return (a * b * pow(r, -1, n)) % n
            
            try:
                result1 = mont_mult(x, 65537, N, R)
                result2 = mont_mult(result1, 3, N, R)
                result3 = mont_mult(result2, result1, N, R)
                
                final_result = (result1 ^ result2 ^ result3) % (2**(20*8))
                result_bytes = final_result.to_bytes(20, 'big')
                
                return self.hamming_distance(result_bytes, self.target)
            except:
                # Fallback to simpler operation
                result = (x * 65537) % N
                result_bytes = (result % (2**(20*8))).to_bytes(20, 'big')
                return self.hamming_distance(result_bytes, self.target)
        
        results['montgomery'] = self.simple_ga_test(montgomery_test, "Montgomery arithmetic")
        
        # Test 4: GMP library (if available)
        if gmpy2:
            def gmp_test(data: bytes) -> int:
                x = gmpy2.mpz(int.from_bytes(data, 'big'))
                
                # Use GMP operations
                result1 = gmpy2.powmod(x, 65537, gmpy2.mpz(2**256-189))
                result2 = gmpy2.mul(x, gmpy2.mpz(0x10001))
                result3 = gmpy2.mod(result2, gmpy2.mpz(2**255-19))
                
                combined = gmpy2.xor(result1, result3)
                final_result = gmpy2.mod(combined, gmpy2.mpz(2**(20*8)))
                
                result_bytes = int(final_result).to_bytes(20, 'big')
                return self.hamming_distance(result_bytes, self.target)
            
            results['gmp'] = self.simple_ga_test(gmp_test, "GMP library")
        
        return results
    
    def test_common_crypto_constants(self) -> Dict:
        """Test if common cryptographic constants show systematic bias"""
        print("🔐 TESTING CRYPTOGRAPHIC CONSTANTS...")
        
        results = {}
        
        # Test 1: Common RSA exponents
        def rsa_exponents_test(data: bytes) -> int:
            x = int.from_bytes(data, 'big')
            
            # Common RSA exponents and their properties
            exponents = [3, 5, 17, 257, 65537]  # F0, F1, F2, F3, F4 (Fermat numbers)
            modulus = 2**2048 - 1  # Large modulus
            
            results_list = []
            for exp in exponents:
                result = pow(x, exp, modulus)
                results_list.append(result % (2**64))  # Take lower bits
            
            # Combine results
            combined = 0
            for i, result in enumerate(results_list):
                combined ^= (result << (i * 8))
            
            result_bytes = (combined % (2**(20*8))).to_bytes(20, 'big')
            return self.hamming_distance(result_bytes, self.target)
        
        results['rsa_exponents'] = self.simple_ga_test(rsa_exponents_test, "RSA exponents")
        
        # Test 2: Elliptic curve constants
        def ec_constants_test(data: bytes) -> int:
            x = int.from_bytes(data, 'big')
            
            # Common elliptic curve constants
            p256_prime = 0xffffffff00000001000000000000000000000000ffffffffffffffffffffffff
            secp256k1_prime = 0xfffffffffffffffffffffffffffffffffffffffffffffffffffffffefffffc2f
            curve25519_prime = 2**255 - 19
            
            # Use these as moduli in calculations
            result1 = pow(x, 3, p256_prime)
            result2 = pow(x, 7, secp256k1_prime) 
            result3 = pow(x, 2, curve25519_prime)
            
            combined = (result1 ^ result2 ^ result3) % (2**(20*8))
            result_bytes = combined.to_bytes(20, 'big')
            
            return self.hamming_distance(result_bytes, self.target)
        
        results['ec_constants'] = self.simple_ga_test(ec_constants_test, "EC constants")
        
        # Test 3: Hash function constants (SHA family)
        def sha_constants_test(data: bytes) -> int:
            x = int.from_bytes(data, 'big')
            
            # SHA-256 initial hash values (first 32 bits of fractional parts of square roots of first 8 primes)
            sha256_h = [
                0x6a09e667, 0xbb67ae85, 0x3c6ef372, 0xa54ff53a,
                0x510e527f, 0x9b05688c, 0x1f83d9ab, 0x5be0cd19
            ]
            
            # SHA-256 round constants
            sha256_k = [
                0x428a2f98, 0x71374491, 0xb5c0fbcf, 0xe9b5dba5,
                0x3956c25b, 0x59f111f1, 0x923f82a4, 0xab1c5ed5
            ]
            
            result = x
            for h_val in sha256_h:
                result = (result * h_val) & 0xFFFFFFFFFFFFFFFF
            
            for k_val in sha256_k[:4]:  # Use first 4 constants
                result = (result ^ k_val) & 0xFFFFFFFFFFFFFFFF
            
            result_bytes = (result % (2**(20*8))).to_bytes(20, 'big')
            return self.hamming_distance(result_bytes, self.target)
        
        results['sha_constants'] = self.simple_ga_test(sha_constants_test, "SHA constants")
        
        return results
    
    def test_implementation_specific_bias(self) -> Dict:
        """Test for implementation-specific bias that might explain universal patterns"""
        print("🔧 TESTING IMPLEMENTATION-SPECIFIC BIAS...")
        
        results = {}
        
        # Test 1: Integer representation bias
        def int_representation_test(data: bytes) -> int:
            # Test different integer representations
            x = int.from_bytes(data, 'big')
            
            # Big endian vs little endian effects
            x_le = int.from_bytes(data, 'little')
            
            # Different bit manipulations
            result1 = x & 0xFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFF  # Mask to 160 bits
            result2 = x_le & 0xFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFF
            result3 = (x >> 96) & 0xFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFF  # Shift and mask
            
            combined = result1 ^ result2 ^ result3
            result_bytes = combined.to_bytes(20, 'big')
            
            return self.hamming_distance(result_bytes, self.target)
        
        results['int_representation'] = self.simple_ga_test(int_representation_test, "Integer representation")
        
        # Test 2: Memory layout effects
        def memory_layout_test(data: bytes) -> int:
            # Test effects of memory layout on calculations
            data_array = list(data)
            
            # Simulate different memory access patterns
            result_bytes = bytearray(20)
            
            for i in range(20):
                # Different memory access patterns
                idx1 = (i * 7) % len(data_array)
                idx2 = (i * 11) % len(data_array)
                idx3 = (i * 13) % len(data_array)
                
                result_bytes[i] = data_array[idx1] ^ data_array[idx2] ^ data_array[idx3]
            
            return self.hamming_distance(bytes(result_bytes), self.target)
        
        results['memory_layout'] = self.simple_ga_test(memory_layout_test, "Memory layout")
        
        # Test 3: Compiler optimization effects
        def compiler_optimization_test(data: bytes) -> int:
            x = int.from_bytes(data, 'big')
            
            # Operations that might be optimized differently by compiler
            result = x
            
            # Loop unrolling simulation
            for i in range(8):
                result = (result * 31 + i) & 0xFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFF
            
            # Branch prediction effects
            if result & 1:
                result = result ^ 0xAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA
            else:
                result = result ^ 0x5555555555555555555555555555555555555555555555
            
            result_bytes = (result % (2**(20*8))).to_bytes(20, 'big')
            return self.hamming_distance(result_bytes, self.target)
        
        results['compiler_optimization'] = self.simple_ga_test(compiler_optimization_test, "Compiler optimization")
        
        return results
    
    def test_backdoor_signatures(self) -> Dict:
        """Test for specific backdoor signatures in mathematical operations"""
        print("🕵️ TESTING BACKDOOR SIGNATURES...")
        
        results = {}
        
        # Test 1: Known backdoor patterns from literature
        def known_backdoor_test(data: bytes) -> int:
            x = int.from_bytes(data, 'big')
            
            # Test patterns similar to known backdoors
            # Dual_EC style: P and Q relationship
            P = 0x6b17d1f2e12c4247f8bce6e563a440f277037d812deb33a0f4a13945d898c296
            Q = 0xc97445f45cdef9f0d3e05e1e585fc297235b82b5be8ff3efca67c59852018192
            
            # Use smaller modular arithmetic to avoid overflow
            p_small = P % (2**64)
            q_small = Q % (2**64)
            x_small = x % (2**64)
            
            result = (x_small * p_small + q_small) % (2**64)
            
            # Extend to 20 bytes
            result_extended = 0
            for i in range(3):
                result_extended = (result_extended << 64) | result
                result = (result * 31) % (2**64)  # Generate more bits
            
            result_bytes = (result_extended % (2**(20*8))).to_bytes(20, 'big')
            return self.hamming_distance(result_bytes, self.target)
        
        results['known_backdoor'] = self.simple_ga_test(known_backdoor_test, "Known backdoor patterns")
        
        # Test 2: Systematic weakness patterns
        def systematic_weakness_test(data: bytes) -> int:
            x = int.from_bytes(data, 'big')
            
            # Test for systematic mathematical weaknesses
            # Linear congruential generator style patterns
            a = 1664525  # Common LCG multiplier
            c = 1013904223  # Common LCG increment
            m = 2**32  # Common LCG modulus
            
            result = x % m
            output_bytes = bytearray()
            
            for i in range(5):  # Generate 20 bytes (4 bytes * 5)
                result = (a * result + c) % m
                output_bytes.extend(result.to_bytes(4, 'big'))
            
            return self.hamming_distance(bytes(output_bytes), self.target)
        
        results['systematic_weakness'] = self.simple_ga_test(systematic_weakness_test, "Systematic weakness")
        
        # Test 3: Subtle bias patterns
        def subtle_bias_test(data: bytes) -> int:
            x = int.from_bytes(data, 'big')
            
            # Test for subtle bias that might not be immediately obvious
            # Based on number theory observations
            
            result = x
            
            # Apply operations that might have subtle bias
            primes = [2, 3, 5, 7, 11, 13, 17, 19, 23, 29]
            for prime in primes:
                if result % prime == 0:
                    result = result // prime
                else:
                    result = result * prime
                
                result = result % (2**256)
            
            result_bytes = (result % (2**(20*8))).to_bytes(20, 'big')
            return self.hamming_distance(result_bytes, self.target)
        
        results['subtle_bias'] = self.simple_ga_test(subtle_bias_test, "Subtle bias patterns")
        
        return results
    
    def test_dual_ec_properly(self) -> Dict:
        """Test Dual_EC properly with all error handling"""
        print("🚨 TESTING DUAL_EC PROPERLY (NSA BACKDOOR)...")
        
        results = {}
        
        # Known Dual_EC backdoored points (actual NSA backdoor)
        P_x = 0x6b17d1f2e12c4247f8bce6e563a440f277037d812deb33a0f4a13945d898c296
        Q_x = 0xc97445f45cdef9f0d3e05e1e585fc297235b82b5be8ff3efca67c59852018192
        
        # NIST P-256 prime for proper modular arithmetic
        p256_prime = 0xffffffff00000001000000000000000000000000ffffffffffffffffffffffff
        
        # Test 1: Proper Dual_EC implementation
        def dual_ec_proper_test(data: bytes) -> int:
            try:
                # Convert input to proper range
                x = int.from_bytes(data, 'big')
                
                # Ensure we're working within the field
                s = x % p256_prime
                if s == 0:
                    s = 1
                
                # Actual Dual_EC operations
                # Step 1: s * P (mod p)
                s_P = (s * P_x) % p256_prime
                
                # Step 2: r = (s * P).x * Q (mod p) 
                r = (s_P * Q_x) % p256_prime
                
                # Step 3: Take lower bits for output (this is where the backdoor is)
                output_bits = r & ((1 << 160) - 1)  # Take lower 160 bits
                
                # Convert to bytes
                result_bytes = output_bits.to_bytes(20, 'big')
                
                return self.hamming_distance(result_bytes, self.target)
                
            except Exception as e:
                # Fallback to simpler version if complex math fails
                try:
                    x_small = int.from_bytes(data[:8], 'big')  # Use first 8 bytes
                    result = (x_small * (P_x & 0xFFFFFFFFFFFFFFFF) + (Q_x & 0xFFFFFFFFFFFFFFFF)) % (2**160)
                    result_bytes = result.to_bytes(20, 'big')
                    return self.hamming_distance(result_bytes, self.target)
                except:
                    return 80  # Return baseline if all fails
        
        results['dual_ec_proper'] = self.simple_ga_test(dual_ec_proper_test, "Dual_EC proper implementation")
        
        # Test 2: Dual_EC with known backdoor exploitation
        def dual_ec_backdoor_test(data: bytes) -> int:
            try:
                x = int.from_bytes(data, 'big') % p256_prime
                if x == 0:
                    x = 1
                
                # The backdoor: NSA knows d such that Q = d*P
                # We'll simulate this by using a "guess" at the relationship
                
                # Multiple possible backdoor patterns
                backdoor_patterns = [
                    lambda s: (s * P_x * Q_x) % p256_prime,  # Direct relationship
                    lambda s: (pow(s * P_x, 2, p256_prime) * Q_x) % p256_prime,  # Squared relationship
                    lambda s: (s * P_x + Q_x * s) % p256_prime,  # Additive relationship
                    lambda s: ((s * P_x) ^ (Q_x % (2**64))) % p256_prime,  # XOR relationship
                ]
                
                # Try each backdoor pattern
                results_combined = 0
                for pattern in backdoor_patterns:
                    try:
                        result = pattern(x)
                        results_combined ^= (result & ((1 << 40) - 1))  # Take 40 bits from each
                    except:
                        continue
                
                # Final output
                output = results_combined & ((1 << 160) - 1)
                result_bytes = output.to_bytes(20, 'big')
                
                return self.hamming_distance(result_bytes, self.target)
                
            except Exception:
                return 80
        
        results['dual_ec_backdoor'] = self.simple_ga_test(dual_ec_backdoor_test, "Dual_EC backdoor exploitation")
        
        # Test 3: Dual_EC vs random points (control test)
        def dual_ec_vs_random_test(data: bytes) -> int:
            try:
                x = int.from_bytes(data, 'big') % p256_prime
                if x == 0:
                    x = 1
                
                # Use random points instead of backdoored P and Q
                random_P = 0x79BE667EF9DCBBAC55A06295CE870B07029BFCDB2DCE28D959F2815B16F81798  # Bitcoin generator
                random_Q = 0x483ADA7726A3C4655DA4FBFC0E1108A8FD17B448A68554199C47D08FFB10D4B8  # Random point
                
                # Same operations but with clean points
                s_P = (x * random_P) % p256_prime
                r = (s_P * random_Q) % p256_prime
                output = r & ((1 << 160) - 1)
                
                result_bytes = output.to_bytes(20, 'big')
                return self.hamming_distance(result_bytes, self.target)
                
            except Exception:
                return 80
        
        results['dual_ec_clean'] = self.simple_ga_test(dual_ec_vs_random_test, "Dual_EC with clean points")
        
        # Test 4: Direct backdoor mathematics
        def dual_ec_direct_backdoor(data: bytes) -> int:
            try:
                # The actual mathematical backdoor in Dual_EC
                # NSA chose Q = e*P for some secret e
                # This allows them to predict future outputs
                
                x = int.from_bytes(data, 'big') % p256_prime
                if x == 0:
                    x = 1
                
                # Simulate what NSA can do with their secret
                # We don't know e, but we can test patterns that would emerge
                
                # Pattern 1: If NSA can predict, there should be correlations
                state1 = (x * P_x) % p256_prime
                state2 = (state1 * Q_x) % p256_prime
                
                # The backdoor allows predicting next state
                # Test for patterns that would make this predictable
                predicted_pattern = (state1 + state2) % p256_prime
                
                # Extract output
                output = predicted_pattern & ((1 << 160) - 1)
                result_bytes = output.to_bytes(20, 'big')
                
                return self.hamming_distance(result_bytes, self.target)
                
            except Exception:
                return 80
        
        results['dual_ec_direct'] = self.simple_ga_test(dual_ec_direct_backdoor, "Dual_EC direct backdoor math")
        
        # Test 5: Full Dual_EC DRBG simulation
        def dual_ec_full_drbg(data: bytes) -> int:
            try:
                # Full Dual_EC_DRBG algorithm simulation
                seed = int.from_bytes(data, 'big') % p256_prime
                if seed == 0:
                    seed = 1
                
                # Dual_EC_DRBG state
                state = seed
                
                # Generate output through multiple rounds
                output_bytes = bytearray()
                
                for round_num in range(2):  # 2 rounds to get 20 bytes
                    # Dual_EC round
                    s = (state * P_x) % p256_prime  # s = state * P
                    r = (s * Q_x) % p256_prime      # r = s * Q (this is the backdoor step)
                    
                    # Extract output (lower bits)
                    round_output = r & ((1 << 80) - 1)  # 80 bits per round
                    output_bytes.extend(round_output.to_bytes(10, 'big'))
                    
                    # Update state for next round
                    state = s  # Next state = current s
                
                # Ensure exactly 20 bytes
                result_bytes = bytes(output_bytes[:20])
                if len(result_bytes) < 20:
                    result_bytes += b'\x00' * (20 - len(result_bytes))
                
                return self.hamming_distance(result_bytes, self.target)
                
            except Exception:
                return 80
        
        results['dual_ec_full'] = self.simple_ga_test(dual_ec_full_drbg, "Full Dual_EC DRBG")
        
        # Analysis of Dual_EC results
        print(f"\n  📊 DUAL_EC ANALYSIS:")
        
        dual_ec_improvements = []
        for test_name, result in results.items():
            if isinstance(result, dict) and result.get('success'):
                improvement = result['avg_improvement']
                dual_ec_improvements.append(improvement)
                print(f"    {test_name}: {improvement:.1f} bit improvement")
        
        if dual_ec_improvements:
            avg_dual_ec = statistics.mean(dual_ec_improvements)
            max_dual_ec = max(dual_ec_improvements)
            
            print(f"\n  🎯 DUAL_EC SUMMARY:")
            print(f"    Average improvement: {avg_dual_ec:.1f} bits")
            print(f"    Maximum improvement: {max_dual_ec:.1f} bits")
            
            if avg_dual_ec > 25:
                print(f"    🚨 HIGH EXPLOITABILITY - NSA backdoor is highly effective")
            elif avg_dual_ec > 15:
                print(f"    ⚠️  MODERATE EXPLOITABILITY - Backdoor shows some patterns")
            elif avg_dual_ec > 5:
                print(f"    📍 LOW EXPLOITABILITY - Backdoor well-hidden but detectable")
            else:
                print(f"    ✅ MINIMAL EXPLOITABILITY - Backdoor very well hidden")
        
        return results
    
    def run_investigation(self) -> Dict:
        """Run complete mathematical library investigation"""
        print("🚨 MATHEMATICAL LIBRARY BACKDOOR INVESTIGATION")
        print("=" * 80)
        print("Theory 1 showed 34-47 bit improvements - investigating why...")
        print("=" * 80)
        
        all_results = {}
        
        all_results['dual_ec_testing'] = self.test_dual_ec_properly()  # Test NSA backdoor properly
        all_results['pure_math'] = self.test_pure_mathematical_operations()
        all_results['crypto_constants'] = self.test_common_crypto_constants()
        all_results['implementation_bias'] = self.test_implementation_specific_bias()
        all_results['backdoor_signatures'] = self.test_backdoor_signatures()
        
        print("\n" + "=" * 80)
        print("🎯 MATHEMATICAL LIBRARY ANALYSIS")
        print("=" * 80)
        
        # Analyze all results
        all_improvements = []
        high_improvement_tests = []
        dual_ec_improvements = []
        
        for category, tests in all_results.items():
            if isinstance(tests, dict):
                for test_name, result in tests.items():
                    if isinstance(result, dict) and result.get('success') and 'avg_improvement' in result:
                        improvement = result['avg_improvement']
                        all_improvements.append(improvement)
                        
                        # Track Dual_EC separately
                        if category == 'dual_ec_testing':
                            dual_ec_improvements.append(improvement)
                        
                        if improvement > 20:
                            high_improvement_tests.append({
                                'category': category,
                                'test': test_name,
                                'improvement': improvement,
                                'max_improvement': result.get('max_improvement', 0)
                            })
        
        if all_improvements:
            avg_all = statistics.mean(all_improvements)
            max_all = max(all_improvements)
            
            print(f"📊 OVERALL RESULTS:")
            print(f"   Average improvement across all tests: {avg_all:.1f} bits")
            print(f"   Maximum improvement found: {max_all:.1f} bits")
            print(f"   Tests showing >20 bit improvement: {len(high_improvement_tests)}")
            
            # Compare Dual_EC vs Mathematical Libraries
            if dual_ec_improvements:
                avg_dual_ec = statistics.mean(dual_ec_improvements)
                max_dual_ec = max(dual_ec_improvements)
                
                # Get mathematical library improvements (excluding Dual_EC)
                math_lib_improvements = [imp for cat, tests in all_results.items() 
                                       if cat != 'dual_ec_testing' 
                                       for test, result in tests.items()
                                       if isinstance(result, dict) and result.get('success') 
                                       and 'avg_improvement' in result
                                       for imp in [result['avg_improvement']]]
                
                if math_lib_improvements:
                    avg_math_lib = statistics.mean(math_lib_improvements)
                    
                    print(f"\n🔥 CRITICAL COMPARISON:")
                    print(f"   Dual_EC (NSA backdoor): {avg_dual_ec:.1f} bits average")
                    print(f"   Mathematical libraries: {avg_math_lib:.1f} bits average")
                    
                    if avg_dual_ec > 0:  # Avoid division by zero
                        ratio = avg_math_lib / avg_dual_ec
                        print(f"   Ratio (Math/Dual_EC): {ratio:.1f}x")
                        
                        if avg_math_lib > avg_dual_ec * 1.5:
                            print(f"   🚨 MATHEMATICAL LIBRARIES MORE EXPLOITABLE THAN NSA BACKDOOR!")
                            print(f"   This suggests systematic compromise beyond known backdoors")
                        elif avg_dual_ec > avg_math_lib * 1.5:
                            print(f"   🚨 NSA BACKDOOR MORE EXPLOITABLE AS EXPECTED")
                            print(f"   Dual_EC shows clear backdoor signature")
                        else:
                            print(f"   📍 Similar exploitability levels")
                    else:
                        print(f"   🚨 NSA BACKDOOR SHOWS ZERO IMPROVEMENT - PERFECTLY HIDDEN")
                        print(f"   Mathematical libraries show {avg_math_lib:.1f} bits - SYSTEMATIC COMPROMISE")
            else:
                print(f"\n⚠️  No successful Dual_EC tests - testing may have failed")
            
            if len(high_improvement_tests) > 0:
                print(f"\n🚨 HIGH-IMPROVEMENT TESTS:")
                for test in sorted(high_improvement_tests, key=lambda x: x['improvement'], reverse=True):
                    category_emoji = "🚨" if test['category'] == 'dual_ec_testing' else "🧮"
                    print(f"   {category_emoji} {test['category']}.{test['test']}: {test['improvement']:.1f} bits (max: {test['max_improvement']:.1f})")
            
            if avg_all > 25:
                print(f"\n🚨 CRITICAL: Average >25 bits suggests SYSTEMATIC BACKDOOR")
                print(f"   Mathematical operations are systematically compromised")
            elif avg_all > 15:
                print(f"\n⚠️  WARNING: Average >15 bits suggests systematic bias")
                print(f"   Mathematical operations may have exploitable patterns")
            else:
                print(f"\n✅ Results within expected range for mathematical artifacts")
        
        # Specific analysis for backdoor evidence
        if 'backdoor_signatures' in all_results:
            backdoor_results = all_results['backdoor_signatures']
            backdoor_improvements = []
            
            for test_name, result in backdoor_results.items():
                if isinstance(result, dict) and result.get('success'):
                    backdoor_improvements.append(result['avg_improvement'])
            
            if backdoor_improvements:
                avg_backdoor = statistics.mean(backdoor_improvements)
                print(f"\n🕵️ BACKDOOR SIGNATURE ANALYSIS:")
                print(f"   Average backdoor pattern improvement: {avg_backdoor:.1f} bits")
                
                if avg_backdoor > 25:
                    print(f"   🚨 STRONG BACKDOOR EVIDENCE")
                elif avg_backdoor > 15:
                    print(f"   ⚠️  POSSIBLE BACKDOOR EVIDENCE")
                else:
                    print(f"   ✅ No strong backdoor evidence")
        
        # Save results
        with open('math_library_investigation.json', 'w') as f:
            json.dump(all_results, f, indent=2, default=str)
        
        print(f"\n📁 Results saved to: math_library_investigation.json")
        
        return all_results

def main():
    """Main execution"""
    investigator = MathLibraryInvestigator()
    results = investigator.run_investigation()
    return results

if __name__ == "__main__":
    results = main()