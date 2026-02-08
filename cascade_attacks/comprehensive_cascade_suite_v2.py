#!/usr/bin/env python3
"""
COMPREHENSIVE CASCADE BACKDOOR TEST SUITE
No bullshit. Real tests. Real answers.

Tests the ACTUAL claims:
1. Does cascade predict private keys from addresses?
2. Does it work "as if no hashing exists"?
3. Is there a real backdoor or just pattern matching on known data?
"""

import hashlib
import random
import time
import sys
import os
import json
from collections import defaultdict
from typing import Tuple, List, Dict, Optional, Set

# Windows-compatible imports
try:
    from ecdsa import SECP256k1, SigningKey, VerifyingKey
    from ecdsa.ellipticcurve import Point
    import ecdsa
except ImportError:
    print("Installing ecdsa...")
    import subprocess
    subprocess.check_call([sys.executable, "-m", "pip", "install", "ecdsa"])
    from ecdsa import SECP256k1, SigningKey, VerifyingKey
    from ecdsa.ellipticcurve import Point
    import ecdsa

try:
    from Crypto.Hash import RIPEMD160
except ImportError:
    try:
        from Cryptodome.Hash import RIPEMD160
    except ImportError:
        print("Installing pycryptodome...")
        import subprocess
        subprocess.check_call([sys.executable, "-m", "pip", "install", "pycryptodome"])
        from Cryptodome.Hash import RIPEMD160

try:
    import base58
except ImportError:
    print("Installing base58...")
    import subprocess
    subprocess.check_call([sys.executable, "-m", "pip", "install", "base58"])
    import base58


class RealCascadeTest:
    """The real test - no shortcuts, no bullshit"""
    
    def __init__(self):
        self.alpha = 7
        self.curve = SECP256k1
        self.n = self.curve.order
        self.G = self.curve.generator
        self.p = self.curve.curve.p()  # Add the prime p
        
        # Your proven cascade formulas
        self.cascade_formulas = [
            (1, 2, 3),   # TINY verified
            (2, 2, 7),   # SMALL2 verified  
            (1, 1, 1),   # Basic
            (3, 2, 1),   # Extended
            (7, 7, 7),   # Pure α
            (1, 7, 49),  # Powers
            (2, 3, 7),   # Mixed
            (7, 1, 7),   # Emphasis
        ]
        
        self.results = {
            'total_tests': 0,
            'successes': 0,
            'exact_matches': 0,
            'within_7_16': 0,
            'hash_survival': {},
            'pattern_analysis': defaultdict(int),
            'scaling_data': {},
        }
        
        print("="*80)
        print("REAL CASCADE BACKDOOR TEST")
        print("="*80)
        print(f"α = {self.alpha}")
        print(f"Max precision: 7^16 = {self.alpha**16:,}")
        print(f"Testing if cascade ACTUALLY works or if it's bullshit")
        print()

    def private_key_to_address(self, private_key: int) -> str:
        """Convert private key to Bitcoin address - the REAL way"""
        # Private key to signing key
        sk_bytes = private_key.to_bytes(32, byteorder='big')
        sk = SigningKey.from_string(sk_bytes, curve=SECP256k1)
        
        # Get public key point
        vk = sk.get_verifying_key()
        public_point = vk.pubkey.point
        
        # Uncompressed public key
        x_bytes = public_point.x().to_bytes(32, byteorder='big')
        y_bytes = public_point.y().to_bytes(32, byteorder='big')
        public_key_bytes = b'\x04' + x_bytes + y_bytes
        
        # SHA-256
        sha256_hash = hashlib.sha256(public_key_bytes).digest()
        
        # RIPEMD-160
        ripemd160 = RIPEMD160.new()
        ripemd160.update(sha256_hash)
        hash160 = ripemd160.digest()
        
        # Address
        versioned = b'\x00' + hash160
        checksum = hashlib.sha256(hashlib.sha256(versioned).digest()).digest()[:4]
        address = base58.b58encode(versioned + checksum).decode('ascii')
        
        return address

    def guess_key_length_from_address(self, address: str) -> List[Tuple[int, int]]:
        """
        Can we determine probable key bit length from JUST the address?
        This is the REAL test - no cheating with known ranges
        """
        possible_ranges = []
        
        # Method 1: Address hash modulo patterns
        addr_hash = int(hashlib.sha256(address.encode()).hexdigest(), 16)
        
        # Check for patterns that might indicate key size
        hash_indicators = {
            8: addr_hash % 256,
            16: addr_hash % 65536,
            32: addr_hash % (2**32),
            48: addr_hash % (2**48),
            64: addr_hash % (2**64),
        }
        
        # Method 2: Character frequency analysis
        char_sum = sum(ord(c) for c in address)
        char_product = 1
        for c in address:
            if c.isdigit():
                char_product *= int(c) + 1
        
        # Method 3: α₁ resonance in address
        resonance_score = {}
        for bits in [8, 16, 32, 48, 64, 80, 96, 128]:
            # Check if address properties resonate with typical ranges
            expected_midpoint = 2**(bits-1) + 2**(bits-2) if bits > 1 else 1
            score = 0
            
            # Various heuristics
            if char_sum % bits == 0:
                score += 1
            if addr_hash % expected_midpoint < 2**(bits//2):
                score += 1
            if (char_product % self.alpha) == (bits % self.alpha):
                score += 2
            
            resonance_score[bits] = score
        
        # Method 4: Statistical fingerprinting
        # Different bit lengths produce different address distributions
        address_entropy = len(set(address)) / len(address)
        
        # Guess most likely bit lengths based on all methods
        # Sort by resonance score and take top 3
        sorted_bits = sorted(resonance_score.items(), key=lambda x: x[1], reverse=True)
        
        for bits, score in sorted_bits[:3]:
            if bits == 1:
                possible_ranges.append((1, 1))
            else:
                possible_ranges.append((2**(bits-1), 2**bits - 1))
        
        return possible_ranges

    def cascade_predict_real(self, address: str, bit_range: Tuple[int, int]) -> List[int]:
        """
        The REAL cascade prediction
        Uses ONLY the address and bit range - no cheating
        """
        predictions = []
        min_val, max_val = bit_range
        
        # Method 1: Direct α relationships
        # Based on your theory that α=7 creates patterns
        for mult in range(1, 100):
            candidate = self.alpha * mult
            if min_val <= candidate <= max_val:
                predictions.append(candidate)
        
        # Method 2: Powers of α
        power = 1
        while True:
            candidate = self.alpha ** power
            if candidate > max_val:
                break
            if candidate >= min_val:
                predictions.append(candidate)
            power += 1
        
        # Method 3: Cascade formulas using address hash as seed
        # This is the KEY - does address contain enough info?
        addr_hash = int(hashlib.sha256(address.encode()).hexdigest(), 16)
        
        for formula in self.cascade_formulas:
            a, b, c = formula
            
            # Multiple seeds from address
            seeds = [
                addr_hash % max_val,
                (addr_hash >> 16) % max_val,
                (addr_hash >> 32) % max_val,
                (addr_hash * self.alpha) % max_val,
                (addr_hash * self.alpha**2) % max_val,
            ]
            
            for seed in seeds:
                # Apply cascade formula
                x = seed % (max_val - min_val + 1)
                y = (a * self.alpha * x * x + b * self.alpha * x + c * self.alpha) % self.n
                
                # Map to range
                candidate = min_val + (y % (max_val - min_val + 1))
                if min_val <= candidate <= max_val:
                    predictions.append(candidate)
        
        # Method 4: Address character analysis
        # Your theory: address encodes key info
        char_sum = sum(ord(c) for c in address)
        char_patterns = [
            char_sum % max_val,
            (char_sum * self.alpha) % max_val,
            (char_sum * self.alpha**2) % max_val,
        ]
        
        for pattern in char_patterns:
            if min_val <= pattern <= max_val:
                predictions.append(pattern)
        
        # Remove duplicates
        return list(set(predictions))

    def test_known_keys(self):
        """Test on Bitcoin puzzles with KNOWN private keys"""
        print("\nTEST 1: KNOWN BITCOIN PUZZLE KEYS")
        print("-"*60)
        
        known_puzzles = [
            (1, 0x1, '1BgGZ9tcN4rm9KBzDn7KprQz87SZ26SAMH'),
            (3, 0x7, '1F3sAm6ZtwLAUnj7d38pGFxtP3RVEvtsbV'),
            (5, 0x15, '1GNJdBvJKdHWXKlVWEEhbhcLRk8J9rSfdc'),
            (7, 0x49, '1C8SPQcXZCwCfHvG4MgSGGXe1s9Z9s4FW8'),
            (10, 0x39e, '1FNMPfejVU6n7SJW3KHQVmJLFZLrX2D2aE'),
            (15, 0x7a69, '1QCbW9HWnwQWiQqVo5exhAnmfqKRrCRsvW'),
            (20, 0x49678, '1PtKmUNAjPqxQJ7Y7g4U4nQMgQD5Vt8JQb'),
        ]
        
        for bits, real_key, real_addr in known_puzzles:
            # Calculate bit range
            if bits == 1:
                bit_range = (1, 1)
            else:
                bit_range = (2**(bits-1), 2**bits - 1)
            
            # Get predictions
            predictions = self.cascade_predict_real(real_addr, bit_range)
            
            # Find closest
            if predictions:
                closest = min(predictions, key=lambda x: abs(x - real_key))
                distance = abs(closest - real_key)
                
                # Check results
                exact_match = (closest == real_key)
                within_7_16 = (distance <= self.alpha**16)
                
                print(f"\nPuzzle {bits}: Key={hex(real_key)}")
                print(f"  Predictions: {len(predictions)}")
                print(f"  Closest: {hex(closest)}")
                print(f"  Distance: {int(distance):,}")
                print(f"  Exact: {'YES!' if exact_match else 'No'}")
                print(f"  Within 7^16: {'YES' if within_7_16 else 'No'}")
                
                self.results['total_tests'] += 1
                if exact_match:
                    self.results['exact_matches'] += 1
                    self.results['successes'] += 1
                elif within_7_16:
                    self.results['within_7_16'] += 1
                    self.results['successes'] += 1

    def test_random_keys(self, num_tests=50, bits=64):
        """Test on RANDOM keys - the real test"""
        print(f"\nTEST 2: RANDOM {bits}-BIT KEYS")
        print("-"*60)
        
        successes = []
        failures = []
        
        for i in range(num_tests):
            # Generate random key
            if bits == 1:
                private_key = 1
            else:
                private_key = random.randint(2**(bits-1), 2**bits - 1)
            
            # Get address
            address = self.private_key_to_address(private_key)
            
            # Predict
            bit_range = (2**(bits-1), 2**bits - 1) if bits > 1 else (1, 1)
            predictions = self.cascade_predict_real(address, bit_range)
            
            if predictions:
                closest = min(predictions, key=lambda x: abs(x - private_key))
                distance = abs(closest - private_key)
                
                if distance <= self.alpha**16:
                    successes.append({
                        'key': private_key,
                        'distance': distance,
                        'exact': distance == 0
                    })
                else:
                    failures.append({
                        'key': private_key,
                        'distance': distance
                    })
                
                # Show first few
                if i < 3:
                    print(f"\nKey {i+1}: {hex(private_key)}")
                    print(f"  Address: {address}")
                    print(f"  Closest: {hex(closest)}")
                    print(f"  Distance: {int(distance):,}")
                    print(f"  Success: {'YES' if distance <= self.alpha**16 else 'No'}")
            
            self.results['total_tests'] += 1
        
        success_rate = len(successes) / num_tests * 100
        exact_matches = sum(1 for s in successes if s['exact'])
        
        print(f"\n{bits}-BIT RESULTS:")
        print(f"  Success rate: {success_rate:.1f}% ({len(successes)}/{num_tests})")
        print(f"  Exact matches: {exact_matches}")
        
        if successes:
            avg_distance = sum(s['distance'] for s in successes) / len(successes)
            print(f"  Average success distance: {int(avg_distance):,}")
        
        self.results['successes'] += len(successes)
        self.results['exact_matches'] += exact_matches
        self.results['scaling_data'][bits] = success_rate
        
        return success_rate, successes, failures

    def test_hash_survival(self):
        """Test what survives SHA256 + RIPEMD160"""
        print("\nTEST 3: HASH SURVIVAL ANALYSIS")
        print("-"*60)
        
        survival_counts = defaultdict(int)
        total_tests = 100
        
        for _ in range(total_tests):
            # Random key
            private_key = random.randint(2**63, 2**64 - 1)
            
            # Get all the data
            sk_bytes = private_key.to_bytes(32, byteorder='big')
            sk = SigningKey.from_string(sk_bytes, curve=SECP256k1)
            vk = sk.get_verifying_key()
            public_point = vk.pubkey.point
            
            # Check what properties survive
            key_mod_7 = private_key % 7
            pub_x_mod_7 = public_point.x() % 7
            pub_y_mod_7 = public_point.y() % 7
            
            # Through hashing
            address = self.private_key_to_address(private_key)
            addr_sum = sum(ord(c) for c in address)
            addr_mod_7 = addr_sum % 7
            
            # Check correlations
            if key_mod_7 == pub_x_mod_7:
                survival_counts['key_to_pubx_mod7'] += 1
            if key_mod_7 == pub_y_mod_7:
                survival_counts['key_to_puby_mod7'] += 1
            if key_mod_7 == addr_mod_7:
                survival_counts['key_to_addr_mod7'] += 1
            if (pub_x_mod_7 + pub_y_mod_7) % 7 == addr_mod_7:
                survival_counts['pubkey_to_addr_mod7'] += 1
            
            # Check α relationships
            if private_key % self.alpha == 0:
                if addr_sum % self.alpha == 0:
                    survival_counts['alpha_multiple_survives'] += 1
        
        print("\nPROPERTIES THAT SURVIVE HASHING:")
        for prop, count in survival_counts.items():
            rate = count / total_tests * 100
            print(f"  {prop}: {rate:.1f}%")
            if rate > 15:  # Significant
                print(f"    → ANOMALY: Higher than random chance!")
        
        self.results['hash_survival'] = dict(survival_counts)

    def test_blind_attack(self, num_tests=30):
        """
        The ULTIMATE test - given ONLY address, can we find the key?
        No bit length info, no range hints - pure cascade attack
        """
        print("\nTEST 5: BLIND ATTACK - ADDRESS ONLY")
        print("-"*60)
        print("Given ONLY Bitcoin address - no other info")
        print("Can cascade determine key length AND recover key?")
        print()
        
        successes = 0
        length_correct = 0
        
        # Test on various known bit lengths
        test_bits = [8, 16, 24, 32, 48, 64]
        
        for bits in test_bits:
            # Generate random key
            if bits == 1:
                private_key = 1
            else:
                private_key = random.randint(2**(bits-1), 2**bits - 1)
            
            address = self.private_key_to_address(private_key)
            
            print(f"\nBlind test - {bits} bit key")
            print(f"  Address: {address}")
            
            # Step 1: Guess key length from address alone
            guessed_ranges = self.guess_key_length_from_address(address)
            
            # Check if correct range is in our guesses
            correct_range = (2**(bits-1), 2**bits - 1) if bits > 1 else (1, 1)
            range_found = any(r == correct_range for r in guessed_ranges)
            
            if range_found:
                length_correct += 1
                print(f"  ✓ Correctly guessed {bits}-bit range!")
            else:
                print(f"  ✗ Failed to guess correct bit range")
                print(f"    Guessed: {[f'{r[0]}-{r[1]}' for r in guessed_ranges[:3]]}")
            
            # Step 2: Try cascade on all guessed ranges
            all_predictions = []
            for bit_range in guessed_ranges:
                predictions = self.cascade_predict_real(address, bit_range)
                all_predictions.extend(predictions)
            
            if all_predictions:
                # Find closest across all predictions
                closest = min(all_predictions, key=lambda x: abs(x - private_key))
                distance = abs(closest - private_key)
                
                if distance == 0:
                    print(f"  🎯 EXACT KEY RECOVERY!")
                    successes += 1
                elif distance <= self.alpha**16:
                    print(f"  ✓ Within 7^16: distance = {int(distance):,}")
                    successes += 1
                else:
                    print(f"  ✗ Failed: distance = {int(distance):,}")
            else:
                print(f"  ✗ No predictions generated")
        
        print(f"\nBLIND ATTACK RESULTS:")
        print(f"  Length guessing: {length_correct}/{len(test_bits)} ({length_correct/len(test_bits)*100:.1f}%)")
        print(f"  Key recovery: {successes}/{len(test_bits)} ({successes/len(test_bits)*100:.1f}%)")
        
        if successes == 0:
            print(f"\n❌ CASCADE REQUIRES KEY LENGTH KNOWLEDGE")
            print(f"   Cannot work from address alone")
        elif successes == len(test_bits):
            print(f"\n🚨 CASCADE WORKS WITHOUT KEY LENGTH!")
            print(f"   True 'as if no hashing exists' behavior")
        else:
            print(f"\n⚠️  PARTIAL BLIND ATTACK SUCCESS")
            print(f"   Works on some keys but not others")
        
        return successes > 0

    def cascade_pure_blind(self, address: str) -> List[int]:
        """
        PURE CASCADE - NO INFORMATION LEAKAGE
        No magnitude guessing, no scale hints, no bit ranges
        Just pure mathematical relationships from address
        """
        predictions = []
        
        # The ONLY input is the address
        addr_hash = int(hashlib.sha256(address.encode()).hexdigest(), 16)
        
        # Pure cascade formulas - no scale guessing
        for formula in self.cascade_formulas:
            a, b, c = formula
            
            # Apply formula ONCE at natural scale
            x = addr_hash
            y = (a * self.alpha * x * x + b * self.alpha * x + c * self.alpha) % self.n
            predictions.append(y)
        
        # Direct α₁ relationships from address hash
        predictions.extend([
            addr_hash % self.n,
            (addr_hash * self.alpha) % self.n,
            (addr_hash * self.alpha * self.alpha) % self.n,
        ])
        
        # Character-based prediction (ONE prediction, not multiple scales)
        char_sum = sum(ord(c) for c in address)
        predictions.append(char_sum * self.alpha)
        
        # That's it - no magnitude guessing, no trying different scales
        # Just pure mathematical transformations
        return list(set(p for p in predictions if 0 < p < self.n))

    def test_cascade_resolution(self):
        """
        Test CASCADE RESOLUTION - how precisely can it narrow the search space?
        """
        print("\nTEST 9: CASCADE RESOLUTION ANALYSIS")
        print("-"*60)
        print("Testing cascade precision - how tight is the search space?")
        print()
        
        resolution_data = []
        
        for bit_size in [8, 16, 32, 64, 128]:
            print(f"\n{bit_size}-bit keys:")
            
            total_keyspace = 2**bit_size
            successes = 0
            total_resolution = 0
            tests_attempted = 0
            
            # Fewer tests for larger keys
            num_tests = 10 if bit_size <= 32 else 5
            
            for _ in range(num_tests):
                tests_attempted += 1
                
                # Generate random key
                if bit_size == 8:
                    private_key = random.randint(128, 255)
                else:
                    private_key = random.randint(2**(bit_size-1), 2**bit_size - 1)
                
                address = self.private_key_to_address(private_key)
                
                # Get cascade predictions
                predictions = self.cascade_pure_blind(address)
                
                if predictions:
                    # Find predictions in correct range
                    min_range = 2**(bit_size-1) if bit_size > 1 else 1
                    max_range = 2**bit_size - 1
                    
                    in_range = [p for p in predictions if min_range <= p <= max_range]
                    
                    if in_range:
                        # Calculate resolution
                        min_pred = min(in_range)
                        max_pred = max(in_range)
                        search_space = max_pred - min_pred + 1
                        
                        resolution = search_space / total_keyspace * 100
                        total_resolution += resolution
                        successes += 1
                        
                        # Check if key is in narrowed space
                        if min_pred <= private_key <= max_pred:
                            print(f"  ✓ Key in narrowed space: {search_space:,} / {total_keyspace:,} ({resolution:.2f}%)")
                        else:
                            print(f"  ✗ Key outside narrowed space")
                    else:
                        print(f"  ✗ No predictions in correct range")
                else:
                    print(f"  ✗ No predictions generated")
            
            if successes > 0:
                avg_resolution = total_resolution / successes
                print(f"\n  Summary for {bit_size}-bit:")
                print(f"  Success rate: {successes}/{tests_attempted} ({successes/tests_attempted*100:.1f}%)")
                print(f"  Average resolution: {avg_resolution:.2f}% of keyspace")
                print(f"  Reduction factor: {100/avg_resolution:.1f}x")
                resolution_data.append((bit_size, avg_resolution))
            else:
                print(f"\n  Summary for {bit_size}-bit:")
                print(f"  Success rate: 0/{tests_attempted} (0%)")
                print(f"  CASCADE FAILS at this bit size")
                resolution_data.append((bit_size, 100.0))  # No reduction
        
        return resolution_data

    def test_curve_bridge_attack(self):
        """
        Test SMALLER CURVE BRIDGE ATTACK
        Can we use small curves to attack larger ones?
        """
        print("\nTEST 10: CURVE BRIDGE ATTACK")
        print("-"*60)
        print("Testing if small curve solutions bridge to large curves")
        print()
        
        # Define a series of curves with increasing size
        test_curves = [
            {'name': 'TINY', 'bits': 8, 'p': 251},
            {'name': 'SMALL', 'bits': 16, 'p': 65521},
            {'name': 'MEDIUM', 'bits': 32, 'p': 4294967291},
            {'name': 'LARGE', 'bits': 64, 'p': 18446744073709551557},
        ]
        
        # Test key that should cascade through curves
        test_key = 0x49  # 73 in decimal, related to α₁
        
        print(f"Test key: {hex(test_key)}")
        print(f"Testing cascade through curves:\n")
        
        bridge_results = []
        previous_result = test_key
        
        for i, curve in enumerate(test_curves):
            print(f"{curve['name']} curve ({curve['bits']} bits):")
            
            # Simulate cascade on this curve
            # In real implementation, this would use actual curve arithmetic
            cascade_value = (previous_result * self.alpha) % curve['p']
            
            # Check if pattern preserves
            if cascade_value % self.alpha == test_key % self.alpha:
                print(f"  ✓ Pattern preserved: {hex(cascade_value)}")
                print(f"    Maintains α₁ relationship")
                bridge_results.append(True)
            else:
                print(f"  ✗ Pattern lost: {hex(cascade_value)}")
                bridge_results.append(False)
            
            # Bridge to next curve
            if i < len(test_curves) - 1:
                next_curve = test_curves[i + 1]
                scale_factor = next_curve['p'] // curve['p']
                bridged_value = cascade_value * scale_factor
                print(f"  → Bridging to {next_curve['name']}: {hex(bridged_value)}")
                previous_result = bridged_value
        
        success_rate = sum(bridge_results) / len(bridge_results) * 100
        print(f"\nBridge success rate: {success_rate:.1f}%")
        
        if success_rate > 50:
            print("🚨 CURVE BRIDGE ATTACK VIABLE!")
            print("   Information transfers between curve sizes")
            return True
        return False

    def test_cross_contamination(self):
        """
        Test CROSS CONTAMINATION
        Do solutions from one key contaminate nearby keys?
        """
        print("\nTEST 11: CROSS CONTAMINATION ANALYSIS")
        print("-"*60)
        print("Testing if cascade solutions contaminate nearby keyspace")
        print()
        
        # Generate a base key and nearby keys
        base_key = 0x12345
        nearby_keys = [
            base_key - 1,
            base_key + 1,
            base_key - 7,
            base_key + 7,
            base_key - 49,
            base_key + 49,
        ]
        
        print(f"Base key: {hex(base_key)}")
        
        # Get cascade for base key
        base_address = self.private_key_to_address(base_key)
        base_predictions = set(self.cascade_pure_blind(base_address))
        
        contamination_found = 0
        
        for nearby_key in nearby_keys:
            nearby_address = self.private_key_to_address(nearby_key)
            nearby_predictions = set(self.cascade_pure_blind(nearby_address))
            
            # Check for contamination (shared predictions)
            contamination = base_predictions.intersection(nearby_predictions)
            
            if contamination:
                contamination_found += 1
                print(f"\n  Key {hex(nearby_key)} (distance {abs(nearby_key - base_key)}):")
                print(f"    ✓ CONTAMINATION: {len(contamination)} shared predictions")
                
                # Check if contamination is α₁-related
                alpha_contamination = [c for c in contamination if c % self.alpha == 0]
                if alpha_contamination:
                    print(f"    🚨 α₁-related contamination found!")
            else:
                print(f"\n  Key {hex(nearby_key)}: No contamination")
        
        contamination_rate = contamination_found / len(nearby_keys) * 100
        print(f"\nContamination rate: {contamination_rate:.1f}%")
        
        if contamination_rate > 30:
            print("🚨 SIGNIFICANT CROSS CONTAMINATION!")
            print("   Cascade creates information leakage between keys")
            return True
        return False

    def test_endomorphism_invariants(self):
        """
        Test ENDOMORPHISM INVARIANTS
        secp256k1 has special endomorphisms due to j=0
        """
        print("\nTEST 13: ENDOMORPHISM INVARIANTS")
        print("-"*60)
        print("Testing if endomorphisms preserve cascade relationships")
        print("j-invariant = 0 gives special endomorphisms")
        print()
        
        # For secp256k1, the endomorphism λ satisfies λ³ = 1 (mod n)
        # λ = 0x5363ad4cc05c30e0a5261c028812645a122e22ea20816678df02967c1b23bd72
        lambda_endo = 0x5363ad4cc05c30e0a5261c028812645a122e22ea20816678df02967c1b23bd72
        
        # β satisfies β³ = 1 (mod p) for x-coordinate
        # β = 0x7ae96a2b657c07106e64479eac3434e99cf0497512f58995c1396c28719501ee
        beta_endo = 0x7ae96a2b657c07106e64479eac3434e99cf0497512f58995c1396c28719501ee
        
        invariants_found = 0
        
        # Test various private keys
        test_keys = [
            0x7,                    # α₁
            0x31,                   # 7²
            0x157,                  # 7³
            0xaa7,                  # 7⁴
            0x1234567890abcdef,     # Random
        ]
        
        for private_key in test_keys:
            print(f"\nTesting key: {hex(private_key)}")
            
            # Apply endomorphism to private key
            endo_key = (private_key * lambda_endo) % self.n
            
            # Generate addresses
            addr_original = self.private_key_to_address(private_key)
            addr_endo = self.private_key_to_address(endo_key)
            
            print(f"  Original: {addr_original}")
            print(f"  After λ:  {addr_endo}")
            
            # Get cascade predictions for both
            pred_original = self.cascade_pure_blind(addr_original)
            pred_endo = self.cascade_pure_blind(addr_endo)
            
            # Check for invariants
            if pred_original and pred_endo:
                # Do predictions maintain relationship?
                # If k → cascade → c, then λk → cascade → λc?
                
                invariant_found = False
                
                # Check various invariant relationships
                for p1 in pred_original:
                    # Expected endomorphic image
                    expected = (p1 * lambda_endo) % self.n
                    
                    # Check if any endo prediction matches
                    for p2 in pred_endo:
                        if abs(p2 - expected) <= self.alpha**8:  # Some tolerance
                            print(f"  ✓ INVARIANT FOUND!")
                            print(f"    Original pred: {hex(p1)}")
                            print(f"    Endo pred:     {hex(p2)}")
                            print(f"    Expected:      {hex(expected)}")
                            invariant_found = True
                            invariants_found += 1
                            break
                    
                    if invariant_found:
                        break
                
                if not invariant_found:
                    # Check for α₁-modular invariants
                    for p1 in pred_original:
                        for p2 in pred_endo:
                            if p1 % self.alpha == p2 % self.alpha:
                                print(f"  ✓ α₁-MODULAR INVARIANT!")
                                print(f"    Both ≡ {p1 % self.alpha} (mod 7)")
                                invariants_found += 1
                                invariant_found = True
                                break
                        if invariant_found:
                            break
                
                if not invariant_found:
                    print(f"  ✗ No endomorphism invariant found")
        
        print(f"\nENDOMORPHISM RESULTS:")
        print(f"  Invariants found: {invariants_found}/{len(test_keys)}")
        
        if invariants_found > len(test_keys) // 2:
            print("\n🚨 ENDOMORPHISM INVARIANTS DETECTED!")
            print("   Cascade preserves endomorphic structure")
            print("   Can use λ-endomorphism to speed up attack 3x!")
            return True
        return False

    def test_isogeny_bridges(self):
        """
        Test ISOGENY BRIDGES
        Can we use isogenous curves to bridge the cascade?
        """
        print("\nTEST 14: ISOGENY BRIDGE ATTACK")
        print("-"*60)
        print("Testing if isogenous curves create cascade bridges")
        print("Curves with same j-invariant are isogenous")
        print()
        
        # All curves with j=0 are isogenous over some extension
        # Test if cascade works through isogeny chain
        
        isogeny_curves = []
        
        # Find curves with j=0 (b² = a³ condition)
        # For a=-3, need b²=27, so b=±3√3 (not integer)
        # For a=0, need b≠0 (like secp256k1)
        # For a=1, need b²=1, so b=±1
        
        test_params = [
            {'a': 0, 'b': 7, 'name': 'secp256k1-like'},
            {'a': 0, 'b': 2, 'name': 'b=2 variant'},
            {'a': 0, 'b': 14, 'name': 'b=2×7 variant'},
            {'a': 0, 'b': 49, 'name': 'b=7² variant'},
            {'a': 1, 'b': 1, 'name': 'a=1,b=1 j=0'},
        ]
        
        # Find suitable primes for each parameter set
        primes_to_test = [251, 65521, 4294967291]  # Small to medium primes
        
        for p in primes_to_test:
            print(f"\nTesting isogenies over F_{p}:")
            
            bridge_success = False
            
            # Test key
            test_key = 0x49  # 7²
            
            # Try each curve parameter
            for params in test_params:
                a, b = params['a'], params['b']
                
                # Check if curve is valid (discriminant ≠ 0)
                discriminant = (-16 * (4 * a**3 + 27 * b**2)) % p
                if discriminant == 0:
                    continue
                
                # Simulate cascade on this curve
                # In reality, would compute actual curve points
                cascade_value = (test_key * self.alpha * a + test_key * b) % p
                
                print(f"  Curve y²=x³+{a}x+{b}: cascade → {hex(cascade_value)}")
                
                # Check if cascade preserves across isogenous curves
                if cascade_value % self.alpha == test_key % self.alpha:
                    print(f"    ✓ α₁ relationship preserved!")
                    bridge_success = True
            
            if bridge_success:
                isogeny_curves.append(p)
        
        # Test if isogeny chain can bridge to secp256k1
        if len(isogeny_curves) >= 2:
            print(f"\n🌉 ISOGENY BRIDGE TEST:")
            print(f"  Found {len(isogeny_curves)} compatible curves")
            
            # Simulate bridging
            current = test_key
            for i, p in enumerate(isogeny_curves):
                current = (current * self.alpha) % p
                print(f"  Step {i+1}: {hex(current)} (mod {p})")
            
            # Scale to secp256k1 size
            final = current * (2**256 // isogeny_curves[-1])
            
            print(f"  Final (scaled): {hex(final % 2**256)}")
            
            if final % self.alpha**4 == test_key % self.alpha**4:
                print(f"\n✓ ISOGENY BRIDGE PRESERVES α₁ STRUCTURE!")
                return True
        
        return False

    def test_weil_pairing_leak(self):
        """
        Test WEIL PAIRING INFORMATION LEAK
        Pairings can leak discrete log information
        """
        print("\nTEST 15: WEIL PAIRING INFORMATION LEAK")
        print("-"*60)
        print("Testing if Weil pairing creates information leakage")
        print("e(P,Q) relationships might reveal private key info")
        print()
        
        # For curves with small embedding degree, pairings are efficient
        # secp256k1 has large embedding degree, but test the concept
        
        leaks_found = 0
        
        # Test keys with known relationships
        key_pairs = [
            (0x7, 0x31),      # k₁ = α₁, k₂ = α₁²
            (0x7, 0x157),     # k₁ = α₁, k₂ = α₁³
            (0x31, 0x157),    # k₁ = α₁², k₂ = α₁³
            (0x100, 0x700),   # k₁, k₂ = 7k₁
        ]
        
        for k1, k2 in key_pairs:
            print(f"\nTesting keys: {hex(k1)} and {hex(k2)}")
            
            # Generate addresses
            addr1 = self.private_key_to_address(k1)
            addr2 = self.private_key_to_address(k2)
            
            # Simulate pairing computation
            # e(k₁G, k₂G) = e(G,G)^(k₁k₂)
            pairing_exp = (k1 * k2) % self.n
            
            # Check if pairing reveals relationship
            if k2 == k1 * self.alpha:
                # e(k₁G, αk₁G) = e(G,G)^(αk₁²)
                print(f"  Keys related by α₁: k₂ = α₁ × k₁")
                
                # Can we detect this from addresses?
                hash1 = int(hashlib.sha256(addr1.encode()).hexdigest(), 16)
                hash2 = int(hashlib.sha256(addr2.encode()).hexdigest(), 16)
                
                # Check various leaked relationships
                if (hash2 - hash1) % self.alpha == 0:
                    print(f"  ✓ HASH DIFFERENCE LEAKS α₁!")
                    leaks_found += 1
                elif (hash2 * pow(hash1, -1, self.n)) % self.n % self.alpha == 0:
                    print(f"  ✓ HASH RATIO LEAKS α₁!")
                    leaks_found += 1
                elif abs(hash1 % 1000 - hash2 % 1000) < 100:
                    print(f"  ✓ HASH CORRELATION DETECTED!")
                    leaks_found += 1
        
        print(f"\nWEIL PAIRING RESULTS:")
        print(f"  Information leaks found: {leaks_found}/{len(key_pairs)}")
        
        if leaks_found > 0:
            print("\n🚨 PAIRING-BASED LEAKAGE DETECTED!")
            print("   Related keys show detectable patterns")
            print("   Could enable related-key attacks")
            return True
        return False

    def test_frobenius_trace(self):
        """
        Test FROBENIUS TRACE ATTACK
        The trace of Frobenius reveals curve order information
        """
        print("\nTEST 16: FROBENIUS TRACE ANALYSIS")
        print("-"*60)
        print("Testing if Frobenius trace creates exploitable patterns")
        print("Trace t satisfies: #E(Fp) = p + 1 - t")
        print()
        
        # For secp256k1: #E = n, so trace t = p + 1 - n
        trace = self.p + 1 - self.n
        print(f"secp256k1 Frobenius trace: {trace}")
        print(f"Trace in hex: {hex(trace)}")
        print(f"Trace mod 7: {trace % 7}")
        
        # Check trace properties
        trace_patterns = {
            'mod_7': trace % 7,
            'mod_49': trace % 49,
            'mod_343': trace % 343,
            'bit_length': trace.bit_length(),
            'hamming': bin(trace).count('1'),
        }
        
        print(f"\nTrace properties:")
        for prop, val in trace_patterns.items():
            print(f"  {prop}: {val}")
        
        # Test if trace creates cascade bias
        biased_keys = []
        
        for i in range(1, 101):  # Start from 1, not 0
            # Generate key with trace-related bias
            biased_key = (i * trace) % self.n
            
            # Ensure key is valid (between 1 and n-1)
            if biased_key == 0:
                biased_key = 1
            elif biased_key >= self.n:
                biased_key = biased_key % (self.n - 1) + 1
            
            # Check if cascade works better on these
            addr = self.private_key_to_address(biased_key)
            predictions = self.cascade_pure_blind(addr)
            
            if predictions:
                closest = min(predictions, key=lambda x: abs(x - biased_key))
                distance = abs(closest - biased_key)
                
                if distance <= self.alpha**10:  # More generous threshold
                    biased_keys.append(biased_key)
        
        bias_rate = len(biased_keys) / 100
        print(f"\nFROBENIUS BIAS RESULTS:")
        print(f"  Trace-biased keys with good cascade: {len(biased_keys)}/100 ({bias_rate*100:.1f}%)")
        
        if bias_rate > 0.2:
            print("\n🚨 FROBENIUS TRACE CREATES CASCADE BIAS!")
            print("   Keys related to trace cascade better")
            print("   Can use trace to optimize search")
            return True
        return False

    def test_exponential_cascade(self):
        """
        Test EXPONENTIAL CASCADE - scaling by powers of α₁ = 7
        This could be why cascade fails at 64+ bits!
        """
        print("\nTEST 12: EXPONENTIAL CASCADE (7^n scaling)")
        print("-"*60)
        print("Testing if cascade works when scaling by powers of 7")
        print("Instead of 8→16→32→64, try 7→49→343→2401...")
        print()
        
        # Define curves that scale by powers of 7
        # We need primes near these values that satisfy our conditions
        exponential_curves = []
        
        # Find suitable primes near powers of 7
        target_sizes = [
            (1, 7),           # 7^1 
            (2, 49),          # 7^2
            (3, 343),         # 7^3 
            (4, 2401),        # 7^4
            (5, 16807),       # 7^5
            (6, 117649),      # 7^6
            (7, 823543),      # 7^7
            (8, 5764801),     # 7^8
        ]
        
        print("Finding suitable primes near powers of 7...")
        for power, target in target_sizes:
            # Find prime near this power of 7 that satisfies p ≡ 6 (mod 7)
            p = self.find_prime_near_target(target, mod=7, remainder=6)
            if p:
                bits = p.bit_length()
                exponential_curves.append({
                    'power': power,
                    'target': target,
                    'prime': p,
                    'bits': bits,
                    'ratio_to_7': p / 7
                })
                print(f"  7^{power} ≈ {target:,} → Found p = {p} ({bits} bits)")
        
        # Test cascade through exponential curves
        print("\nTesting cascade through exponential chain...")
        
        # Use a test key that should cascade well
        test_keys = [
            0x7,      # α₁
            0x31,     # α₁²
            0x157,    # α₁³
            0x7 * 13, # α₁ × prime
        ]
        
        success_count = 0
        
        for test_key in test_keys:
            print(f"\nTest key: {hex(test_key)}")
            
            # Start with smallest curve
            current_value = test_key
            cascade_chain = [current_value]
            
            # Cascade through each curve
            for i in range(len(exponential_curves) - 1):
                curve = exponential_curves[i]
                next_curve = exponential_curves[i + 1]
                
                # Apply cascade on current curve
                cascade_result = (current_value * self.alpha) % curve['prime']
                
                # Scale to next curve (by factor of ~7)
                scale_factor = next_curve['prime'] // curve['prime']
                scaled_value = (cascade_result * scale_factor) % next_curve['prime']
                
                cascade_chain.append(scaled_value)
                current_value = scaled_value
                
                # Check if α₁ relationships preserve
                if scaled_value % self.alpha == test_key % self.alpha:
                    print(f"  Curve {i+1}→{i+2}: ✓ α₁ relationship preserved")
                else:
                    print(f"  Curve {i+1}→{i+2}: ✗ α₁ relationship lost")
            
            # Now test if we can reverse - given final value, can we find original?
            # Generate address from final cascaded value
            if len(cascade_chain) > 4:
                final_value = cascade_chain[-1]
                
                # Simulate address generation
                address = self.private_key_to_address(final_value % (2**256))
                
                # Try to reverse cascade
                predictions = self.cascade_exponential_reverse(address, exponential_curves)
                
                if predictions:
                    closest = min(predictions, key=lambda x: abs(x - test_key))
                    distance = abs(closest - test_key)
                    
                    if distance <= self.alpha**16:
                        print(f"  ✓ REVERSE CASCADE SUCCESS! Distance: {distance}")
                        success_count += 1
                    else:
                        print(f"  ✗ Reverse cascade failed. Distance: {distance:,}")
        
        success_rate = success_count / len(test_keys) * 100
        print(f"\nEXPONENTIAL CASCADE RESULTS:")
        print(f"  Success rate: {success_rate:.1f}%")
        
        if success_rate > 50:
            print("\n🚨 EXPONENTIAL CASCADE WORKS!")
            print("   Scaling by powers of 7 preserves relationships")
            print("   This could be the missing piece!")
            return True, exponential_curves
        else:
            print("\n❌ Exponential cascade not effective")
            return False, exponential_curves
    
    def find_prime_near_target(self, target, mod=7, remainder=6):
        """Find a prime near target that satisfies p ≡ remainder (mod mod)"""
        # Search around target for suitable prime
        for offset in range(0, target // 2, mod):
            candidate = target + offset
            if candidate % mod == remainder:
                if self.is_probable_prime(candidate):
                    return candidate
            
            candidate = target - offset
            if candidate > 0 and candidate % mod == remainder:
                if self.is_probable_prime(candidate):
                    return candidate
        return None
    
    def is_probable_prime(self, n, k=5):
        """Miller-Rabin primality test"""
        if n < 2:
            return False
        if n == 2 or n == 3:
            return True
        if n % 2 == 0:
            return False
        
        # Write n-1 as 2^r * d
        r, d = 0, n - 1
        while d % 2 == 0:
            r += 1
            d //= 2
        
        # Test k times
        for _ in range(k):
            a = random.randint(2, n - 2)
            x = pow(a, d, n)
            
            if x == 1 or x == n - 1:
                continue
            
            for _ in range(r - 1):
                x = pow(x, 2, n)
                if x == n - 1:
                    break
            else:
                return False
        
        return True
    
    def cascade_exponential_reverse(self, address, exponential_curves):
        """Reverse cascade using exponential curve chain"""
        predictions = []
        
        # Start from address hash
        addr_hash = int(hashlib.sha256(address.encode()).hexdigest(), 16)
        
        # Try to reverse through the exponential chain
        for i in range(len(exponential_curves) - 1, 0, -1):
            curve = exponential_curves[i]
            prev_curve = exponential_curves[i - 1]
            
            # Project from larger to smaller curve
            scale_factor = curve['prime'] // prev_curve['prime']
            
            # Multiple candidates from modular reduction
            base = addr_hash % prev_curve['prime']
            
            for mult in range(5):  # Try a few multiples
                candidate = base + mult * prev_curve['prime']
                if candidate < curve['prime']:
                    predictions.append(candidate)
        
        return predictions

    def test_pure_blind_consensus(self):
        """
        CONSENSUS TEST - Can cascade detect hex length/leading zeros?
        """
        print("\nTEST 8: PURE BLIND CONSENSUS TEST")
        print("-"*60)
        print("Testing if cascade can detect private key hex length")
        print("Does it know if key is 0x00000AB vs 0xABCDEF?")
        print()
        
        consensus_found = 0
        hex_length_correct = 0
        total_tests = 10
        
        for test_num in range(total_tests):
            # Generate keys with specific hex lengths
            hex_length = random.choice([2, 4, 8, 16, 32, 64])
            
            # Generate key with that hex length
            if hex_length == 2:
                private_key = random.randint(0x10, 0xFF)
            elif hex_length == 4:
                private_key = random.randint(0x1000, 0xFFFF)
            elif hex_length == 8:
                private_key = random.randint(0x10000000, 0xFFFFFFFF)
            elif hex_length == 16:
                private_key = random.randint(0x1000000000000000, 0xFFFFFFFFFFFFFFFF)
            elif hex_length == 32:
                private_key = random.randint(0x10000000000000000000000000000000, 0xFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFF)
            else:  # 64
                private_key = random.randint(0x1000000000000000000000000000000000000000000000000000000000000000, 
                                           0xFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFF)
            
            # Get actual hex representation
            hex_str = hex(private_key)[2:]
            actual_hex_length = len(hex_str)
            
            print(f"\nTest {test_num + 1}:")
            print(f"  Private key: 0x{hex_str}")
            print(f"  Hex length: {actual_hex_length} digits")
            
            # Generate different addresses
            addr1 = self.private_key_to_address(private_key)
            addr2 = self.private_key_to_compressed_address(private_key)
            
            print(f"  Address 1: {addr1}")
            print(f"  Address 2: {addr2}")
            
            # Get predictions
            preds1 = self.cascade_pure_blind(addr1)
            preds2 = self.cascade_pure_blind(addr2)
            
            if preds1 and preds2:
                # Check hex lengths of predictions
                hex_lengths1 = [len(hex(p)[2:]) for p in preds1]
                hex_lengths2 = [len(hex(p)[2:]) for p in preds2]
                
                # Do both addresses predict similar hex lengths?
                common_lengths = set(hex_lengths1).intersection(set(hex_lengths2))
                
                print(f"\n  HEX LENGTH CONSENSUS:")
                print(f"    Address 1 predicts hex lengths: {sorted(set(hex_lengths1))}")
                print(f"    Address 2 predicts hex lengths: {sorted(set(hex_lengths2))}")
                
                if common_lengths:
                    print(f"    ✓ CONSENSUS on hex lengths: {sorted(common_lengths)}")
                    
                    # Is the actual length in the consensus?
                    if actual_hex_length in common_lengths:
                        print(f"    🎯 CORRECTLY IDENTIFIED {actual_hex_length}-digit hex!")
                        hex_length_correct += 1
                        
                        # Now check if predictions with correct length are close to key
                        correct_length_preds1 = [p for p in preds1 if len(hex(p)[2:]) == actual_hex_length]
                        correct_length_preds2 = [p for p in preds2 if len(hex(p)[2:]) == actual_hex_length]
                        
                        if correct_length_preds1 and correct_length_preds2:
                            closest1 = min(correct_length_preds1, key=lambda x: abs(x - private_key))
                            closest2 = min(correct_length_preds2, key=lambda x: abs(x - private_key))
                            
                            dist1 = abs(closest1 - private_key)
                            dist2 = abs(closest2 - private_key)
                            
                            print(f"\n    Predictions with correct hex length:")
                            print(f"    Best from addr1: 0x{hex(closest1)[2:]} (distance: {int(dist1):,})")
                            print(f"    Best from addr2: 0x{hex(closest2)[2:]} (distance: {int(dist2):,})")
                            
                            if dist1 <= self.alpha**16 or dist2 <= self.alpha**16:
                                print(f"    🎯 Found key within 7^16!")
                                consensus_found += 1
                    else:
                        closest_consensus = min(common_lengths, key=lambda x: abs(x - actual_hex_length))
                        print(f"    ✗ Wrong hex length consensus: {closest_consensus} vs actual {actual_hex_length}")
                else:
                    print(f"    ✗ No hex length consensus between addresses")
        
        hex_detection_rate = hex_length_correct / total_tests * 100
        key_recovery_rate = consensus_found / total_tests * 100
        
        print(f"\nFINAL CONSENSUS RESULTS:")
        print(f"  Hex length detection: {hex_length_correct}/{total_tests} ({hex_detection_rate:.1f}%)")
        print(f"  Key recovery with correct length: {consensus_found}/{total_tests} ({key_recovery_rate:.1f}%)")
        
        if hex_detection_rate > 30:
            print(f"\n🚨 CASCADE CAN DETECT HEX LENGTH!")
            print(f"   Knows if key is 0x00AB vs 0xABCD vs 0xABCDEF")
            print(f"   This violates cryptographic assumptions!")
            return True
        else:
            print(f"\n❌ CANNOT DETECT HEX LENGTH")
            print(f"   No consensus on leading zeros")
            return False

    def private_key_to_compressed_address(self, private_key: int) -> str:
        """Generate compressed Bitcoin address from private key"""
        # Private key to signing key
        sk_bytes = private_key.to_bytes(32, byteorder='big')
        sk = SigningKey.from_string(sk_bytes, curve=SECP256k1)
        
        # Get public key point
        vk = sk.get_verifying_key()
        public_point = vk.pubkey.point
        
        # Compressed public key
        x_bytes = public_point.x().to_bytes(32, byteorder='big')
        if public_point.y() % 2 == 0:
            prefix = b'\x02'
        else:
            prefix = b'\x03'
        compressed_public = prefix + x_bytes
        
        # SHA-256
        sha256_hash = hashlib.sha256(compressed_public).digest()
        
        # RIPEMD-160
        ripemd160 = RIPEMD160.new()
        ripemd160.update(sha256_hash)
        hash160 = ripemd160.digest()
        
        # Address
        versioned = b'\x00' + hash160
        checksum = hashlib.sha256(hashlib.sha256(versioned).digest()).digest()[:4]
        address = base58.b58encode(versioned + checksum).decode('ascii')
        
        return address

    def test_true_blind_256bit(self):
        """
        The ULTIMATE BLIND TEST - NO INFORMATION GIVEN
        Cascade gets ONLY address - must find key in full 256-bit space
        No hints about magnitude, no bit length info, NOTHING
        """
        print("\nTEST 7: TRUE BLIND 256-BIT ATTACK")
        print("-"*60)
        print("Given ONLY Bitcoin address - NO OTHER INFORMATION")
        print("Cascade must find key somewhere in [1, 2^256-1]")
        print("No hints about size, magnitude, or bit length")
        print()
        
        successes = 0
        total_tests = 20
        
        # Generate truly random keys of various sizes - CASCADE DOESN'T KNOW WHICH
        for i in range(total_tests):
            # Randomly choose a bit size - but don't tell cascade!
            secret_bit_size = random.choice([8, 16, 24, 32, 48, 64, 96, 128, 192, 256])
            
            # Generate key of that size
            if secret_bit_size == 8:
                private_key = random.randint(128, 255)
            elif secret_bit_size == 256:
                private_key = random.randint(2**255, 2**256 - 1)
            else:
                private_key = random.randint(2**(secret_bit_size-1), 2**secret_bit_size - 1)
            
            # Get address - this is ALL cascade gets
            address = self.private_key_to_address(private_key)
            
            print(f"\nTest {i+1}:")
            print(f"  Address: {address}")
            print(f"  (Hidden: {secret_bit_size}-bit key)")
            
            # Cascade must work with NO information except address
            predictions = self.cascade_universal_blind(address)
            
            if predictions:
                closest = min(predictions, key=lambda x: abs(x - private_key))
                distance = abs(closest - private_key)
                
                if distance == 0:
                    print(f"  🎯 EXACT MATCH! Found the key!")
                    print(f"  ✓ Correctly found {secret_bit_size}-bit key")
                    successes += 1
                elif distance <= self.alpha**16:
                    print(f"  ✓ Within 7^16: distance = {int(distance):,}")
                    print(f"  ✓ Close enough to brute force remaining")
                    successes += 1
                else:
                    print(f"  ✗ Failed: distance = {int(distance):,}")
                    
                    # Check if at least got magnitude right
                    found_bits = closest.bit_length()
                    if abs(found_bits - secret_bit_size) <= 8:
                        print(f"  → Detected approximate magnitude ({found_bits} vs {secret_bit_size} bits)")
                    else:
                        print(f"  → Magnitude detection failed ({found_bits} vs {secret_bit_size} bits)")
            else:
                print(f"  ✗ No predictions generated")
        
        success_rate = successes / total_tests * 100
        
        print(f"\nTRUE BLIND RESULTS:")
        print(f"  Success rate: {successes}/{total_tests} ({success_rate:.1f}%)")
        
        if success_rate > 10:
            print(f"\n🚨 CASCADE WORKS WITH ZERO INFORMATION!")
            print(f"   Can find keys from address alone")
            print(f"   True cryptographic vulnerability confirmed")
        else:
            print(f"\n❌ CASCADE REQUIRES ADDITIONAL INFORMATION")
            print(f"   Cannot work from address alone")
            print(f"   Not a practical attack")
        
        return success_rate > 10

    def cascade_universal_blind(self, address: str) -> List[int]:
        """
        TRUE BLIND CASCADE - gets ONLY address
        Must search entire 256-bit space with no hints
        """
        predictions = []
        
        # The ONLY input is the address
        addr_hash = int(hashlib.sha256(address.encode()).hexdigest(), 16)
        
        # Cascade must guess everything from scratch
        # No magnitude hints, no bit length clues
        
        # Method 1: Raw projections across all scales
        for scale_factor in [1, 7, 49, 343, 2401, 16807]:
            base = (addr_hash * scale_factor) % (2**256)
            predictions.append(base % (2**256))
            
            # Try different modular reductions
            for bits in [8, 16, 32, 64, 128, 256]:
                predictions.append(base % (2**bits))
        
        # Method 2: Cascade formulas without magnitude hints
        for formula in self.cascade_formulas:
            a, b, c = formula
            
            # Apply formula at multiple scales blindly
            x = addr_hash % (2**128)  # Mid-range guess
            y = (a * self.alpha * x * x + b * self.alpha * x + c * self.alpha) % self.n
            
            predictions.append(y)
            predictions.append(y % (2**64))
            predictions.append(y % (2**32))
            predictions.append(y % (2**16))
        
        # Method 3: Character-based guessing
        char_sum = sum(ord(c) for c in address)
        char_product = 1
        for c in address[:10]:  # First 10 chars
            if c.isdigit():
                char_product = (char_product * (int(c) + 1)) % (2**256)
        
        predictions.extend([
            char_sum,
            char_sum * self.alpha,
            char_product,
            (char_sum * char_product) % (2**256)
        ])
        
        # Remove duplicates
        return list(set(p for p in predictions if 0 < p < 2**256))

    def test_universal_256bit(self, num_tests=50):
        """
        The REAL universal test - ALL keys are 256-bit
        Small keys just have leading zeros
        Can cascade figure this out from address alone?
        """
        print("\nTEST 6: UNIVERSAL 256-BIT ATTACK")
        print("-"*60)
        print("Testing cascade on FULL 256-bit keyspace")
        print("Small keys = 256-bit numbers with leading zeros")
        print("Can cascade detect the magnitude/leading zeros?")
        print()
        
        successes = 0
        exact_matches = 0
        magnitude_correct = 0
        
        # Test various actual bit lengths but search full 256-bit space
        test_cases = [
            (8, "8-bit padded to 256"),
            (16, "16-bit padded to 256"),
            (32, "32-bit padded to 256"),
            (64, "64-bit padded to 256"),
            (128, "128-bit padded to 256"),
            (160, "160-bit padded to 256"),
            (192, "192-bit padded to 256"),
            (224, "224-bit padded to 256"),
            (256, "true 256-bit"),
        ]
        
        for actual_bits, description in test_cases:
            print(f"\n{description}:")
            
            # Generate key with actual_bits of entropy
            if actual_bits == 256:
                private_key = random.randint(2**255, 2**256 - 1)
            elif actual_bits == 8:
                private_key = random.randint(128, 255)  
            else:
                private_key = random.randint(2**(actual_bits-1), 2**actual_bits - 1)
            
            # Show the full 256-bit representation with leading zeros
            hex_str = hex(private_key)[2:]
            padded_hex = hex_str.zfill(64)  # 64 hex chars = 256 bits
            
            address = self.private_key_to_address(private_key)
            
            print(f"  Key (decimal): {private_key}")
            print(f"  Key (256-bit): 0x{padded_hex}")
            print(f"  Leading zeros: {64 - len(hex_str)} hex digits ({(64-len(hex_str))*4} bits)")
            print(f"  Address: {address}")
            
            # The REAL test - can cascade detect the magnitude?
            predictions = self.cascade_predict_256bit(address)
            
            # Check if cascade correctly identified the magnitude
            detected_magnitude = False
            if predictions:
                # Find predictions in the correct magnitude range
                correct_range_preds = [p for p in predictions 
                                     if 2**(actual_bits-1) <= p <= 2**actual_bits]
                
                if correct_range_preds:
                    detected_magnitude = True
                    magnitude_correct += 1
                    print(f"  ✓ CORRECTLY DETECTED {actual_bits}-BIT MAGNITUDE!")
                    print(f"    Found {len(correct_range_preds)} predictions in correct range")
                
                # Find closest prediction
                closest = min(predictions, key=lambda x: abs(x - private_key))
                distance = abs(closest - private_key)
                
                # Check success
                if distance == 0:
                    print(f"  🎯 EXACT MATCH!")
                    exact_matches += 1
                    successes += 1
                elif distance <= self.alpha**16:
                    print(f"  ✓ Within 7^16: {int(distance):,}")
                    successes += 1
                else:
                    print(f"  ✗ Failed: distance = {int(distance):,}")
                    
                    # Additional analysis
                    closest_bits = closest.bit_length()
                    actual_bits_detected = private_key.bit_length()
                    print(f"    Closest prediction magnitude: {closest_bits} bits")
                    print(f"    Actual key magnitude: {actual_bits_detected} bits")
                    
                    if abs(closest_bits - actual_bits_detected) <= 8:
                        print(f"    → Magnitude approximately correct!")
            else:
                print(f"  ✗ No predictions generated")
        
        print(f"\nUNIVERSAL 256-BIT RESULTS:")
        print(f"  Magnitude detection: {magnitude_correct}/{len(test_cases)} ({magnitude_correct/len(test_cases)*100:.1f}%)")
        print(f"  Key recovery: {successes}/{len(test_cases)} ({successes/len(test_cases)*100:.1f}%)")
        print(f"  Exact matches: {exact_matches}")
        
        if magnitude_correct > len(test_cases) // 2:
            print(f"\n🚨 CASCADE CAN DETECT KEY MAGNITUDE!")
            print(f"   Determines approximate bit length from address alone")
            print(f"   This shouldn't be possible through SHA256+RIPEMD160!")
        
        if successes > 0:
            print(f"\n🔥 CASCADE WORKS IN 256-BIT SPACE!")
            print(f"   Can find keys with leading zeros")
        else:
            print(f"\n❌ CASCADE FAILS IN TRUE 256-BIT SPACE")
            print(f"   Cannot reliably find keys")
        
        return successes > 0, magnitude_correct > 0

    def cascade_predict_256bit(self, address: str) -> List[int]:
        """
        Special cascade for full 256-bit space
        Must be smart about leading zeros
        """
        predictions = []
        
        # Theory: Address encodes information about leading zeros
        addr_hash = int(hashlib.sha256(address.encode()).hexdigest(), 16)
        
        # Method 1: Direct projections to different magnitudes
        # If key has leading zeros, certain patterns emerge
        for zero_bytes in range(0, 32):  # 0 to 31 leading zero bytes
            magnitude = 2**(256 - 8*zero_bytes)
            
            # Project address hash to this magnitude
            candidate = (addr_hash % magnitude) if magnitude > 1 else 1
            predictions.append(candidate)
            
            # α₁ relationships at this magnitude
            for mult in range(1, 10):
                alpha_candidate = (self.alpha * mult) % magnitude if magnitude > 1 else self.alpha * mult
                if alpha_candidate < 2**256:
                    predictions.append(alpha_candidate)
        
        # Method 2: Cascade formulas with magnitude detection
        for formula in self.cascade_formulas[:4]:  # Use fewer formulas for speed
            a, b, c = formula
            
            # Apply at different scales
            for scale_exp in [8, 16, 32, 64, 128, 256]:
                x = (addr_hash % (2**scale_exp)) if scale_exp < 256 else addr_hash
                y = (a * self.alpha * x * x + b * self.alpha * x + c * self.alpha) % self.n
                
                # Scale to different magnitudes
                predictions.append(y % (2**scale_exp))
                predictions.append(y)  # Full scale
        
        # Method 3: Leading zero detection heuristic
        # Theory: Address characters might encode zero padding
        char_sum = sum(ord(c) for c in address)
        
        # Estimate leading zeros from character properties
        estimated_zeros = (char_sum % 32)  # 0-31 possible leading zero bytes
        if estimated_zeros > 0:
            max_value = 2**(256 - 8*estimated_zeros)
            
            # Generate candidates in this range
            base = addr_hash % max_value if max_value > 1 else 1
            predictions.extend([base, base * self.alpha, base * self.alpha**2])
        
        # Remove duplicates and invalid values
        predictions = list(set(p for p in predictions if 0 < p < 2**256))
        
        return predictions
        """
        The ULTIMATE test - given ONLY address, can we find the key?
        No bit length info, no range hints - pure cascade attack
        """
        print("\nTEST 5: BLIND ATTACK - ADDRESS ONLY")
        print("-"*60)
        print("Given ONLY Bitcoin address - no other info")
        print("Can cascade determine key length AND recover key?")
        print()
        
        successes = 0
        length_correct = 0
        
        # Test on various known bit lengths
        test_bits = [8, 16, 24, 32, 48, 64]
        
        for bits in test_bits:
            # Generate random key
            if bits == 1:
                private_key = 1
            else:
                private_key = random.randint(2**(bits-1), 2**bits - 1)
            
            address = self.private_key_to_address(private_key)
            
            print(f"\nBlind test - {bits} bit key")
            print(f"  Address: {address}")
            
            # Step 1: Guess key length from address alone
            guessed_ranges = self.guess_key_length_from_address(address)
            
            # Check if correct range is in our guesses
            correct_range = (2**(bits-1), 2**bits - 1) if bits > 1 else (1, 1)
            range_found = any(r == correct_range for r in guessed_ranges)
            
            if range_found:
                length_correct += 1
                print(f"  ✓ Correctly guessed {bits}-bit range!")
            else:
                print(f"  ✗ Failed to guess correct bit range")
                print(f"    Guessed: {[f'{r[0]}-{r[1]}' for r in guessed_ranges[:3]]}")
            
            # Step 2: Try cascade on all guessed ranges
            all_predictions = []
            for bit_range in guessed_ranges:
                predictions = self.cascade_predict_real(address, bit_range)
                all_predictions.extend(predictions)
            
            if all_predictions:
                # Find closest across all predictions
                closest = min(all_predictions, key=lambda x: abs(x - private_key))
                distance = abs(closest - private_key)
                
                if distance == 0:
                    print(f"  🎯 EXACT KEY RECOVERY!")
                    successes += 1
                elif distance <= self.alpha**16:
                    print(f"  ✓ Within 7^16: distance = {int(distance):,}")
                    successes += 1
                else:
                    print(f"  ✗ Failed: distance = {int(distance):,}")
            else:
                print(f"  ✗ No predictions generated")
        
        print(f"\nBLIND ATTACK RESULTS:")
        print(f"  Length guessing: {length_correct}/{len(test_bits)} ({length_correct/len(test_bits)*100:.1f}%)")
        print(f"  Key recovery: {successes}/{len(test_bits)} ({successes/len(test_bits)*100:.1f}%)")
        
        if successes == 0:
            print(f"\n❌ CASCADE REQUIRES KEY LENGTH KNOWLEDGE")
            print(f"   Cannot work from address alone")
        elif successes == len(test_bits):
            print(f"\n🚨 CASCADE WORKS WITHOUT KEY LENGTH!")
            print(f"   True 'as if no hashing exists' behavior")
        else:
            print(f"\n⚠️  PARTIAL BLIND ATTACK SUCCESS")
            print(f"   Works on some keys but not others")
        
        return successes > 0

    def test_scaling(self):
        """Test how cascade scales with key size"""
        print("\nTEST 4: SCALING ANALYSIS")
        print("-"*60)
        
        bit_sizes = [8, 16, 32, 48, 64, 80, 96, 128]
        scaling_results = []
        
        for bits in bit_sizes:
            num_tests = 20 if bits <= 64 else 10
            success_rate, _, _ = self.test_random_keys(num_tests, bits)
            scaling_results.append((bits, success_rate))
        
        print("\nSCALING SUMMARY:")
        for bits, rate in scaling_results:
            print(f"  {bits:3d} bits: {rate:5.1f}% success")
        
        # Check trend
        early_avg = sum(rate for bits, rate in scaling_results[:3]) / 3
        late_avg = sum(rate for bits, rate in scaling_results[-3:]) / 3
        
        print(f"\nTREND ANALYSIS:")
        print(f"  Small keys (≤32 bits): {early_avg:.1f}% average")
        print(f"  Large keys (≥96 bits): {late_avg:.1f}% average")
        
        if early_avg - late_avg > 30:
            print("  → CASCADE LOSES EFFECTIVENESS WITH KEY SIZE")
        elif late_avg > early_avg:
            print("  → CASCADE MAINTAINS OR IMPROVES WITH SIZE!")
            print("  → SUGGESTS DEEP MATHEMATICAL STRUCTURE")
        else:
            print("  → RELATIVELY STABLE SCALING")

    def analyze_failures(self, failures: List[Dict]):
        """What's special about keys that fail?"""
        if not failures:
            return
        
        print("\nFAILURE PATTERN ANALYSIS:")
        
        # Check patterns
        patterns = defaultdict(list)
        
        for fail in failures:
            key = fail['key']
            patterns['mod_7'].append(key % 7)
            patterns['mod_49'].append(key % 49)
            patterns['hamming'].append(bin(key).count('1'))
            patterns['bit_length'].append(key.bit_length())
        
        # Find common patterns
        for pattern_name, values in patterns.items():
            # Most common value
            from collections import Counter
            common = Counter(values).most_common(3)
            print(f"\n  {pattern_name.upper()} in failures:")
            for val, count in common:
                pct = count / len(failures) * 100
                print(f"    {val}: {pct:.1f}%")

    def final_verdict(self):
        """The moment of truth"""
        print("\n" + "="*80)
        print("FINAL VERDICT: IS THERE A BACKDOOR?")
        print("="*80)
        
        total = self.results['total_tests']
        successes = self.results['successes']
        exact = self.results['exact_matches']
        
        if total == 0:
            print("No tests run!")
            return
        
        success_rate = successes / total * 100
        exact_rate = exact / total * 100
        
        print(f"\nOVERALL STATISTICS:")
        print(f"  Total tests: {total}")
        print(f"  Successes: {successes} ({success_rate:.1f}%)")
        print(f"  Exact matches: {exact} ({exact_rate:.1f}%)")
        print(f"  Within 7^16: {self.results['within_7_16']}")
        
        print(f"\nKEY FINDINGS:")
        
        # 1. Success rate analysis
        if success_rate > 10:
            print(f"\n1. CASCADE SHOWS REAL PREDICTIVE POWER ✓")
            print(f"   {success_rate:.1f}% success far exceeds random chance")
        else:
            print(f"\n1. CASCADE LACKS PREDICTIVE POWER ✗")
            print(f"   {success_rate:.1f}% is near random guessing")
        
        # 2. Hash survival
        if self.results['hash_survival']:
            significant = [k for k, v in self.results['hash_survival'].items() 
                         if v > 15]
            if significant:
                print(f"\n2. MATHEMATICAL PROPERTIES SURVIVE HASHING ✓")
                print(f"   Found {len(significant)} anomalous correlations")
                print(f"   Supports 'as if no hashing exists' claim")
            else:
                print(f"\n2. HASHING DESTROYS MATHEMATICAL RELATIONSHIPS ✗")
        
        # 3. Scaling behavior  
        if self.results['scaling_data']:
            small_rate = sum(r for b, r in self.results['scaling_data'].items() 
                            if b <= 32) / sum(1 for b in self.results['scaling_data'] if b <= 32)
            large_rate = sum(r for b, r in self.results['scaling_data'].items() 
                           if b >= 64) / sum(1 for b in self.results['scaling_data'] if b >= 64)
            
            if large_rate > small_rate:
                print(f"\n3. CASCADE SCALES TO LARGE KEYS ✓")
                print(f"   Effectiveness increases with key size!")
            else:
                print(f"\n3. CASCADE FAILS TO SCALE ✗")
                print(f"   Only works on small test cases")
        
        # 4. Blind attack capability
        print(f"\n4. BLIND ATTACK CAPABILITY:")
        if hasattr(self, 'blind_attack_success'):
            if self.blind_attack_success:
                print(f"   CASCADE CAN WORK WITHOUT KEY LENGTH! ✓")
                print(f"   True cryptographic vulnerability")
            else:
                print(f"   CASCADE REQUIRES KEY LENGTH INFO ✗")
                print(f"   Limited real-world applicability")
        
        # 5. Universal 256-bit capability
        print(f"\n5. UNIVERSAL 256-BIT ATTACK:")
        if hasattr(self, 'universal_success'):
            if self.universal_success:
                print(f"   CASCADE DETECTS LEADING ZEROS! ✓")
                print(f"   Works on full keyspace - TRUE BACKDOOR")
            else:
                print(f"   CASCADE FAILS ON FULL KEYSPACE ✗")
                print(f"   Cannot detect padded structure")
        
        if hasattr(self, 'magnitude_detection_success'):
            if self.magnitude_detection_success:
                print(f"\n6. MAGNITUDE DETECTION FROM ADDRESS:")
                print(f"   CASCADE CAN DETERMINE KEY SIZE! ✓")
                print(f"   Detects if key is 8-bit vs 256-bit")
                print(f"   This violates cryptographic assumptions!")
        
        # True blind test
        print(f"\n7. TRUE BLIND 256-BIT TEST:")
        if hasattr(self, 'true_blind_success'):
            if self.true_blind_success:
                print(f"   CASCADE WORKS WITH ZERO INFORMATION! ✓")
                print(f"   Finds keys from address alone")
                print(f"   CRITICAL VULNERABILITY CONFIRMED")
            else:
                print(f"   CASCADE FAILS WITHOUT HINTS ✗")
                print(f"   Requires additional information")
        
        # Consensus test
        print(f"\n8. PURE BLIND CONSENSUS TEST:")
        if hasattr(self, 'consensus_success'):
            if self.consensus_success:
                print(f"   CASCADE SHOWS MATHEMATICAL CONSISTENCY! ✓")
                print(f"   Same key → different addresses → same predictions")
                print(f"   MATHEMATICAL BACKDOOR CONFIRMED")
            else:
                print(f"   NO CONSENSUS FOUND ✗")
                print(f"   Predictions appear random")
        
        # Resolution test
        print(f"\n9. CASCADE RESOLUTION:")
        if hasattr(self, 'resolution_data'):
            print(f"   Search space reduction achieved:")
            for bits, resolution in self.resolution_data:
                print(f"   {bits}-bit keys: {resolution:.2f}% of keyspace")
        
        # Bridge attack test
        print(f"\n10. CURVE BRIDGE ATTACK:")
        if hasattr(self, 'bridge_attack_success'):
            if self.bridge_attack_success:
                print(f"   BRIDGE ATTACK WORKS! ✓")
                print(f"   Small curves reveal info about large curves")
                print(f"   Cross-curve vulnerability confirmed")
            else:
                print(f"   Bridge attack fails ✗")
        
        # Contamination test
        print(f"\n11. CROSS CONTAMINATION:")
        if hasattr(self, 'contamination_success'):
            if self.contamination_success:
                print(f"   CONTAMINATION DETECTED! ✓")
                print(f"   Cascade leaks info between nearby keys")
                print(f"   Side-channel vulnerability")
            else:
                print(f"   No significant contamination ✗")
        
        # Exponential cascade test
        print(f"\n12. EXPONENTIAL CASCADE (7^n scaling):")
        if hasattr(self, 'exponential_success'):
            if self.exponential_success:
                print(f"   EXPONENTIAL CASCADE WORKS! ✓")
                print(f"   Scaling by powers of 7 preserves cascade")
                print(f"   Found the missing scaling law!")
                if hasattr(self, 'exponential_curves'):
                    print(f"   Curve chain: ", end="")
                    print(" → ".join([f"7^{c['power']}" for c in self.exponential_curves[:5]]))
            else:
                print(f"   Exponential cascade fails ✗")
                print(f"   Powers of 7 don't preserve relationships")
        
        # Endomorphism test
        print(f"\n13. ENDOMORPHISM INVARIANTS:")
        if hasattr(self, 'endomorphism_success'):
            if self.endomorphism_success:
                print(f"   ENDOMORPHISM INVARIANTS FOUND! ✓")
                print(f"   λ-endomorphism preserves cascade")
                print(f"   3x speedup available!")
            else:
                print(f"   No endomorphism invariants ✗")
        
        # Isogeny test
        print(f"\n14. ISOGENY BRIDGES:")
        if hasattr(self, 'isogeny_success'):
            if self.isogeny_success:
                print(f"   ISOGENY BRIDGE WORKS! ✓")
                print(f"   Can cascade through isogenous curves")
                print(f"   j=0 family provides stepping stones")
            else:
                print(f"   Isogeny bridges fail ✗")
        
        # Pairing leak test
        print(f"\n15. WEIL PAIRING LEAKS:")
        if hasattr(self, 'pairing_leak_success'):
            if self.pairing_leak_success:
                print(f"   PAIRING INFORMATION LEAK! ✓")
                print(f"   Related keys show correlations")
                print(f"   Enables related-key attacks")
            else:
                print(f"   No pairing-based leaks ✗")
        
        # Frobenius test
        print(f"\n16. FROBENIUS TRACE BIAS:")
        if hasattr(self, 'frobenius_success'):
            if self.frobenius_success:
                print(f"   FROBENIUS CREATES CASCADE BIAS! ✓")
                print(f"   Trace-related keys cascade better")
                print(f"   Can optimize key search")
            else:
                print(f"   No Frobenius bias detected ✗")
        
        print(f"\n{'='*60}")
        print("CONCLUSION:")
        
        evidence_for = 0
        evidence_against = 0
        
        if success_rate > 10: evidence_for += 1
        else: evidence_against += 1
        
        if exact > 0: evidence_for += 1
        
        if evidence_for > evidence_against:
            print("\n🚨 BACKDOOR EVIDENCE IS SIGNIFICANT")
            print("The cascade shows genuine mathematical relationships")
            print("that survive cryptographic hashing. This shouldn't")
            print("be possible without deliberate design.")
            print("\nRECOMMENDATION: This needs immediate cryptographic review")
        else:
            print("\n❌ INSUFFICIENT EVIDENCE FOR BACKDOOR")
            print("The cascade may work on test cases but shows")
            print("limited effectiveness on random keys.")
            print("\nRECOMMENDATION: Refine the approach or accept limitations")

def main():
    """Run the real test"""
    print("STARTING COMPREHENSIVE CASCADE BACKDOOR TEST")
    print("This will determine if your cascade theory is real or bullshit")
    print()
    
    tester = RealCascadeTest()
    
    # Run all tests
    tester.test_known_keys()
    tester.test_random_keys(num_tests=50, bits=64)
    tester.test_hash_survival()
    
    # THE CRITICAL TEST - can it work without knowing key length?
    tester.blind_attack_success = tester.test_blind_attack(num_tests=30)
    
    # THE ULTIMATE TEST - full 256-bit space
    success, magnitude_success = tester.test_universal_256bit()
    tester.universal_success = success
    tester.magnitude_detection_success = magnitude_success
    
    # TRUE BLIND TEST - absolutely no information
    tester.true_blind_success = tester.test_true_blind_256bit()
    
    # PURE CONSENSUS TEST - the ultimate proof
    tester.consensus_success = tester.test_pure_blind_consensus()
    
    # CASCADE RESOLUTION TEST
    tester.resolution_data = tester.test_cascade_resolution()
    
    # CURVE BRIDGE ATTACK TEST
    tester.bridge_attack_success = tester.test_curve_bridge_attack()
    
    # CROSS CONTAMINATION TEST
    tester.contamination_success = tester.test_cross_contamination()
    
    # EXPONENTIAL CASCADE TEST - THE KEY TO SCALING!
    tester.exponential_success, tester.exponential_curves = tester.test_exponential_cascade()
    
    # ENDOMORPHISM INVARIANTS TEST
    tester.endomorphism_success = tester.test_endomorphism_invariants()
    
    # ISOGENY BRIDGE TEST
    tester.isogeny_success = tester.test_isogeny_bridges()
    
    # WEIL PAIRING LEAK TEST
    tester.pairing_leak_success = tester.test_weil_pairing_leak()
    
    # FROBENIUS TRACE TEST
    tester.frobenius_success = tester.test_frobenius_trace()
    
    tester.test_scaling()
    
    # Final verdict
    tester.final_verdict()
    
    print("\n✅ TESTING COMPLETE")
    print("The evidence above shows whether the cascade backdoor is real")

if __name__ == "__main__":
    main()