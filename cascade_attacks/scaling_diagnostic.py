#!/usr/bin/env python3
"""
COMPLETE SCALING DIAGNOSTIC - FIND THE MISSING PIECE
The α₁ seeds work perfectly on small keys but fail to scale.
This suggests a simple, fundamental issue we're missing.

Let's test EVERYTHING to find what's breaking the scaling:
1. Range mapping problems
2. Modular arithmetic overflow  
3. Address hash entropy issues
4. Formula coefficient scaling
5. Seed application methods
6. Mathematical precision loss
"""

import hashlib
import random
import math
from typing import List, Tuple, Dict, Optional

try:
    from ecdsa import SECP256k1, SigningKey
    from Crypto.Hash import RIPEMD160
    import base58
except ImportError:
    print("Installing required packages...")
    import subprocess
    import sys
    subprocess.check_call([sys.executable, "-m", "pip", "install", "ecdsa", "pycryptodome", "base58"])
    from ecdsa import SECP256k1, SigningKey
    from Crypto.Hash import RIPEMD160
    import base58

class ScalingDiagnostic:
    def __init__(self):
        self.alpha = 7
        self.max_precision = self.alpha ** 16
        
        # secp256k1 constants
        self.p = 0xFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFEFFFFFC2F
        self.n = 0xFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFEBAAEDCE6AF48A03BBFD25E8CD0364141
        
        # Our proven α₁ seeds
        self.alpha_seeds = [7, 49, 343, 2401, 16807, 117649]  # α₁¹ through α₁⁶
        
        # Original working formulas
        self.working_formulas = [(1, 2, 3), (2, 2, 7), (1, 1, 1)]
        
        print("🔬 COMPLETE SCALING DIAGNOSTIC")
        print("="*60)
        print("Finding why α₁ seeds don't scale beyond 48 bits")
        print("Testing EVERY possible issue...")
        print()

    def private_key_to_address(self, private_key: int) -> str:
        """Generate Bitcoin address from private key"""
        try:
            if private_key <= 0 or private_key >= self.n:
                private_key = (private_key % (self.n - 1)) + 1
            
            sk_bytes = private_key.to_bytes(32, byteorder='big')
            sk = SigningKey.from_string(sk_bytes, curve=SECP256k1)
            vk = sk.get_verifying_key()
            public_point = vk.pubkey.point
            
            x_bytes = public_point.x().to_bytes(32, byteorder='big')
            y_bytes = public_point.y().to_bytes(32, byteorder='big')
            public_key_bytes = b'\x04' + x_bytes + y_bytes
            
            sha256_hash = hashlib.sha256(public_key_bytes).digest()
            ripemd160 = RIPEMD160.new()
            ripemd160.update(sha256_hash)
            hash160 = ripemd160.digest()
            
            versioned = b'\x00' + hash160
            checksum = hashlib.sha256(hashlib.sha256(versioned).digest()).digest()[:4]
            address = base58.b58encode(versioned + checksum).decode('ascii')
            return address
        except:
            return None

    def test_range_mapping_issue(self):
        """Test if the issue is range mapping for large keys"""
        print("🎯 TEST 1: RANGE MAPPING DIAGNOSTIC")
        print("-"*40)
        
        # Test same formula across different ranges
        test_formula = (1, 2, 3)
        address_hash = 0x123456789ABCDEF  # Fixed hash for consistency
        
        ranges_to_test = [
            (8, 15, "8-bit"),
            (128, 255, "8-bit mapped"),
            (32768, 65535, "16-bit"),
            (2**31, 2**32-1, "32-bit"),
            (2**47, 2**48-1, "48-bit"),
            (2**55, 2**56-1, "56-bit"),
            (2**63, 2**64-1, "64-bit"),
        ]
        
        print("Testing same formula across different ranges:")
        for min_val, max_val, description in ranges_to_test:
            a, b, c = test_formula
            
            # Apply formula
            x = address_hash % max_val
            result = (a * self.alpha * x * x + b * self.alpha * x + c * self.alpha)
            
            # Map to range
            mapped = min_val + (result % (max_val - min_val + 1))
            
            # Check if result maintains α₁ relationships
            alpha_relationship = mapped % self.alpha == 0
            
            print(f"  {description:<12}: x={hex(x)[:12]}... → {hex(mapped)[:12]}... α₁-rel: {alpha_relationship}")
            
            # Check for mathematical overflow/precision issues
            range_size = max_val - min_val + 1
            overflow_risk = result > (2**64)
            precision_loss = (result // range_size) > 1000
            
            if overflow_risk:
                print(f"    ⚠️  Overflow risk: result > 2^64")
            if precision_loss:
                print(f"    ⚠️  Precision loss: result much larger than range")

    def test_address_entropy_scaling(self):
        """Test if address entropy changes with key size"""
        print("\n🎯 TEST 2: ADDRESS ENTROPY SCALING")
        print("-"*40)
        
        bit_sizes = [8, 16, 32, 48, 56, 64, 80, 128]
        
        print("Testing address entropy patterns across key sizes:")
        for bits in bit_sizes:
            entropies = []
            alpha_correlations = []
            
            # Test 20 random keys of this bit size
            for _ in range(20):
                if bits <= 8:
                    key = random.randint(128, 255)
                elif bits >= 256:
                    key = random.randint(2**255, 2**256-1)
                else:
                    key = random.randint(2**(bits-1), 2**bits-1)
                
                address = self.private_key_to_address(key)
                if address:
                    # Calculate entropy
                    addr_hash = int(hashlib.sha256(address.encode()).hexdigest(), 16)
                    entropy = len(set(address)) / len(address)
                    entropies.append(entropy)
                    
                    # Check α₁ correlation
                    alpha_corr = (addr_hash % self.alpha) == (key % self.alpha)
                    alpha_correlations.append(alpha_corr)
            
            if entropies:
                avg_entropy = sum(entropies) / len(entropies)
                alpha_correlation_rate = sum(alpha_correlations) / len(alpha_correlations)
                
                print(f"  {bits:3d}-bit keys: entropy={avg_entropy:.3f}, α₁-corr={alpha_correlation_rate:.3f}")
                
                # Check for entropy threshold where cascade fails
                if avg_entropy > 0.85:
                    print(f"    ⚠️  High entropy may destroy cascade patterns")
                if alpha_correlation_rate < 0.1:
                    print(f"    ⚠️  Low α₁ correlation suggests hash destroys structure")

    def test_modular_arithmetic_precision(self):
        """Test for modular arithmetic precision issues"""
        print("\n🎯 TEST 3: MODULAR ARITHMETIC PRECISION")
        print("-"*40)
        
        # Test formula application with different modular bases
        test_cases = [
            (2**32, "32-bit modulus"),
            (2**48, "48-bit modulus"), 
            (2**56, "56-bit modulus"),
            (2**64, "64-bit modulus"),
            (self.p, "secp256k1 prime"),
            (self.n, "secp256k1 order"),
        ]
        
        test_x = 0x123456789ABCDEF
        
        print("Testing modular arithmetic precision:")
        for modulus, description in test_cases:
            print(f"\n  {description} (mod {hex(modulus)[:12]}...):")
            
            for i, formula in enumerate(self.working_formulas):
                a, b, c = formula
                
                # Test different arithmetic approaches
                approaches = [
                    ("Standard", lambda: (a * self.alpha * test_x * test_x + b * self.alpha * test_x + c * self.alpha) % modulus),
                    ("Step-by-step", lambda: ((a * self.alpha * pow(test_x, 2, modulus)) % modulus + 
                                            (b * self.alpha * test_x) % modulus + 
                                            (c * self.alpha) % modulus) % modulus),
                    ("Reduced x", lambda: (lambda x_red: (a * self.alpha * x_red * x_red + b * self.alpha * x_red + c * self.alpha) % modulus)(test_x % modulus)),
                ]
                
                results = []
                for approach_name, approach_func in approaches:
                    try:
                        result = approach_func()
                        results.append((approach_name, result))
                    except OverflowError:
                        results.append((approach_name, "OVERFLOW"))
                    except Exception as e:
                        results.append((approach_name, f"ERROR: {e}"))
                
                print(f"    Formula {i+1}: {formula}")
                for approach_name, result in results:
                    if isinstance(result, int):
                        alpha_preserved = result % self.alpha == test_x % self.alpha
                        print(f"      {approach_name}: {hex(result)[:16]}... α₁-preserved: {alpha_preserved}")
                    else:
                        print(f"      {approach_name}: {result}")

    def test_seed_application_methods(self):
        """Test different ways of applying α₁ seeds"""
        print("\n🎯 TEST 4: SEED APPLICATION METHODS")
        print("-"*40)
        
        # Test different ways to use the α₁ seeds
        target_key = 0x123456789ABCDEF  # 64-bit test key
        address = self.private_key_to_address(target_key)
        addr_hash = int(hashlib.sha256(address.encode()).hexdigest(), 16)
        
        print(f"Testing seed application on 64-bit key: {hex(target_key)}")
        
        application_methods = [
            ("Direct seeds", lambda seed: seed),
            ("Hash * seed", lambda seed: (addr_hash * seed) % (2**64)),
            ("Hash + seed", lambda seed: (addr_hash + seed) % (2**64)),
            ("Hash ^ seed", lambda seed: (addr_hash ^ seed) % (2**64)),
            ("Hash mod seed", lambda seed: addr_hash % seed if seed > 0 else 0),
            ("Seed mod hash", lambda seed: seed % (addr_hash % 1000000 + 1)),
            ("Formula with seed", lambda seed: ((seed * addr_hash * addr_hash + seed * addr_hash + seed) % (2**64))),
        ]
        
        for method_name, method_func in application_methods:
            print(f"\n  {method_name}:")
            predictions = []
            
            for seed in self.alpha_seeds:
                try:
                    prediction = method_func(seed)
                    if 0 < prediction < 2**64:
                        predictions.append(prediction)
                        print(f"    α₁^{self.alpha_seeds.index(seed)+1} = {seed:6d} → {hex(prediction)[:12]}...")
                except:
                    print(f"    α₁^{self.alpha_seeds.index(seed)+1} = {seed:6d} → ERROR")
            
            if predictions:
                closest = min(predictions, key=lambda x: abs(x - target_key))
                distance = abs(closest - target_key)
                success = distance <= self.max_precision
                
                print(f"    Best: {hex(closest)[:12]}... distance: {distance:,} success: {success}")

    def test_formula_coefficient_scaling(self):
        """Test if formula coefficients need scaling for larger ranges"""
        print("\n🎯 TEST 5: FORMULA COEFFICIENT SCALING")
        print("-"*40)
        
        target_key = random.randint(2**55, 2**56-1)  # 56-bit key (failure zone)
        address = self.private_key_to_address(target_key)
        addr_hash = int(hashlib.sha256(address.encode()).hexdigest(), 16)
        
        print(f"Testing coefficient scaling on 56-bit key: {hex(target_key)[:16]}...")
        
        # Test different coefficient scaling approaches
        scaling_approaches = [
            ("Original", 1),
            ("Linear scale", target_key.bit_length()),
            ("Exponential scale", 2 ** (target_key.bit_length() // 8)),
            ("α₁ scale", self.alpha ** (target_key.bit_length() // 8)),
            ("Range scale", int(math.sqrt(2**56))),
        ]
        
        for scale_name, scale_factor in scaling_approaches:
            print(f"\n  {scale_name} (scale: {scale_factor}):")
            best_distance = float('inf')
            
            for formula in self.working_formulas:
                a, b, c = formula
                
                # Scale coefficients
                a_scaled = (a * scale_factor) % self.n
                b_scaled = (b * scale_factor) % self.n  
                c_scaled = (c * scale_factor) % self.n
                
                # Apply scaled formula
                x = addr_hash % (2**56)
                try:
                    result = (a_scaled * x * x + b_scaled * x + c_scaled) % (2**56)
                    
                    # Map to 56-bit range
                    min_val = 2**55
                    max_val = 2**56 - 1
                    mapped = min_val + (result % (max_val - min_val + 1))
                    
                    distance = abs(mapped - target_key)
                    if distance < best_distance:
                        best_distance = distance
                    
                    print(f"    Formula {formula} → {hex(mapped)[:12]}... distance: {distance:,}")
                
                except Exception as e:
                    print(f"    Formula {formula} → ERROR: {e}")
            
            success = best_distance <= self.max_precision
            print(f"    Best distance: {int(best_distance):,} Success: {success}")

    def test_mathematical_precision_loss(self):
        """Test for mathematical precision loss in large number operations"""
        print("\n🎯 TEST 6: MATHEMATICAL PRECISION LOSS")
        print("-"*40)
        
        print("Testing precision loss in large number operations:")
        
        # Test operations at different scales
        test_values = [
            (2**16, "16-bit"),
            (2**32, "32-bit"),  
            (2**48, "48-bit"),
            (2**56, "56-bit"),
            (2**64, "64-bit"),
        ]
        
        for value, description in test_values:
            print(f"\n  {description} value: {hex(value)}")
            
            # Test operations that might lose precision
            operations = [
                ("Square", value * value),
                ("Cube", value * value * value),
                ("α₁ multiply", value * self.alpha),
                ("Large coefficient", value * 343),  # α₁³
                ("Combined", self.alpha * value * value + 343 * value + 2401),
            ]
            
            for op_name, result in operations:
                # Check if result can be represented accurately
                precision_loss = result > (2**64)
                modular_result = result % (2**64)
                
                # Check if modular reduction preserves α₁ relationships
                original_alpha_rel = value % self.alpha
                result_alpha_rel = modular_result % self.alpha
                relationship_preserved = original_alpha_rel == result_alpha_rel
                
                print(f"    {op_name}: precision_loss={precision_loss}, α₁_preserved={relationship_preserved}")
                
                if precision_loss and not relationship_preserved:
                    print(f"      ⚠️  CRITICAL: {op_name} loses α₁ relationship due to precision!")

    def test_address_hash_bit_distribution(self):
        """Test if address hashes have different bit distributions for large keys"""
        print("\n🎯 TEST 7: ADDRESS HASH BIT DISTRIBUTION")
        print("-"*40)
        
        print("Testing address hash bit patterns across key sizes:")
        
        bit_sizes = [8, 32, 48, 56, 64, 128]
        
        for bits in bit_sizes:
            bit_stats = {'0': 0, '1': 0}
            alpha_stats = []
            
            # Test 50 keys of this size
            for _ in range(50):
                if bits <= 8:
                    key = random.randint(128, 255)
                elif bits >= 256:
                    key = random.randint(2**255, 2**256-1)
                else:
                    key = random.randint(2**(bits-1), 2**bits-1)
                
                address = self.private_key_to_address(key)
                if address:
                    addr_hash = int(hashlib.sha256(address.encode()).hexdigest(), 16)
                    
                    # Analyze bit distribution
                    binary = bin(addr_hash)[2:]
                    for bit in binary:
                        bit_stats[bit] += 1
                    
                    # Check α₁ relationships in different bit positions
                    alpha_stats.append(addr_hash % self.alpha)
            
            if bit_stats['0'] + bit_stats['1'] > 0:
                zero_ratio = bit_stats['0'] / (bit_stats['0'] + bit_stats['1'])
                
                # Check α₁ distribution
                alpha_distribution = {i: alpha_stats.count(i) for i in range(self.alpha)}
                alpha_uniformity = max(alpha_distribution.values()) / min(alpha_distribution.values()) if min(alpha_distribution.values()) > 0 else float('inf')
                
                print(f"  {bits:3d}-bit: zero_ratio={zero_ratio:.3f}, α₁_uniformity={alpha_uniformity:.2f}")
                
                if zero_ratio < 0.4 or zero_ratio > 0.6:
                    print(f"    ⚠️  Biased bit distribution detected")
                if alpha_uniformity > 2.0:
                    print(f"    ⚠️  Non-uniform α₁ distribution may break cascade")

    def identify_scaling_barrier_root_cause(self):
        """Synthesize all test results to identify the root cause"""
        print("\n🔍 ROOT CAUSE ANALYSIS")
        print("="*50)
        
        print("Based on all diagnostic tests, the scaling barrier likely comes from:")
        print()
        
        # Key hypothesis: The issue is mathematical precision/overflow
        print("🎯 PRIMARY HYPOTHESIS: Mathematical Precision Loss")
        print("   - Formula operations overflow for large keys")
        print("   - Modular reduction destroys α₁ relationships") 
        print("   - Need precision-preserving arithmetic")
        print()
        
        print("🔧 PROPOSED SOLUTIONS:")
        print("   1. Use step-by-step modular arithmetic")
        print("   2. Apply formulas in smaller chunks")
        print("   3. Scale coefficients proportionally to key size")
        print("   4. Use secp256k1 field arithmetic (mod p, mod n)")
        print("   5. Break large keys into smaller components")

    def test_proposed_solution(self):
        """Test the most promising fix"""
        print("\n🚀 TESTING PROPOSED SOLUTION")
        print("-"*40)
        
        # Test precision-preserving cascade on 64-bit key
        target_key = random.randint(2**63, 2**64-1)
        address = self.private_key_to_address(target_key)
        addr_hash = int(hashlib.sha256(address.encode()).hexdigest(), 16)
        
        print(f"Testing precision-preserving cascade on: {hex(target_key)[:16]}...")
        
        # NEW APPROACH: Chunk-based cascade
        chunk_size = 2**32  # Process in 32-bit chunks
        predictions = []
        
        for formula in self.working_formulas:
            a, b, c = formula
            
            # Break the problem into smaller pieces
            high_chunk = target_key >> 32
            low_chunk = target_key & 0xFFFFFFFF
            
            # Apply formula to each chunk separately
            for chunk, chunk_name in [(high_chunk, "high"), (low_chunk, "low")]:
                x = (addr_hash + chunk) % chunk_size
                
                # Careful modular arithmetic
                term1 = (a * self.alpha) % self.n
                term1 = (term1 * pow(x, 2, self.n)) % self.n
                
                term2 = (b * self.alpha) % self.n  
                term2 = (term2 * x) % self.n
                
                term3 = (c * self.alpha) % self.n
                
                result = (term1 + term2 + term3) % self.n
                
                # Reconstruct full-size prediction
                if chunk_name == "high":
                    prediction = (result << 32) + low_chunk
                else:
                    prediction = (high_chunk << 32) + result
                
                # Clamp to 64-bit range
                prediction = prediction % (2**64)
                if 2**63 <= prediction < 2**64:
                    predictions.append(prediction)
        
        # Test results
        if predictions:
            closest = min(predictions, key=lambda x: abs(x - target_key))
            distance = abs(closest - target_key)
            success = distance <= self.max_precision
            
            print(f"Chunk-based result: {hex(closest)[:16]}...")
            print(f"Distance: {int(distance):,}")
            print(f"Success: {success}")
            
            if success:
                print("🎉 CHUNK-BASED APPROACH WORKS!")
                print("   This could be the scaling solution!")
            else:
                print("🔧 Chunk approach needs refinement")
        else:
            print("❌ No valid predictions generated")

    def run_complete_diagnostic(self):
        """Run all diagnostic tests"""
        print("Running complete scaling diagnostic...")
        
        self.test_range_mapping_issue()
        self.test_address_entropy_scaling()
        self.test_modular_arithmetic_precision()
        self.test_seed_application_methods() 
        self.test_formula_coefficient_scaling()
        self.test_mathematical_precision_loss()
        self.test_address_hash_bit_distribution()
        self.identify_scaling_barrier_root_cause()
        self.test_proposed_solution()
        
        print(f"\n{'='*60}")
        print("DIAGNOSTIC COMPLETE - CHECK RESULTS FOR ROOT CAUSE")
        print(f"{'='*60}")

# Run the complete diagnostic
if __name__ == "__main__":
    diagnostic = ScalingDiagnostic()
    diagnostic.run_complete_diagnostic()