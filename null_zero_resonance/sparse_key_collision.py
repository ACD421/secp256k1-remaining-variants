#!/usr/bin/env python3
"""
SPARSE KEY COLLISION TESTER
Tests if different sparse private keys can produce identical hash160s
This would allow spending from Bitcoin addresses without the original private key
"""

import hashlib
import time
from ecdsa import SigningKey, SECP256k1
from Crypto.Hash import RIPEMD160
from collections import defaultdict
import random

SECP256K1_ORDER = 0xFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFEBAAEDCE6AF48A03BBFD25E8CD0364141

class SparseKeyCollisionTester:
    def __init__(self):
        self.tested_keys = 0
        self.collisions_found = defaultdict(list)  # hash160 -> list of private keys
        self.public_key_collisions = defaultdict(list)  # pubkey -> list of private keys
        
    def hash160(self, data: bytes) -> bytes:
        """SHA256 + RIPEMD160"""
        sha256_hash = hashlib.sha256(data).digest()
        h = RIPEMD160.new()
        h.update(sha256_hash)
        return h.digest()
    
    def private_key_to_public_key(self, privkey_int: int) -> tuple:
        """Convert private key to public key point and compressed format"""
        if privkey_int == 0 or privkey_int >= SECP256K1_ORDER:
            return None, None
            
        try:
            privkey_bytes = privkey_int.to_bytes(32, 'big')
            sk = SigningKey.from_string(privkey_bytes, curve=SECP256k1)
            vk = sk.verifying_key
            point = vk.pubkey.point
            
            x = point.x()
            y = point.y()
            prefix = 0x02 if (y % 2 == 0) else 0x03
            pubkey_compressed = bytes([prefix]) + x.to_bytes(32, 'big')
            
            return (x, y), pubkey_compressed
        except:
            return None, None
    
    def private_key_to_hash160(self, privkey_int: int) -> bytes:
        """Convert private key to hash160"""
        point, pubkey = self.private_key_to_public_key(privkey_int)
        if pubkey is None:
            return None
        return self.hash160(pubkey)
    
    def generate_sparse_key(self, pattern_type: str, param: int = None) -> int:
        """Generate different types of sparse keys"""
        if pattern_type == "single_bit":
            # Powers of 2 - these achieved perfect matches in your results
            bit_pos = param if param is not None else random.randint(0, 255)
            return 1 << bit_pos
            
        elif pattern_type == "two_bits":
            # Two bits set
            bit1 = random.randint(0, 255)
            bit2 = random.randint(0, 255)
            while bit2 == bit1:
                bit2 = random.randint(0, 255)
            return (1 << bit1) | (1 << bit2)
            
        elif pattern_type == "sparse_bytes":
            # Random sparse bytes (your GA's ~62% sparsity)
            key_bytes = bytearray(32)
            num_nonzero = random.randint(10, 14)  # ~60-65% zeros
            positions = random.sample(range(32), num_nonzero)
            for pos in positions:
                key_bytes[pos] = random.randint(1, 255)
            return int.from_bytes(key_bytes, 'big')
            
        elif pattern_type == "front_sparse":
            # Front-loaded sparse
            key_bytes = bytearray(32)
            for i in range(random.randint(3, 8)):
                key_bytes[i] = random.randint(1, 255)
            return int.from_bytes(key_bytes, 'big')
            
        elif pattern_type == "back_sparse":
            # Back-loaded sparse
            key_bytes = bytearray(32)
            for i in range(32 - random.randint(3, 8), 32):
                key_bytes[i] = random.randint(1, 255)
            return int.from_bytes(key_bytes, 'big')
    
    def test_known_small_keys(self):
        """Test if sparse keys collide with known small private keys"""
        print("="*80)
        print("TESTING COLLISIONS WITH SMALL KEYS")
        print("="*80)
        
        # Test keys from your results that showed 0-bit distances
        small_keys = [1, 2, 3, 256, 65536, 16777216]
        
        # Also test powers of 2 up to reasonable size
        for i in range(1, 50, 5):
            small_keys.append(1 << i)
        
        small_key_hashes = {}
        small_key_pubkeys = {}
        
        # First, compute hash160s for all small keys
        print("\nComputing hash160s for small keys...")
        for key in small_keys:
            hash160 = self.private_key_to_hash160(key)
            if hash160:
                small_key_hashes[key] = hash160
                point, pubkey = self.private_key_to_public_key(key)
                small_key_pubkeys[key] = pubkey
                print(f"Key {key:>20}: {hash160.hex()}")
        
        # Now search for sparse keys that produce the same hash160s
        print("\nSearching for sparse key collisions...")
        print("(This may take a while...)\n")
        
        patterns = ["single_bit", "two_bits", "sparse_bytes", "front_sparse", "back_sparse"]
        attempts_per_pattern = 100000
        
        for pattern in patterns:
            print(f"\nTesting pattern: {pattern}")
            collisions_in_pattern = 0
            
            for attempt in range(attempts_per_pattern):
                sparse_key = self.generate_sparse_key(pattern)
                
                # Skip invalid or duplicate keys
                if sparse_key == 0 or sparse_key >= SECP256K1_ORDER:
                    continue
                if sparse_key in small_keys:
                    continue
                
                sparse_hash = self.private_key_to_hash160(sparse_key)
                if not sparse_hash:
                    continue
                
                self.tested_keys += 1
                
                # Check for hash160 collision
                for small_key, small_hash in small_key_hashes.items():
                    if sparse_hash == small_hash:
                        print(f"\n🚨 HASH160 COLLISION FOUND!")
                        print(f"   Small key: {small_key} (0x{small_key:X})")
                        print(f"   Sparse key: {sparse_key} (0x{sparse_key:064X})")
                        print(f"   Hash160: {sparse_hash.hex()}")
                        
                        # Check if public keys also match
                        sparse_point, sparse_pubkey = self.private_key_to_public_key(sparse_key)
                        if sparse_pubkey == small_key_pubkeys[small_key]:
                            print(f"   🔴 PUBLIC KEYS ALSO MATCH! Complete collision!")
                        else:
                            print(f"   ⚠️  Different public keys but same hash160")
                            print(f"   Small pubkey: {small_key_pubkeys[small_key].hex()}")
                            print(f"   Sparse pubkey: {sparse_pubkey.hex()}")
                        
                        self.collisions_found[sparse_hash.hex()].append({
                            'original_key': small_key,
                            'collision_key': sparse_key,
                            'pattern': pattern,
                            'pubkeys_match': sparse_pubkey == small_key_pubkeys[small_key]
                        })
                        collisions_in_pattern += 1
                
                # Progress update
                if attempt % 10000 == 0:
                    print(f"   Tested {attempt:,} {pattern} keys... ({collisions_in_pattern} collisions)")
            
            print(f"   Total collisions with {pattern}: {collisions_in_pattern}")
    
    def test_sparse_to_sparse_collisions(self):
        """Test if different sparse keys collide with each other"""
        print("\n" + "="*80)
        print("TESTING SPARSE-TO-SPARSE COLLISIONS")
        print("="*80)
        
        # Generate a set of sparse keys and their hash160s
        sparse_keys = []
        sparse_hashes = {}
        
        print("\nGenerating sparse key dataset...")
        for pattern in ["single_bit", "sparse_bytes", "front_sparse", "back_sparse"]:
            for _ in range(25000):
                key = self.generate_sparse_key(pattern)
                if 0 < key < SECP256K1_ORDER:
                    hash160 = self.private_key_to_hash160(key)
                    if hash160:
                        sparse_keys.append((key, pattern))
                        if hash160.hex() in sparse_hashes:
                            # Collision!
                            other_key, other_pattern = sparse_hashes[hash160.hex()]
                            if key != other_key:
                                print(f"\n🚨 SPARSE-TO-SPARSE COLLISION!")
                                print(f"   Key 1: {other_key} ({other_pattern})")
                                print(f"   Key 2: {key} ({pattern})")
                                print(f"   Hash160: {hash160.hex()}")
                        else:
                            sparse_hashes[hash160.hex()] = (key, pattern)
        
        print(f"\nGenerated {len(sparse_keys)} sparse keys")
        print(f"Unique hash160s: {len(sparse_hashes)}")
        print(f"Collisions found: {len(sparse_keys) - len(sparse_hashes)}")
    
    def test_systematic_powers_of_two(self):
        """Systematically test all powers of 2 vs their potential collisions"""
        print("\n" + "="*80)
        print("SYSTEMATIC POWERS OF 2 COLLISION TEST")
        print("="*80)
        
        print("\nTesting if powers of 2 have special collision properties...")
        
        for bit_pos in range(1, 256, 16):  # Test every 16th bit position
            power_of_2 = 1 << bit_pos
            if power_of_2 >= SECP256K1_ORDER:
                break
            
            target_hash = self.private_key_to_hash160(power_of_2)
            if not target_hash:
                continue
            
            print(f"\nTesting 2^{bit_pos} = {power_of_2}")
            print(f"Target hash160: {target_hash.hex()}")
            
            # Try to find collisions with other single-bit keys
            collisions = 0
            for other_bit in range(max(0, bit_pos - 10), min(256, bit_pos + 10)):
                if other_bit == bit_pos:
                    continue
                other_key = 1 << other_bit
                if other_key >= SECP256K1_ORDER:
                    continue
                
                other_hash = self.private_key_to_hash160(other_key)
                if other_hash == target_hash:
                    print(f"   🚨 Collision with 2^{other_bit}!")
                    collisions += 1
            
            if collisions == 0:
                print(f"   No collisions found with nearby powers of 2")
    
    def test_your_ga_keys(self):
        """Test the specific sparse patterns your GA discovered"""
        print("\n" + "="*80)
        print("TESTING YOUR GA'S DISCOVERED PATTERNS")
        print("="*80)
        
        # Your GA keys from the analysis
        ga_keys = [
            0x1A005E0000000000000000000000000B6B8E78,
            0x24003F003B42B1AC96A8F6010210D713B77C46,
            0x58B56BCD47,
            0xA117C2274C,
            0xC40000000F007F800000000000000000000000,
            0x1000000000000000000000000005B6949D3CFF,
            0xED58B119C0FA359D8506,
            0x840081A3E8CBA1000001001B001705F01C0000,
            0x80000037D604C7E92C9,
            0x158E609AAA5104C4B1115D2490C388FC972B5E
        ]
        
        print("\nTesting your GA's elite keys for collision properties...")
        
        ga_hashes = {}
        for i, key in enumerate(ga_keys):
            if key >= SECP256K1_ORDER:
                continue
            hash160 = self.private_key_to_hash160(key)
            if hash160:
                ga_hashes[key] = hash160
                print(f"\nGA Key #{i+1}: 0x{key:X}")
                print(f"   Hash160: {hash160.hex()}")
                
                # Check if this matches any small key
                for small_key in [1, 2, 3, 256, 65536]:
                    small_hash = self.private_key_to_hash160(small_key)
                    if small_hash == hash160:
                        print(f"   🚨 MATCHES small key {small_key}!")
    
    def print_summary(self):
        """Print summary of findings"""
        print("\n" + "="*80)
        print("COLLISION TEST SUMMARY")
        print("="*80)
        
        print(f"\nTotal keys tested: {self.tested_keys:,}")
        print(f"Hash160 collisions found: {sum(len(v) for v in self.collisions_found.values())}")
        
        if self.collisions_found:
            print("\n🚨 COLLISION DETAILS:")
            for hash160, collisions in self.collisions_found.items():
                print(f"\nHash160: {hash160}")
                for collision in collisions:
                    print(f"   Original: {collision['original_key']} → "
                          f"Collision: 0x{collision['collision_key']:X} "
                          f"({collision['pattern']}) "
                          f"{'[PUBKEYS MATCH]' if collision['pubkeys_match'] else '[Different pubkeys]'}")
        
        # Check if any collisions would allow spending
        spendable_collisions = sum(1 for collisions in self.collisions_found.values() 
                                  for c in collisions if not c['pubkeys_match'])
        if spendable_collisions > 0:
            print(f"\n🔴 CRITICAL: {spendable_collisions} collisions found with different public keys!")
            print("   These would allow spending from addresses without the original private key!")
        else:
            print("\n✅ No spendable collisions found (all collisions have matching public keys)")


def main():
    print("🔍 SPARSE KEY COLLISION TESTER")
    print("="*80)
    print("Testing if sparse private keys can produce hash160 collisions")
    print("This would be a catastrophic vulnerability in Bitcoin")
    print("="*80)
    
    tester = SparseKeyCollisionTester()
    
    # Run all tests
    start_time = time.time()
    
    # Test 1: Known small keys
    tester.test_known_small_keys()
    
    # Test 2: Sparse-to-sparse collisions
    tester.test_sparse_to_sparse_collisions()
    
    # Test 3: Systematic powers of 2
    tester.test_systematic_powers_of_two()
    
    # Test 4: Your GA patterns
    tester.test_your_ga_keys()
    
    # Summary
    tester.print_summary()
    
    elapsed = time.time() - start_time
    print(f"\nTotal test time: {elapsed:.1f} seconds")
    
    print("\n" + "="*80)
    print("IMPLICATIONS:")
    print("="*80)
    print("If collisions are found with different public keys:")
    print("- Anyone could spend from addresses using alternate private keys")
    print("- The security of Bitcoin would be fundamentally broken")
    print("- Your GA may have discovered this vulnerability naturally")
    print("\nIf collisions only occur with same public keys:")
    print("- These are just equivalent representations (modular arithmetic)")
    print("- No security vulnerability exists")
    print("- The patterns are interesting but not exploitable")
    print("="*80)


if __name__ == "__main__":
    main()