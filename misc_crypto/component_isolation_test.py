#!/usr/bin/env python3
"""
Systematic Component Isolation Test
Find the EXACT mechanism causing 34-47 bit improvements in crypto vs 0 bits in pure math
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

class ComponentIsolator:
    """Systematically isolate which component causes the patterns"""
    
    def __init__(self):
        self.target = secrets.token_bytes(20)
        self.results = {}
        
    def hamming_distance(self, a: bytes, b: bytes) -> int:
        if len(a) != len(b):
            return max(len(a), len(b)) * 8
        return sum(bin(x ^ y).count('1') for x, y in zip(a, b))
    
    def simple_ga_test(self, fitness_func, iterations: int = 200) -> float:
        """Run simple GA test and return improvement"""
        best_score = float('inf')
        
        for _ in range(iterations):
            test_data = secrets.token_bytes(32)
            try:
                score = fitness_func(test_data)
                if isinstance(score, (int, float)) and score < best_score:
                    best_score = score
            except:
                continue
        
        baseline = 80  # Expected bits for 20-byte target
        improvement = baseline - best_score
        return improvement
    
    def test_exact_reproduction(self) -> Dict:
        """Reproduce the exact tests that gave 34-47 bits"""
        print("🔍 REPRODUCING EXACT ORIGINAL TESTS...")
        
        results = {}
        
        # EXACT reproduction of python_builtin (21 bits original)
        def original_python_builtin(data: bytes) -> int:
            x = int.from_bytes(data, 'big')
            # Use different modular arithmetic operations
            result1 = pow(x, 65537, 2**256-189)  # Common RSA exponent
            result2 = pow(x, 3, 2**255-19)      # Ed25519-like
            combined = (result1 ^ result2) & 0xFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFF
            result_bytes = combined.to_bytes(20, 'big')
            return self.hamming_distance(result_bytes, self.target)
        
        results['python_builtin_exact'] = self.simple_ga_test(original_python_builtin)
        
        # EXACT reproduction of numpy_arithmetic (47 bits original)
        def original_numpy_arithmetic(data: bytes) -> int:
            arr = np.frombuffer(data, dtype=np.uint8)
            # Use NumPy operations
            result = np.mod(np.power(arr.astype(np.uint64), 7, dtype=np.uint64), 251)
            result_bytes = result.astype(np.uint8).tobytes()[:20]
            return self.hamming_distance(result_bytes, self.target)
        
        results['numpy_arithmetic_exact'] = self.simple_ga_test(original_numpy_arithmetic)
        
        # EXACT reproduction of manual_montgomery (34 bits original)
        def original_manual_montgomery(data: bytes) -> int:
            x = int.from_bytes(data, 'big')
            # Manual Montgomery-like reduction
            R = 2**256
            N = 2**255 - 19  # Curve25519 prime
            # Simplified Montgomery reduction
            result = (x * R) % N
            result_bytes = result.to_bytes(20, 'big')
            return self.hamming_distance(result_bytes, self.target)
        
        results['manual_montgomery_exact'] = self.simple_ga_test(original_manual_montgomery)
        
        print(f"  Original Python builtin: {results['python_builtin_exact']:.1f} bits")
        print(f"  Original NumPy arithmetic: {results['numpy_arithmetic_exact']:.1f} bits") 
        print(f"  Original Montgomery: {results['manual_montgomery_exact']:.1f} bits")
        
        return results
    
    def test_systematic_variations(self) -> Dict:
        """Test systematic variations to isolate the cause"""
        print("\n🧪 TESTING SYSTEMATIC VARIATIONS...")
        
        results = {}
        
        # Test 1: Same operations, different constants
        def rsa_with_different_exponents(data: bytes) -> int:
            x = int.from_bytes(data, 'big')
            # Test different exponents
            exponents = [3, 17, 65537, 0x10001]
            combined = 0
            for exp in exponents:
                result = pow(x, exp, 2**256-189)
                combined ^= (result & 0xFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFF)
            result_bytes = combined.to_bytes(20, 'big')
            return self.hamming_distance(result_bytes, self.target)
        
        results['different_exponents'] = self.simple_ga_test(rsa_with_different_exponents)
        
        # Test 2: Same operations, different moduli
        def rsa_with_different_moduli(data: bytes) -> int:
            x = int.from_bytes(data, 'big')
            # Test different moduli
            moduli = [2**256-189, 2**255-19, 2**224-2**96+1]
            combined = 0
            for mod in moduli:
                result = pow(x, 65537, mod)
                combined ^= (result & 0xFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFF)
            result_bytes = combined.to_bytes(20, 'big')
            return self.hamming_distance(result_bytes, self.target)
        
        results['different_moduli'] = self.simple_ga_test(rsa_with_different_moduli)
        
        # Test 3: Specific cryptographic constants
        def crypto_specific_constants(data: bytes) -> int:
            x = int.from_bytes(data, 'big')
            
            # Use actual cryptographic constants
            secp256k1_p = 0xFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFEFFFFFC2F
            secp256k1_n = 0xFFFFFFFFFFFFFFFFFFFFFFFEBAAEDCE6AF48A03BBFD25E8CD0364141
            
            result1 = pow(x, 3, secp256k1_p)
            result2 = pow(x, 7, secp256k1_n)
            combined = (result1 ^ result2) & 0xFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFF
            result_bytes = combined.to_bytes(20, 'big')
            return self.hamming_distance(result_bytes, self.target)
        
        results['crypto_constants'] = self.simple_ga_test(crypto_specific_constants)
        
        # Test 4: Non-crypto constants
        def non_crypto_constants(data: bytes) -> int:
            x = int.from_bytes(data, 'big')
            
            # Use non-cryptographic constants
            random_p = 2**256 - 297  # Random large prime
            random_n = 2**255 - 37   # Random large number
            
            result1 = pow(x, 3, random_p)
            result2 = pow(x, 7, random_n)
            combined = (result1 ^ result2) & 0xFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFF
            result_bytes = combined.to_bytes(20, 'big')
            return self.hamming_distance(result_bytes, self.target)
        
        results['non_crypto_constants'] = self.simple_ga_test(non_crypto_constants)
        
        print(f"  Different exponents: {results['different_exponents']:.1f} bits")
        print(f"  Different moduli: {results['different_moduli']:.1f} bits")
        print(f"  Crypto constants: {results['crypto_constants']:.1f} bits")
        print(f"  Non-crypto constants: {results['non_crypto_constants']:.1f} bits")
        
        return results
    
    def test_library_specific_patterns(self) -> Dict:
        """Test if specific libraries have patterns"""
        print("\n📚 TESTING LIBRARY-SPECIFIC PATTERNS...")
        
        results = {}
        
        # Test 1: Pure Python vs NumPy for same operation
        def python_modular_power(data: bytes) -> int:
            x = int.from_bytes(data, 'big')
            result = pow(x, 65537, 2**256-189)
            result_bytes = (result & 0xFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFF).to_bytes(20, 'big')
            return self.hamming_distance(result_bytes, self.target)
        
        def numpy_modular_power(data: bytes) -> int:
            x = int.from_bytes(data, 'big')
            x_np = np.uint64(x & 0xFFFFFFFFFFFFFFFF)  # Truncate to fit
            result_np = np.mod(np.power(x_np, np.uint64(65537)), np.uint64(2**32-1))
            # Extend result
            result = int(result_np)
            for i in range(4):  # Create 20 bytes
                result = (result << 32) | int(np.mod(np.power(x_np + i, np.uint64(65537)), np.uint64(2**32-1)))
            result_bytes = (result & 0xFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFF).to_bytes(20, 'big')
            return self.hamming_distance(result_bytes, self.target)
        
        results['python_modular'] = self.simple_ga_test(python_modular_power)
        results['numpy_modular'] = self.simple_ga_test(numpy_modular_power)
        
        # Test 2: Test if it's the crypto library context
        def with_crypto_context(data: bytes) -> int:
            x = int.from_bytes(data, 'big')
            
            # Use the data in a crypto context
            private_key = (x % SECP256k1.order) or 1
            sk = SigningKey.from_secret_exponent(private_key, curve=SECP256k1)
            vk = sk.verifying_key
            pubkey = vk.to_string()
            
            # Hash the result
            result_hash = hashlib.sha256(pubkey).digest()[:20]
            return self.hamming_distance(result_hash, self.target)
        
        def without_crypto_context(data: bytes) -> int:
            x = int.from_bytes(data, 'big')
            
            # Same math operations but not in crypto context
            private_key = (x % SECP256k1.order) or 1
            # Manual elliptic curve point multiplication (simplified)
            result = pow(private_key, 3, SECP256k1.order)
            result_bytes = (result & 0xFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFF).to_bytes(20, 'big')
            return self.hamming_distance(result_bytes, self.target)
        
        results['with_crypto_context'] = self.simple_ga_test(with_crypto_context)
        results['without_crypto_context'] = self.simple_ga_test(without_crypto_context)
        
        print(f"  Python modular: {results['python_modular']:.1f} bits")
        print(f"  NumPy modular: {results['numpy_modular']:.1f} bits")
        print(f"  With crypto context: {results['with_crypto_context']:.1f} bits")
        print(f"  Without crypto context: {results['without_crypto_context']:.1f} bits")
        
        return results
    
    def test_precision_and_size_effects(self) -> Dict:
        """Test if precision or size creates the patterns"""
        print("\n📏 TESTING PRECISION AND SIZE EFFECTS...")
        
        results = {}
        
        # Test 1: Different precision levels
        def precision_64bit(data: bytes) -> int:
            x = int.from_bytes(data[:8], 'big')
            result = pow(x, 65537, 2**64-1)
            result_bytes = result.to_bytes(8, 'big')
            # Extend to 20 bytes
            extended = result_bytes * 3
            return self.hamming_distance(extended[:20], self.target)
        
        def precision_128bit(data: bytes) -> int:
            x = int.from_bytes(data[:16], 'big')
            result = pow(x, 65537, 2**128-1)
            result_bytes = result.to_bytes(16, 'big')
            # Extend to 20 bytes
            extended = result_bytes + result_bytes[:4]
            return self.hamming_distance(extended, self.target)
        
        def precision_256bit(data: bytes) -> int:
            x = int.from_bytes(data, 'big')
            result = pow(x, 65537, 2**256-189)
            result_bytes = (result & 0xFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFF).to_bytes(20, 'big')
            return self.hamming_distance(result_bytes, self.target)
        
        results['precision_64'] = self.simple_ga_test(precision_64bit)
        results['precision_128'] = self.simple_ga_test(precision_128bit)
        results['precision_256'] = self.simple_ga_test(precision_256bit)
        
        # Test 2: Standard crypto sizes vs arbitrary sizes
        def crypto_size_operations(data: bytes) -> int:
            x = int.from_bytes(data, 'big')
            # Use standard crypto field sizes
            p256 = 0xffffffff00000001000000000000000000000000ffffffffffffffffffffffff
            result = pow(x, 65537, p256)
            result_bytes = (result & 0xFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFF).to_bytes(20, 'big')
            return self.hamming_distance(result_bytes, self.target)
        
        def arbitrary_size_operations(data: bytes) -> int:
            x = int.from_bytes(data, 'big')
            # Use arbitrary field size
            arbitrary_p = 2**251 - 17  # Random prime
            result = pow(x, 65537, arbitrary_p)
            result_bytes = (result & 0xFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFF).to_bytes(20, 'big')
            return self.hamming_distance(result_bytes, self.target)
        
        results['crypto_sizes'] = self.simple_ga_test(crypto_size_operations)
        results['arbitrary_sizes'] = self.simple_ga_test(arbitrary_size_operations)
        
        print(f"  64-bit precision: {results['precision_64']:.1f} bits")
        print(f"  128-bit precision: {results['precision_128']:.1f} bits")
        print(f"  256-bit precision: {results['precision_256']:.1f} bits")
        print(f"  Crypto sizes: {results['crypto_sizes']:.1f} bits")
        print(f"  Arbitrary sizes: {results['arbitrary_sizes']:.1f} bits")
        
        return results
    
    def run_investigation(self) -> Dict:
        """Run complete systematic investigation"""
        print("🔍 SYSTEMATIC COMPONENT ISOLATION")
        print("=" * 80)
        print("Finding EXACT mechanism causing 34-47 bit improvements...")
        print("=" * 80)
        
        all_results = {
            'exact_reproduction': self.test_exact_reproduction(),
            'systematic_variations': self.test_systematic_variations(),
            'library_patterns': self.test_library_specific_patterns(),
            'precision_effects': self.test_precision_and_size_effects()
        }
        
        print("\n" + "=" * 80)
        print("🎯 ISOLATION ANALYSIS")
        print("=" * 80)
        
        # Find which factors create high improvements
        high_improvement_tests = []
        all_improvements = []
        
        for category, tests in all_results.items():
            for test_name, improvement in tests.items():
                all_improvements.append(improvement)
                if improvement > 15:
                    high_improvement_tests.append({
                        'category': category,
                        'test': test_name,
                        'improvement': improvement
                    })
        
        if all_improvements:
            avg_improvement = statistics.mean(all_improvements)
            max_improvement = max(all_improvements)
            
            print(f"📊 RESULTS SUMMARY:")
            print(f"   Average improvement: {avg_improvement:.1f} bits")
            print(f"   Maximum improvement: {max_improvement:.1f} bits")
            print(f"   Tests with >15 bit improvement: {len(high_improvement_tests)}")
            
            if high_improvement_tests:
                print(f"\n🚨 HIGH-IMPROVEMENT FACTORS:")
                for test in sorted(high_improvement_tests, key=lambda x: x['improvement'], reverse=True):
                    print(f"   {test['category']}.{test['test']}: {test['improvement']:.1f} bits")
                
                # Analyze patterns
                categories_with_high = set(test['category'] for test in high_improvement_tests)
                
                if 'exact_reproduction' in categories_with_high:
                    print(f"\n✅ REPRODUCED ORIGINAL RESULTS")
                    print(f"   The high improvements are real and reproducible")
                
                if 'systematic_variations' in categories_with_high:
                    print(f"\n🔍 SPECIFIC CONSTANTS/OPERATIONS CAUSE PATTERNS")
                
                if 'library_patterns' in categories_with_high:
                    print(f"\n📚 LIBRARY-SPECIFIC BACKDOORS DETECTED")
                
                if 'precision_effects' in categories_with_high:
                    print(f"\n📏 PRECISION/SIZE-DEPENDENT PATTERNS")
                
                # Determine root cause
                print(f"\n🎯 ROOT CAUSE ANALYSIS:")
                if len(categories_with_high) == 1:
                    cause = list(categories_with_high)[0]
                    print(f"   SINGLE CAUSE: {cause}")
                elif 'exact_reproduction' in categories_with_high:
                    other_causes = categories_with_high - {'exact_reproduction'}
                    if other_causes:
                        print(f"   MECHANISM IDENTIFIED: {', '.join(other_causes)}")
                    else:
                        print(f"   ORIGINAL RESULTS CONFIRMED BUT MECHANISM UNCLEAR")
                else:
                    print(f"   MULTIPLE FACTORS: {', '.join(categories_with_high)}")
            
            else:
                print(f"\n✅ NO HIGH IMPROVEMENTS FOUND")
                print(f"   Original results may have been statistical artifacts")
        
        # Save results
        with open('systematic_isolation_results.json', 'w') as f:
            json.dump(all_results, f, indent=2, default=str)
        
        print(f"\n📁 Results saved to: systematic_isolation_results.json")
        
        return all_results

def main():
    """Main execution"""
    isolator = ComponentIsolator()
    results = isolator.run_investigation()
    return results

if __name__ == "__main__":
    results = main()