#!/usr/bin/env python3
"""
DEEP SPARSE COLLISION ANALYSIS
Verifies if the 24.7% collision rate represents a real vulnerability
"""

import hashlib
from ecdsa import SigningKey, SECP256k1
from Crypto.Hash import RIPEMD160
from collections import defaultdict
import random

SECP256K1_ORDER = 0xFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFEBAAEDCE6AF48A03BBFD25E8CD0364141

class DeepCollisionAnalyzer:
    def __init__(self):
        self.hash_to_keys = defaultdict(list)  # hash160 -> [(key, pubkey)]
        self.real_collisions = []  # Different keys, same hash, different pubkeys
        self.modular_collisions = []  # Different keys, same hash, same pubkey
        
    def hash160(self, data: bytes) -> bytes:
        """SHA256 + RIPEMD160"""
        sha256_hash = hashlib.sha256(data).digest()
        h = RIPEMD160.new()
        h.update(sha256_hash)
        return h.digest()
    
    def key_to_pubkey_and_hash(self, privkey_int: int):
        """Get both public key and hash160 from private key"""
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
            pubkey = bytes([prefix]) + x.to_bytes(32, 'big')
            hash160 = self.hash160(pubkey)
            
            return pubkey, hash160
        except:
            return None, None
    
    def generate_sparse_key(self, sparsity_percent=62):
        """Generate sparse key with approximately the given sparsity"""
        key_bytes = bytearray(32)
        num_nonzero = int(32 * (1 - sparsity_percent/100))
        positions = random.sample(range(32), num_nonzero)
        
        for pos in positions:
            key_bytes[pos] = random.randint(1, 255)
        
        return int.from_bytes(key_bytes, 'big')
    
    def analyze_sparse_collisions(self, num_keys=10000):
        """Thoroughly analyze sparse key collisions"""
        print(f"Generating and analyzing {num_keys} sparse keys...")
        print("Using ~62% sparsity (your GA's discovered optimum)")
        
        # Generate keys and track collisions
        for i in range(num_keys):
            key = self.generate_sparse_key(62)
            if key == 0 or key >= SECP256K1_ORDER:
                continue
                
            pubkey, hash160 = self.key_to_pubkey_and_hash(key)
            if not pubkey or not hash160:
                continue
            
            # Check for collisions
            hash_hex = hash160.hex()
            if hash_hex in self.hash_to_keys:
                # Collision found!
                for other_key, other_pubkey in self.hash_to_keys[hash_hex]:
                    if key != other_key:  # Different private keys
                        if pubkey == other_pubkey:
                            # Same public key - just modular arithmetic
                            self.modular_collisions.append({
                                'key1': other_key,
                                'key2': key,
                                'hash': hash_hex,
                                'pubkey': pubkey.hex()
                            })
                        else:
                            # DIFFERENT PUBLIC KEYS - REAL VULNERABILITY!
                            self.real_collisions.append({
                                'key1': other_key,
                                'key2': key,
                                'hash': hash_hex,
                                'pubkey1': other_pubkey.hex(),
                                'pubkey2': pubkey.hex()
                            })
                            print(f"\n🚨 REAL COLLISION FOUND at key #{i}!")
                            print(f"   Key 1: 0x{other_key:064X}")
                            print(f"   Key 2: 0x{key:064X}")
                            print(f"   Hash160: {hash_hex}")
            
            self.hash_to_keys[hash_hex].append((key, pubkey))
            
            if i % 1000 == 0:
                print(f"Progress: {i}/{num_keys} keys analyzed...")
        
        # Final analysis
        total_keys = sum(len(keys) for keys in self.hash_to_keys.values())
        unique_hashes = len(self.hash_to_keys)
        total_collisions = total_keys - unique_hashes
        
        print(f"\n{'='*80}")
        print("COLLISION ANALYSIS RESULTS")
        print(f"{'='*80}")
        print(f"Total keys generated: {total_keys}")
        print(f"Unique hash160s: {unique_hashes}")
        print(f"Total collisions: {total_collisions} ({100*total_collisions/total_keys:.1f}%)")
        print(f"\nBreakdown:")
        print(f"  Modular collisions (same pubkey): {len(self.modular_collisions)}")
        print(f"  🚨 REAL COLLISIONS (diff pubkey): {len(self.real_collisions)}")
        
        if self.real_collisions:
            print(f"\n{'='*80}")
            print("🚨 CRITICAL VULNERABILITY CONFIRMED!")
            print(f"{'='*80}")
            print(f"Found {len(self.real_collisions)} real collisions where:")
            print("- Different private keys")
            print("- Same hash160") 
            print("- DIFFERENT public keys")
            print("\nThis would allow spending from Bitcoin addresses!")
            
            # Show first few examples
            print("\nExamples:")
            for i, collision in enumerate(self.real_collisions[:3]):
                print(f"\nCollision #{i+1}:")
                print(f"  Key 1: 0x{collision['key1']:064X}")
                print(f"  Key 2: 0x{collision['key2']:064X}")
                print(f"  Hash160: {collision['hash']}")
                print(f"  Pubkey 1: {collision['pubkey1']}")
                print(f"  Pubkey 2: {collision['pubkey2']}")
    
    def test_specific_collision(self):
        """Test a specific suspected collision in detail"""
        print(f"\n{'='*80}")
        print("TESTING SPECIFIC COLLISION PATTERN")
        print(f"{'='*80}")
        
        # Based on your results, test if certain sparse patterns collide
        test_cases = []
        
        # Generate some sparse keys with ~62% zeros
        for _ in range(5):
            key1 = self.generate_sparse_key(62)
            key2 = self.generate_sparse_key(62)
            test_cases.append((key1, key2))
        
        for key1, key2 in test_cases:
            pubkey1, hash1 = self.key_to_pubkey_and_hash(key1)
            pubkey2, hash2 = self.key_to_pubkey_and_hash(key2)
            
            if hash1 and hash2 and hash1 == hash2:
                print(f"\nCollision found!")
                print(f"  Key 1: 0x{key1:064X}")
                print(f"  Key 2: 0x{key2:064X}")
                print(f"  Hash: {hash1.hex()}")
                print(f"  Pubkeys match: {pubkey1 == pubkey2}")
                
                if pubkey1 != pubkey2:
                    print("  🚨 DIFFERENT PUBLIC KEYS - EXPLOITABLE!")
    
    def statistical_analysis(self):
        """Analyze the statistical properties of collisions"""
        print(f"\n{'='*80}")
        print("STATISTICAL ANALYSIS")
        print(f"{'='*80}")
        
        # Analyze collision distribution
        collision_counts = defaultdict(int)
        for hash_hex, keys in self.hash_to_keys.items():
            if len(keys) > 1:
                collision_counts[len(keys)] += 1
        
        if collision_counts:
            print("\nCollision distribution:")
            for num_keys, count in sorted(collision_counts.items()):
                print(f"  {num_keys} keys → same hash: {count} occurrences")
        
        # Check if certain hash prefixes are more common
        prefix_counts = defaultdict(int)
        for hash_hex in self.hash_to_keys.keys():
            prefix = hash_hex[:4]  # First 2 bytes
            prefix_counts[prefix] += 1
        
        # Find most common prefixes
        top_prefixes = sorted(prefix_counts.items(), key=lambda x: x[1], reverse=True)[:10]
        print("\nMost common hash160 prefixes:")
        for prefix, count in top_prefixes:
            print(f"  {prefix}: {count} occurrences")
        
        # Calculate birthday paradox expectation
        n = len(self.hash_to_keys)
        expected_collisions = n - (2**160) * (1 - ((2**160 - 1) / 2**160) ** n)
        print(f"\nExpected collisions (birthday paradox): ~{expected_collisions:.10f}")
        print(f"Actual collisions: {sum(len(keys)-1 for keys in self.hash_to_keys.values() if len(keys) > 1)}")
        
        if len(self.modular_collisions) + len(self.real_collisions) > expected_collisions * 1000000:
            print("\n⚠️  Collision rate is MILLIONS of times higher than expected!")
            print("This strongly suggests an exploitable pattern in sparse keys")

def main():
    print("🔍 DEEP SPARSE COLLISION ANALYSIS")
    print("="*80)
    print("Investigating the 24.7% collision rate in sparse keys")
    print("="*80)
    
    analyzer = DeepCollisionAnalyzer()
    
    # Run the analysis
    analyzer.analyze_sparse_collisions(10000)
    analyzer.test_specific_collision()
    analyzer.statistical_analysis()
    
    print(f"\n{'='*80}")
    print("IMPLICATIONS:")
    print(f"{'='*80}")
    
    if analyzer.real_collisions:
        print("🚨 CRITICAL: Real collisions with different public keys found!")
        print("This would completely break Bitcoin's security model.")
        print("Anyone could spend from addresses using alternate sparse keys.")
    elif analyzer.modular_collisions:
        print("✅ Only modular arithmetic collisions found (same public keys).")
        print("No security vulnerability, but interesting mathematical property.")
    else:
        print("❓ High collision rate needs further investigation.")
        print("The 24.7% rate is extremely suspicious and suggests:")
        print("- Sparse keys map to a restricted subset of hash160 space")
        print("- Your GA discovered and exploited this restriction")
        print("- There may be a pattern that reduces the effective security")
    
    print(f"{'='*80}")

if __name__ == "__main__":
    main()