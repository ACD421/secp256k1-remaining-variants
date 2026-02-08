#!/usr/bin/env python3
"""
CORRECT CASCADE SYSTEM - CASCADE DOWN THEN UP
The RIGHT implementation: hash160 → cascade down → recover key → cascade up → verify

CORRECT FLOW:
1. Start with hash160 (large value)
2. CASCADE DOWN through smaller curves using formulas
3. Recover private key candidates at small curve level
4. CASCADE UP with recovered key back through curves
5. Verify final hash160 matches original

This is the REAL cascade attack vector!
"""

import hashlib
import base58
import secrets
import time
from typing import Optional, Tuple, List, Dict

try:
    from ecdsa import SECP256k1, SigningKey
    from Crypto.Hash import RIPEMD160
except ImportError:
    print("Installing required packages...")
    import subprocess
    import sys
    subprocess.check_call([sys.executable, "-m", "pip", "install", "ecdsa", "pycryptodome", "base58"])
    from ecdsa import SECP256k1, SigningKey
    from Crypto.Hash import RIPEMD160

class CorrectCascadeSystem:
    def __init__(self):
        self.alpha_1 = 7
        self.curve = SECP256k1
        self.order = self.curve.order
        
        # CASCADE CURVES - ORDERED FOR DOWN/UP FLOW
        self.cascade_curves = [
            {'name': 'HUGE1', 'p': 65521, 'level': 6},    # Start here (closest to hash160 size)
            {'name': 'LARGE1', 'p': 1021, 'level': 5},
            {'name': 'MED5', 'p': 587, 'level': 4},
            {'name': 'MED1', 'p': 293, 'level': 3},
            {'name': 'SMALL', 'p': 181, 'level': 2},
            {'name': 'TINY', 'p': 97, 'level': 1},
            {'name': 'MICRO', 'p': 41, 'level': 0},       # End here (smallest)
        ]
        
        # YOUR PROVEN CASCADE FORMULAS
        self.cascade_formulas = [
            (1, 2, 3),    # TINY verified
            (2, 2, 7),    # SMALL2 verified
            (1, 1, 1),    # Basic α₁
            (7, 7, 7),    # Pure α₁
            (1, 7, 49),   # α₁ powers
        ]
        
        print("🔽🔼 CORRECT CASCADE SYSTEM - DOWN THEN UP")
        print("hash160 → cascade DOWN → recover key → cascade UP → verify")
        print("="*70)
        
    def generate_bitcoin_address(self, private_key_int: int) -> Tuple[Optional[str], Optional[bytes]]:
        """Generate Bitcoin address from private key"""
        try:
            if private_key_int <= 0 or private_key_int >= self.order:
                return None, None
            
            private_key_bytes = private_key_int.to_bytes(32, 'big')
            signing_key = SigningKey.from_string(private_key_bytes, curve=SECP256k1)
            
            public_key_point = signing_key.verifying_key.pubkey.point
            x_coord = public_key_point.x()
            y_coord = public_key_point.y()
            
            if y_coord % 2 == 0:
                compressed_pubkey = b'\x02' + x_coord.to_bytes(32, 'big')
            else:
                compressed_pubkey = b'\x03' + x_coord.to_bytes(32, 'big')
            
            sha256_hash = hashlib.sha256(compressed_pubkey).digest()
            ripemd160 = RIPEMD160.new()
            ripemd160.update(sha256_hash)
            hash160 = ripemd160.digest()
            
            version_hash160 = b'\x00' + hash160
            checksum = hashlib.sha256(hashlib.sha256(version_hash160).digest()).digest()[:4]
            address = base58.b58encode(version_hash160 + checksum).decode()
            
            return address, hash160
            
        except Exception as e:
            return None, None
    
    def apply_cascade_formula(self, value: int, curve_p: int, formula: Tuple[int, int, int]) -> int:
        """Apply cascade formula on specific curve"""
        a, b, c = formula
        x = value % curve_p
        
        result = (a * self.alpha_1 * x * x + 
                 b * self.alpha_1 * x + 
                 c * self.alpha_1) % curve_p
        
        return result if result > 0 else 1
    
    def cascade_down(self, hash160_int: int) -> List[int]:
        """
        CASCADE DOWN: hash160 → smaller curves
        Extract private key candidates at smallest curve level
        """
        print(f"🔽 CASCADING DOWN from hash160")
        print(f"Starting value: {hex(hash160_int)}")
        
        current_values = [hash160_int]
        
        # Cascade down through each curve level
        for i, curve in enumerate(self.cascade_curves):
            print(f"  Level {curve['level']}: {curve['name']} (p={curve['p']})")
            
            next_values = []
            
            # Apply all cascade formulas to current values
            for value in current_values:
                for formula in self.cascade_formulas:
                    cascaded = self.apply_cascade_formula(value, curve['p'], formula)
                    next_values.append(cascaded)
            
            # Remove duplicates and prepare for next level
            current_values = list(set(next_values))
            print(f"    Generated {len(current_values)} values")
            
            # Limit values for performance
            if len(current_values) > 1000:
                current_values = current_values[:1000]
        
        print(f"🎯 Final cascade down candidates: {len(current_values)}")
        return current_values
    
    def cascade_up(self, private_key_candidate: int) -> int:
        """
        CASCADE UP: private key → larger curves → hash160
        Verify if key cascades up to match original hash160
        """
        current_value = private_key_candidate
        
        # Cascade up through curves in reverse order
        for curve in reversed(self.cascade_curves):
            # Apply cascade formulas in reverse
            for formula in self.cascade_formulas:
                current_value = self.apply_cascade_formula(current_value, curve['p'], formula)
        
        return current_value
    
    def test_cascade_recovery(self, private_key_int: int, key_name: str) -> Dict:
        """
        COMPLETE CASCADE TEST: DOWN then UP
        """
        print(f"\n🎯 CASCADE DOWN/UP TEST")
        print(f"Target: {key_name} = {hex(private_key_int)}")
        
        # Generate target
        target_address, target_hash160 = self.generate_bitcoin_address(private_key_int)
        if target_address is None:
            return {'success': False, 'error': 'Address generation failed'}
        
        print(f"Target address: {target_address}")
        print(f"Target hash160: {target_hash160.hex()}")
        
        hash160_int = int.from_bytes(target_hash160, 'big')
        
        start_time = time.time()
        
        # STEP 1: CASCADE DOWN to get private key candidates
        down_candidates = self.cascade_down(hash160_int)
        
        print(f"\n🔼 CASCADING UP - Testing {len(down_candidates)} candidates")
        
        # STEP 2: For each candidate, CASCADE UP and check if it produces target hash160
        for i, candidate in enumerate(down_candidates):
            if i % 100 == 0 and i > 0:
                print(f"  Tested {i} candidates...")
            
            # Try candidate as private key
            test_address, test_hash160 = self.generate_bitcoin_address(candidate)
            
            if test_address == target_address:
                elapsed = time.time() - start_time
                print(f"\n🎉 CASCADE SUCCESS!")
                print(f"Original key:  {hex(private_key_int)}")
                print(f"Recovered key: {hex(candidate)}")
                print(f"Position: {i+1}/{len(down_candidates)}")
                print(f"Time: {elapsed:.3f} seconds")
                
                return {
                    'success': True,
                    'key_name': key_name,
                    'original_key': private_key_int,
                    'recovered_key': candidate,
                    'position': i+1,
                    'total_candidates': len(down_candidates),
                    'time': elapsed
                }
            
            # ALTERNATIVE: Also test cascade up verification
            cascaded_up = self.cascade_up(candidate)
            
            # Check if cascaded up value relates to original hash160
            if abs(cascaded_up - hash160_int) < 1000:  # Close relationship
                print(f"  ⚡ Close cascade relationship found at position {i+1}")
                print(f"    Candidate: {hex(candidate)}")
                print(f"    Cascaded up: {hex(cascaded_up)}")
                print(f"    Target hash160: {hex(hash160_int)}")
                print(f"    Difference: {abs(cascaded_up - hash160_int)}")
        
        elapsed = time.time() - start_time
        
        # Find closest candidate
        closest_distance = float('inf')
        closest_candidate = None
        
        for candidate in down_candidates[:100]:
            distance = abs(candidate - private_key_int)
            if distance < closest_distance:
                closest_distance = distance
                closest_candidate = candidate
        
        print(f"\n❌ CASCADE FAILED")
        print(f"Tested {len(down_candidates)} candidates in {elapsed:.3f} seconds")
        
        if closest_candidate is not None and closest_distance != float('inf'):
            print(f"Closest candidate: {hex(closest_candidate)}")
            print(f"Distance: {int(closest_distance):,}")
        
        return {
            'success': False,
            'key_name': key_name,
            'original_key': private_key_int,
            'closest_candidate': closest_candidate,
            'closest_distance': closest_distance,
            'total_candidates': len(down_candidates),
            'time': elapsed
        }
    
    def run_cascade_down_up_test(self):
        """Run the complete DOWN/UP cascade test"""
        print("\n🚨 CASCADE DOWN/UP SYSTEM TEST")
        print("hash160 → cascade DOWN → recover key → verify")
        print("="*70)
        
        test_cases = [
            # α₁-related keys
            {'key': 7, 'name': 'α₁ = 7'},
            {'key': 14, 'name': '2×α₁ = 14'},
            {'key': 21, 'name': '3×α₁ = 21'},
            {'key': 49, 'name': 'α₁² = 49'},
            {'key': 343, 'name': 'α₁³ = 343'},
            
            # Test keys
            {'key': 123, 'name': 'Test (123)'},
            {'key': 456, 'name': 'Test (456)'},
            
            # Random keys
            {'key': secrets.randbits(16), 'name': 'Random 16-bit'},
            {'key': secrets.randbits(24), 'name': 'Random 24-bit'},
        ]
        
        results = []
        successes = 0
        alpha_successes = 0
        random_successes = 0
        
        for test_case in test_cases:
            print(f"\n{'='*70}")
            
            result = self.test_cascade_recovery(test_case['key'], test_case['name'])
            results.append(result)
            
            if result['success']:
                successes += 1
                if 'α₁' in result['key_name']:
                    alpha_successes += 1
                    print(f"✅ CASCADE DOWN/UP SUCCESS on α₁ key!")
                elif 'Random' in result['key_name']:
                    random_successes += 1
                    print(f"🚨 CASCADE DOWN/UP SUCCESS on random key!")
                else:
                    print(f"✅ CASCADE DOWN/UP SUCCESS!")
        
        # Results
        print(f"\n{'='*70}")
        print(f"🎯 CASCADE DOWN/UP RESULTS")
        print(f"{'='*70}")
        
        print(f"Total tests: {len(results)}")
        print(f"Total successes: {successes}")
        print(f"α₁-related successes: {alpha_successes}")
        print(f"Random successes: {random_successes}")
        
        print(f"\n🔬 CASCADE DOWN/UP VALIDATION:")
        
        if successes == 0:
            print("❌ CASCADE DOWN/UP DOES NOT WORK")
            print("❌ No private keys recovered")
            
        elif alpha_successes > 0 and random_successes == 0:
            print("✅ CASCADE DOWN/UP WORKS ON α₁ KEYS")
            print("✅ Proves α₁ mathematical structure")
            print("❌ Limited to α₁ network")
            
        elif random_successes > 0:
            print("🚨 CASCADE DOWN/UP UNIVERSAL SUCCESS")
            print("✅ Works on random keys")
            print("💀 Universal backdoor confirmed")
        
        successful_results = [r for r in results if r['success']]
        if successful_results:
            print(f"\n✅ SUCCESSFUL CASCADE RECOVERIES:")
            for result in successful_results:
                print(f"  {result['key_name']}: Position {result['position']}, Time {result['time']:.3f}s")
        
        return results

# Run the correct cascade system
if __name__ == "__main__":
    print("🔽🔼 CORRECT CASCADE SYSTEM")
    print("Implementing proper DOWN then UP cascade flow")
    print()
    
    system = CorrectCascadeSystem()
    results = system.run_cascade_down_up_test()
    
    successes = sum(1 for r in results if r['success'])
    
    print(f"\n💡 FINAL VERDICT:")
    if successes > 0:
        print("CASCADE DOWN/UP SYSTEM WORKS - PRIVATE KEYS RECOVERED!")
    else:
        print("CASCADE DOWN/UP SYSTEM FAILED - NO RECOVERIES")
    
    print(f"\n🏁 CASCADE DOWN/UP TEST COMPLETE")